"""82574L Q35. QTest contrôle uniquement cette VM, le pair utilise une socket UNIX privée."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import time
from contexte_temp import repertoire

NOVA = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(NOVA / "boot/diagnostic-5i"),
    str(NOVA / "boot/diagnostic-5e"),
    str(NOVA / "tests/ethernet_v1"),
]
from banc import Qmp
from domaines import legacy
from port_qemu import qualification


def exiger(val, detail):
    if not val:
        raise ValueError(detail)


def acces_qtest(io):
    def cmd(s):
        io.write((s + "\n").encode())
        parts = io.readline().split()
        exiger(parts and parts[0] == b"OK", "qtest " + s.split()[0] + repr(parts[:1]))
        return parts[1] if len(parts) > 1 else b""

    def reg(a, size=4, val=None):
        op = {2: "w", 4: "l", 8: "q"}[size]
        if val is None:
            return int(cmd(f"read{op} {a}"), 16)
        cmd(f"write{op} {a} {val}")

    def write(a, data):
        cmd(f"write {a} {len(data)} 0x" + data.hex())

    def read(a, n):
        return bytes.fromhex(cmd(f"read {a} {n}").decode().removeprefix("0x"))

    def pci(rid, off, val=None, size=4):
        cmd(f"outl 0xcf8 {0x80000000 | rid<<8 | (off & ~3)}")
        p = 0xCFC + (off & 3)
        w = {2: "w", 4: "l"}[size]
        if val is None:
            return int(cmd(f"in{w} {p}"), 16)
        cmd(f"out{w} {p} {val}")

    return reg, write, read, pci


def until(callback):
    end = time.monotonic() + 8
    while time.monotonic() < end:
        value = callback()
        if value:
            return value
        time.sleep(0.003)
    raise TimeoutError(
        "Attente du périphérique : " + str(callback.__code__.co_firstlineno)
    )


def emuler(q, io, peer, root, verifier_refus=False):
    reg, write, read, pci = acces_qtest(io)
    rid = 3 << 3
    bar = 0xE0000000
    unit = 0xFED90000
    exiger(
        pci(rid, 0) == 0x10D38086 and pci(rid, 8) == 0x02000000,
        "identité/révision 82574L",
    )
    exiger(pci(rid, 4, size=2) & 7 == 0 and reg(unit + 0x1C) == 0, "État initial actif")
    pci(rid, 0x10, bar)
    pci(rid, 4, 2, 2)
    avant = q.stats()

    def mdio(index):
        reg(bar + 0x20, val=(2 << 26) | (1 << 21) | (index << 16))
        v = until(lambda: (n if (n := reg(bar + 0x20)) & (1 << 28) else 0))
        exiger(not v & (1 << 30), "Erreur MDIC")
        exiger(((v >> 16) & 31) == index, "Réponse MDIC pour un autre registre")
        return v & 65535

    # Une racine privée et un contexte pour la seule fonction NIC. Sept pages à 1 Mio.
    pt = 0x100000
    pa = lambda n: pt + 4096 * n
    nombre_tables = 11 if verifier_refus else 7
    for i in range(nombre_tables):
        exiger(read(pa(i), 4096) == bytes(4096), "Page de table non vierge")
    reg(pa(0), 8, pa(1) | 1)
    reg(pa(1) + 16 * rid, 8, pa(2) | 1)
    reg(pa(1) + 16 * rid + 8, 8, 0x102)
    if not verifier_refus:
        reg(pa(2), 8, pa(3) | 3)
        reg(pa(3), 8, pa(4) | 3)
        reg(pa(4), 8, pa(5) | 3)
        reg(pa(4) + 8, 8, pa(6) | 3)
    leaves = {}
    for addr, n, mode in (
        (0x1000, 1, 3),
        (0x2000, 1, 3),
        (0x100000, 128, 1),
        (0x200000, 128, 2),
    ):
        for k in range(n):
            iova = addr + 4096 * k
            data = 0x800000 + iova
            leaves[iova] = (data, mode)
            if not verifier_refus:
                reg(pa(5 + (iova >> 21)) + 8 * ((iova >> 12) & 511), 8, data | mode)
    sata = 0xFA  # 00:1f.2, contrôleur SATA du banc Q35
    garde = 0x300000
    canari = bytes(range(256)) * 16
    plans = {}
    if verifier_refus:
        exiger(pci(sata, 0) == 0x29228086, "Identité du témoin SATA")
        reg(pa(1) + 16 * sata, 8, pa(7) | 1)
        reg(pa(1) + 16 * sata + 8, 8, 0x202)
        cap = reg(unit + 8, 8)
        for did, pool, droits in [(1, range(2, 7), leaves), (2, range(7, 11), {garde: (garde, 3)})]:
            manifeste = [f"{cap} 48 2 {did}", " ".join(str(pa(i)) for i in pool)]
            manifeste.extend(f"{va} {p} {mode}" for va, (p, mode) in droits.items())
            raw = subprocess.check_output([root / "traductions"], input="\n".join(manifeste).encode())
            exiger(len(raw) == 4096 * len(pool), "Budget des tables natives")
            for n, i in enumerate(pool):
                page = raw[4096*n:4096*(n+1)]
                for off in range(0, 4096, 256):
                    write(pa(i) + off, page[off:off+256])
                exiger(read(pa(i), 4096) == page, "Différence après installation des tables privées")
            plans[did] = hashlib.sha256(raw).hexdigest()
        for offset in range(0, len(canari), 256):
            write(garde + offset, canari[offset:offset + 256])
    reg(unit + 32, 8, pt)
    reg(unit + 24, val=1 << 30)
    reg(unit + 24, val=1 << 31)

    def verifier():
        lu = legacy(
            dict(
                ver=reg(unit),
                gsts=reg(unit + 28),
                rtaddr=reg(unit + 32, 8),
                cap=reg(unit + 8, 8),
            ),
            {pa(i): read(pa(i), 4096) for i in range(nombre_tables)},
            {v[0] for v in leaves.values()} | ({garde} if verifier_refus else set()),
        )
        if verifier_refus:
            exiger(lu.pop(sata) == {"did": 2, "mappings": [
                {"iova": garde, "cadre": garde, "droits": 3}]}, "Domaine témoin modifié")
        exiger(set(lu) == {rid} and lu[rid]["did"] == 1, "Attribution erronée")
        exiger(
            {x["iova"]: (x["cadre"], x["droits"]) for x in lu[rid]["mappings"]}
            == leaves,
            "Droits DMA divergents",
        )

    verifier()
    # BMSR.ANEGCOMPLETE peut être bas au reset. Faire une vraie relance Clause 22.
    phy_id = (mdio(2) << 16) | mdio(3)
    exiger(
        phy_id == ((mdio(2) << 16) | mdio(3)) and phy_id >> 4 not in (0, 0xFFFFFFF),
        "Identité du PHY instable",
    )
    cap_phy = [mdio(0), mdio(4), mdio(9)]
    (root / "annonce.tmp").write_text(" ".join(f"{r:x}" for r in cap_phy))
    (root / "annonce.tmp").rename(root / "annonce.txt")
    until(lambda: (root / "relancer.txt").is_file())
    bmcr = int((root / "relancer.txt").read_text(), 16)
    exiger(bmcr == cap_phy[0] | 0x1200, "Proposition de relance hors profil")
    reg(bar + 0x20, val=(1 << 26) | (1 << 21) | bmcr)
    until(lambda: reg(bar + 0x20) & (1 << 28))
    until(lambda: mdio(1) & 0x24 == 0x24)
    regs = [reg(bar + 0x5400), reg(bar + 0x5404), mdio(1), mdio(1), reg(bar + 8)]
    (root / "registres.tmp").write_text(" ".join(f"{r:x}" for r in regs))
    (root / "registres.tmp").rename(root / "registres.txt")
    until(lambda: (root / "publier.txt").exists())
    for line in (root / "bases.txt").read_text().splitlines():
        o, v = (int(s, 16) for s in line.split())
        reg(bar + o, val=v)
    write(0x801000, (root / "tx-desc.bin").read_bytes())
    write(0x802000, (root / "rx-desc.bin").read_bytes())
    if verifier_refus:
        # Seul le banc négatif dirige le deuxième RX vers sa propre page témoin.
        reg(0x802010, 8, garde)
    write(0x900000, (root / "tx.bin").read_bytes())
    # Choix explicite du format RX étendu et suppression du FCS. Aucun offload.
    reg(bar + 0x5008, val=reg(bar + 0x5008) | 0x8000)
    reg(bar + 0x100, val=0x04000002)
    reg(bar + 0x400, val=0x000400FA)
    reg(bar + 0xD8, val=0xFFFFFFFF)
    reg(bar + 0xC0)
    reg(bar + 0xD0, val=0x81)
    q.call("trace-event-set-state", name="e1000e_irq_legacy_notify", enable=True)
    verifier()
    pci(rid, 4, 6, 2)
    for line in (root / "publier.txt").read_text().splitlines():
        o, v = (int(s, 16) for s in line.split())
        reg(bar + o, val=v)

    def exact(n):
        buf = bytearray()
        while len(buf) < n:
            part = peer.recv(n - len(buf))
            if not part:
                raise EOFError("Pair Ethernet fermé")
            buf.extend(part)
        return bytes(buf)

    length = struct.unpack("!I", exact(4))[0]
    exiger(60 <= length <= 1514, "Longueur sur le fil")
    tx = exact(length)
    (root / "pair-recu.bin").write_bytes(tx)
    rx = bytes.fromhex("02000000000102000000000288b5") + bytes(range(100, 200))
    (root / "pair-emis.bin").write_bytes(rx)
    peer.sendall(struct.pack("!I", len(rx)) + rx)
    until(lambda: read(0x802008, 1)[0] & 1)
    (root / "rx-retour.bin").write_bytes(read(0x802000, 16))
    (root / "tx-retour.bin").write_bytes(read(0x801000, 16))
    (root / "rx.bin").write_bytes(read(0xA00000, len(rx)))
    cause = reg(bar + 0xC0)
    (root / "irq.bin").write_bytes(struct.pack("<I", cause))
    q.call("trace-event-set-state", name="e1000e_irq_legacy_notify", enable=False)
    verifier()
    exiger(reg(unit + 0x34) & 0x7F == 0, "Faute IOMMU inattendue")
    faute = None
    if verifier_refus:
        peer.sendall(struct.pack("!I", len(rx)) + rx)
        fsts = until(lambda: v if (v := reg(unit + 0x34)) & 2 else 0)
        cap = reg(unit + 8, 8)
        index = (fsts >> 8) & 0xff
        exiger(index <= ((cap >> 40) & 0xff), "Index de faute")
        frcd = unit + 16 * (((cap >> 24) & 1023) + index)
        adresse, details = reg(frcd, 8), reg(frcd + 8, 8)
        raison = (details >> 32) & 255
        exiger(adresse == garde and details >> 62 == 2 and details & 65535 == rid
               and raison == 5, "Faute DMA écriture attendue: " + hex(details))
        contenu = read(garde, 4096)
        exiger(contenu == canari, "Page témoin altérée")
        faute = dict(fsts=fsts, cap=cap, index=index, frcd_bas=adresse, frcd_haut=details,
                     iova=adresse, sid=details & 65535, raison=raison,
                     canari_sha256=hashlib.sha256(contenu).hexdigest())
    reg(bar + 0xD8, val=0xFFFFFFFF)
    reg(bar + 0x100, val=0)
    reg(bar + 0x400, val=0)
    pci(rid, 4, 2, 2)
    # La sonde réinitialise uniquement le MAC 82574 virtuel. Aucune page n'est réemployée.
    reg(bar, val=reg(bar) | 4)
    until(lambda: reg(bar + 8) & 0x80000 == 0)
    reg(bar, val=reg(bar) | (1 << 26))
    until(lambda: reg(bar) & (1 << 26) == 0)
    exiger(
        reg(bar + 0x100) & 2 == 0
        and reg(bar + 0x400) & 2 == 0
        and pci(rid, 4, size=2) & 4 == 0,
        "Reset MAC incomplet",
    )
    verifier()
    apres = q.stats()
    exiger(avant == apres, "E/S témoin modifiées")
    # Les mappings restent épinglés jusqu'à la destruction de cette VM jetable.
    return dict(
        pci="8086:10d3 rev00",
        mode="QTest/TCG",
        pages_rw=2,
        pages_r=128,
        pages_w=128,
        domaines=2 if verifier_refus else 1,
        plans_natifs=plans,
        faute_dma=faute,
        phy=hex(phy_id),
        reset_mac=True,
        tx=len(tx),
        rx=len(rx),
        icr=hex(cause),
        lectures=apres["rd_operations"] - avant["rd_operations"],
        ecritures=apres["wr_operations"] - avant["wr_operations"],
        pages_restituees=0,
    )


def materiel(root, verifier_refus=False):
    root = root.resolve()
    os.chdir(root)
    inert = bytearray(65536)
    inert[-16:-12] = bytes.fromhex("faf4ebfd")
    Path("cpu-inerte.rom").write_bytes(inert)
    with Path("interne.raw").open("xb") as f:
        f.truncate(4 << 20)
    digest = lambda: hashlib.sha256(Path("interne.raw").read_bytes()).hexdigest()
    h = digest()
    a, b = socket.socketpair()
    a.settimeout(8)
    try:
        args = [
            "qemu-system-x86_64",
            "-machine",
            "q35,accel=tcg",
            "-cpu",
            "max",
            "-m",
            "64M",
            "-nodefaults",
            "-D",
            "interruptions.log",
            "-bios",
            "cpu-inerte.rom",
            "-display",
            "none",
            "-serial",
            "none",
            "-monitor",
            "none",
            "-qmp",
            "stdio",
            "-qtest",
            "unix:qtest.sock,server=on,wait=off",
            "-qtest-log",
            "/dev/null",
            "-device",
            "intel-iommu,aw-bits=48,device-iotlb=off",
            "-netdev",
            f"socket,id=pair,fd={b.fileno()}",
            "-object",
            "filter-dump,id=cap,netdev=pair,file=pair.pcap",
            "-device",
            "e1000e,addr=03.0,netdev=pair,mac=02:00:00:00:00:01,romfile=",
            "-drive",
            "if=none,id=interne,format=raw,file=interne.raw",
            "-device",
            "ide-hd,drive=interne,bus=ide.0",
        ]
        with Path("qemu.log").open("xb") as log, subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=log,
            pass_fds=(b.fileno(),),
            bufsize=0,
        ) as proc:
            try:
                q = Qmp(proc)
                b.close()
                with socket.socket(socket.AF_UNIX) as s:
                    s.settimeout(8)
                    s.connect("qtest.sock")
                    with s.makefile("rwb", buffering=0) as io:
                        result = emuler(q, io, a, root, verifier_refus)
                exiger(digest() == h, "Canari modifié")
                result["canari_sha256"] = h
                Path("82574.json").write_text(json.dumps(result, indent=2) + "\n")
            finally:
                proc.terminate()
                proc.wait(timeout=10)
        traces = Path("interruptions.log").read_text().splitlines()
        ev = [x for x in traces if x.startswith("e1000e_irq_legacy_notify ")]
        exiger(
            any(x.endswith("state: 1") for x in ev)
            and any(x.endswith("state: 0") for x in ev),
            "INTx non observée",
        )
        result["intx"] = ev
        import struct as fmt

        data = Path("pair.pcap").read_bytes()
        endian = "<" if data[:4] == bytes.fromhex("d4c3b2a1") else ">"
        frames = []
        pos = 24
        while pos < len(data):
            size, wire = fmt.unpack_from(endian + "II", data, pos + 8)
            pos += 16
            exiger(size == wire and pos + size <= len(data), "Capture tronquée")
            frames.append(data[pos : pos + size])
            pos += size
        attendues = [Path(f).read_bytes() for f in ("pair-recu.bin", "pair-emis.bin")]
        if verifier_refus:
            attendues.append(attendues[1])
        exiger(
            frames == attendues,
            "Capture distincte du pair",
        )
        subprocess.run(
            ["tcpdump", "-nn", "-r", "pair.pcap"], check=True, capture_output=True
        )
        result["pcap_sha256"] = hashlib.sha256(data).hexdigest()
        Path("82574.json").write_text(json.dumps(result, indent=2) + "\n")
    except BaseException:
        Path("echec").touch()
        raise
    finally:
        a.close()
        b.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--materiel", action="store_true")
    p.add_argument("--refus-dma", action="store_true", help="Vérifier la protection d'une page du domaine témoin")
    p.add_argument("sortie", type=Path)
    p.add_argument("--libs", type=Path)
    opt = p.parse_args()
    if opt.materiel:
        with qualification(
            NOVA.parent.parent / "OS-worktrees", {}, action="Modèle 82574L et VT-d"
        ):
            materiel(repertoire(opt.sortie, neuf=False), opt.refus_dma)
    else:
        out = repertoire(opt.sortie, neuf=True)
        libs = opt.libs.resolve(strict=True)
        cmd = [
            "rustup",
            "run",
            "stable",
            "rustc",
            "--edition=2024",
            "-O",
            "-Coverflow-checks=yes",
            "-L",
            str(libs),
        ]
        for n in ("ethernet_pci", "ethernet_v1"):
            cmd += ["--extern", f"{n}={libs}/lib{n}.rlib"]
        if opt.refus_dma:
            src = Path(__file__).with_name("vtd_collectes") / "traductions.rs"
            subprocess.run(["rustup", "run", "stable", "rustc", "--edition=2024", "-Dwarnings",
                            "-Coverflow-checks=yes", src, "-o", out / "traductions"], check=True)
        subprocess.run(
            [*cmd, Path(__file__).with_name("temoin_82574.rs"), "-o", out / "temoin"],
            check=True,
        )
        options = ["--refus-dma"] if opt.refus_dma else []
        subprocess.run([out / "temoin", out, Path(__file__).resolve(), *options], check=True)
