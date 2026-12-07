"""MSI et MSI-X d'un 82574L QEMU, IRTE à SID exact et ISR d'un BSP témoin."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from qemu_82574 import Qmp, acces_qtest, exiger, qualification, repertoire, until, NOVA
from sonde import cpu_flatview, windows, hmp


def construire(root):
    rust = subprocess.check_output(
        ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
    ).strip()
    sysroot = Path(
        subprocess.check_output([rust, "--print", "sysroot"], text=True).strip()
    )
    host = next(
        l.split()[1]
        for l in subprocess.check_output([rust, "-vV"], text=True).splitlines()
        if l.startswith("host:")
    )
    lld = sysroot / "lib/rustlib" / host / "bin/gcc-ld/ld.lld"
    cmds = [
        [
            rust,
            "--edition=2024",
            "--target=x86_64-unknown-none",
            "--crate-type=lib",
            "--emit=obj",
            "-Copt-level=2",
            "-Cpanic=abort",
            "-Crelocation-model=static",
            HERE / "sonde.rs",
            "-o",
            "sonde.o",
        ],
        [
            "/opt/homebrew/opt/llvm/bin/clang",
            "--target=x86_64-unknown-none",
            "-c",
            HERE / "sonde.S",
            "-o",
            "depart.o",
        ],
        [
            lld,
            "-T",
            HERE / "sonde.ld",
            "--gc-sections",
            "depart.o",
            "sonde.o",
            "-o",
            "sonde.elf",
        ],
        [
            "/opt/homebrew/opt/llvm/bin/llvm-objcopy",
            "-O",
            "binary",
            "sonde.elf",
            "sonde.rom",
        ],
    ]
    for cmd in cmds:
        subprocess.run(cmd, cwd=root, check=True)
    exiger((root / "sonde.rom").stat().st_size == 65536, "Géométrie ROM")


def essai(q, io, mode, msix, mauvaise_source=False):
    reg, write, read, pci = acces_qtest(io)
    (fenetre,) = windows(cpu_flatview(hmp(q, "info mtree -f")), "intel_iommu")
    unite, fin = fenetre
    exiger(
        unite % 4096 == 0 and fin >= unite + 0xBF, "Registres requis hors aperture QMP"
    )
    rid, handle, vecteur = 24, 5, 0x54
    irta, queue, recu = 0x200000, 0x201000, 0x202000
    exiger(
        read(irta, 3 * 4096) == bytes(3 * 4096) and pci(rid, 0) == 0x10D38086,
        "Géométrie ou modèle",
    )
    avant = q.stats()

    def r32(off):
        return reg(unite + off)

    def r64(off):
        return reg(unite + off, 8)

    def cfg(off):
        return pci(rid, off, size=2)

    def conf(off, v):
        pci(rid, off, v, 2)

    exiger(r32(28) == 0 and r64(16) & 0xA == 0xA, "QI, IR et état initial")
    # Deux contextes distincts, sans aucune feuille. La livraison de l'IRQ
    # ne requiert pas d'ouvrir les pages ordinaires à Ethernet ou au SATA.
    domaine = 0x210000
    exiger(read(domaine, 4 * 4096) == bytes(4 * 4096), "Racine ou contextes occupés")
    (sata,) = [
        d
        for bus in q.call("query-pci")
        for d in bus["devices"]
        if d["class_info"]["class"] == 0x0106
    ]
    sata_rid = sata["bus"] << 8 | sata["slot"] << 3 | sata["function"]
    exiger(sata["bus"] == 0 and sata_rid != rid, "Source SATA")
    reg(domaine, 8, domaine + 4096 | 1)
    for sid, did in [(rid, 1), (sata_rid, 2)]:
        reg(domaine + 4096 + 16 * sid, 8, domaine + (did + 1) * 4096 | 1)
        reg(domaine + 4096 + 16 * sid + 8, 8, did << 8 | 2)
    tables = read(domaine, 4 * 4096)
    reg(unite + 32, 8, domaine)
    reg(unite + 24, val=1 << 30)
    until(lambda: r32(28) & 1 << 30)
    te = 1 << 31
    reg(unite + 24, val=te)
    until(lambda: r32(28) & te)
    eim = mode == "x2apic"
    exiger(not eim or r64(16) & 16, "Mode EIM")
    reg(unite + 0x90, 8, queue)
    reg(unite + 0x18, val=te | 1 << 26)
    until(lambda: r32(28) & 1 << 26)
    reg(unite + 0xB8, 8, irta | 3 | (int(eim) << 11))
    reg(unite + 0x18, val=te | 1 << 26 | 1 << 24)
    until(lambda: r32(28) & 1 << 24)
    reg(unite + 0x18, val=te | 1 << 26 | 1 << 25)
    until(lambda: r32(28) & 1 << 25)
    exiger(r32(28) & 0x3800000 == 0x3000000, "Remappage exclusif et sans compatibilité")
    table = irta + 16 * handle
    sid_admis = rid + 1 if mauvaise_source else rid
    reg(table + 8, 8, 1 << 18 | sid_admis)
    reg(table, 8, 1 | vecteur << 16)

    def invalider(n):
        debut = (n - 1) * 32
        exiger(r64(0x80) == r64(0x88) == debut and not r32(0x34), "File non vierge")
        write(
            queue + debut,
            struct.pack("<4Q", handle << 32 | 0x14, 0, n << 32 | 0x25, recu),
        )
        reg(unite + 0x88, 8, debut + 32)
        until(lambda: reg(recu) == n)
        exiger(r64(0x80) == r64(0x88) == debut + 32 and not r32(0x34), "Fin IEC/WAIT")
        return [r64(0x80), reg(recu)]

    ouverture = invalider(1)
    reg(0x5000, 8, unite)
    reg(0x5008, val=int(eim))
    q.call("cont")
    until(lambda: reg(0x6040) == 1)
    mesure = list(struct.unpack("<4Q", read(0x6000, 32)))
    exiger(
        mesure == [r32(0), r64(8), r64(16), r32(28)], "Lecture native VER/CAP/ECAP/GSTS"
    )
    # Ce témoin crée ses propres ressources PCI sur une machine neuve. La
    # production ne peut employer ces adresses ni prendre la place du firmware.
    (dev,) = [
        d
        for bus in q.call("query-pci")
        for d in bus["devices"]
        if d.get("qdev_id") == "ethernet"
    ]
    bars = {r["bar"]: r["size"] for r in dev["regions"] if r["type"] == "memory"}
    bar0 = 0xC0000000
    pci(rid, 0x10, bar0)
    pos = cfg(0x34) & 255
    caps = {}
    vus = set()
    while pos:
        exiger(64 <= pos <= 252 and pos % 4 == 0 and pos not in vus, "Capacités PCI")
        vus.add(pos)
        mot = cfg(pos)
        caps[mot & 255] = pos
        pos = mot >> 8
    cap = caps[17 if msix else 5]
    ctl = cfg(cap + 2)
    adresse = 0xFEE00010 | (handle << 5)
    if msix:
        t, p = pci(rid, cap + 4), pci(rid, cap + 8)
        n = (ctl & 0x7FF) + 1
        exiger(t & 7 == p & 7 and 0 < (t & 7) < 6, "BAR MSI-X du 82574L")
        taille = bars[t & 7]
        toff, poff = t & ~7, p & ~7
        exiger(
            toff + n * 16 <= taille
            and poff + ((n + 63) // 64) * 8 <= taille
            and (toff + n * 16 <= poff or poff + ((n + 63) // 64) * 8 <= toff),
            "Table ou PBA hors BAR",
        )
        base = 0xC1000000
        pci(rid, 0x10 + 4 * (t & 7), base)
    conf(4, 6 | (1 << 10))
    if msix:
        entry = base + toff
        pending = base + poff
        conf(cap + 2, ctl | 0xC000)
        reg(entry + 12, val=1)
        reg(entry, val=adresse)
        reg(entry + 4, val=0)
        reg(entry + 8, val=0)
        reg(bar0 + 0xE4, val=8 << 16)
        reg(entry + 12, val=0)
        conf(cap + 2, ctl | 0x8000)
    else:
        pci(rid, cap + 4, adresse)
        if ctl & 128:
            pci(rid, cap + 8, 0)
        conf(cap + (12 if ctl & 128 else 8), 0)
        conf(cap + 2, ctl | 1)
    reg(bar0 + 0xD8, val=0xFFFFFFFF)
    reg(bar0 + 0xC0)
    cause = 4
    reg(bar0 + 0xD0, val=cause | (1 << 24 if msix else 0))
    reg(bar0 + 0xC8, val=cause)
    if mauvaise_source:
        # Le remappeur doit signaler lui-même la source fautive. Un simple
        # délai sans interruption ne permettrait pas de distinguer un NIC muet.
        until(lambda: r32(0x34) & 2)
        q.call("stop")
        index_erreur = (r32(0x34) >> 8) & 255
        offset = ((r64(8) >> 24) & 0x3FF) * 16 + 16 * index_erreur
        exiger(unite + offset + 15 <= fin, "Enregistrement hors aperture")
        erreur = r64(offset + 8)
        exiger(
            erreur >> 63 and erreur & 0xFFFF == rid and (erreur >> 32) & 255 == 0x26,
            "Refus VT-d non attribué au SID Ethernet",
        )
        exiger(
            reg(0x6044) == reg(0x6048) == 0 and avant == q.stats(),
            "IRQ livrée ou activité du témoin",
        )
        return dict(
            mode=mode,
            source="MSI-X" if msix else "MSI",
            rid=rid,
            sid_admis=sid_admis,
            faute=erreur,
            raison=0x26,
            isr=0,
            eoi=0,
            sata=avant,
            quarantaine=True,
        )
    try:
        until(lambda: reg(0x6048) >= 1)
    except TimeoutError:
        Path("attente.json").write_text(
            json.dumps(
                dict(
                    compteurs=[reg(0x6040 + i) for i in (0, 4, 8)],
                    cpu=hmp(q, "info registers"),
                    lapic=hmp(q, "info lapic"),
                    statut=q.call("query-status"),
                )
            )
        )
        raise
    reg(bar0 + 0xD8, val=0xFFFFFFFF)
    reg(bar0 + 0xC0)
    if msix:
        reg(entry + 12, val=1)
        conf(cap + 2, ctl | 0x4000)
        exiger(reg(entry + 12) & 1 and reg(pending, 8) == 0, "Masque ou PBA")
    else:
        conf(cap + 2, ctl & ~1)
    exiger(cfg(cap + 2) & (0x8000 if msix else 1) == 0, "Source reste active")
    reg(table, 8, 0)
    reg(table + 8, 8, 0)
    reg(0x6050, val=2)
    until(lambda: reg(0x6054) != 0)
    exiger(
        reg(0x6054) == 2
        and reg(recu) == 2
        and r64(0x80) == r64(0x88) == 64
        and read(queue + 32, 32)
        == struct.pack("<4Q", handle << 32 | 0x14, 0, 2 << 32 | 0x25, recu)
        and not r32(0x34),
        "Purge sélective native et statut de fin",
    )
    fermeture = [r64(0x80), reg(recu)]
    q.call("stop")
    lapic = hmp(q, "info lapic")
    for label in ("IRR", "ISR"):
        (row,) = re.findall("^" + label + r"[ \t]+([^\r\n]+)", lapic, re.M)
        if row.strip() != "(none)":
            for value in row.split():
                m = re.fullmatch(r"(\d{1,3})(?:\(level\))?", value)
                exiger(
                    m and int(m[1]) != vecteur,
                    "Vecteur toujours en attente ou état LAPIC inconnu",
                )
    exiger(
        reg(0x6044) == reg(0x6048) >= 1 and read(irta, 256) == bytes(256),
        "ISR, EOI ou route résiduelle",
    )
    exiger(avant == q.stats(), "Activité SATA")
    exiger(
        tables == read(domaine, 4 * 4096) and r64(32) == domaine and r32(28) & te,
        "Tables ou état DMA modifiés",
    )
    return dict(
        mode=mode,
        source="MSI-X" if msix else "MSI",
        rid=rid,
        vecteur=vecteur,
        registres_natifs=mesure,
        ouverture=ouverture,
        retrait=fermeture,
        isr=reg(0x6044),
        eoi=reg(0x6048),
        lapic=lapic,
        sata=avant,
        barres=bars,
        domaines={rid: 1, sata_rid: 2},
        racine=domaine,
        tables_sha256=sha256(tables).hexdigest(),
    )


def lancer(root, mode, msix, mauvaise_source=False):
    d = root / (
        mode
        + ("-msix" if msix else "-msi")
        + ("-sid-refuse" if mauvaise_source else "")
    )
    d.mkdir()
    os.chdir(d)
    with Path("interne.raw").open("xb") as f:
        f.truncate(4 << 20)
    disque = lambda: sha256(Path("interne.raw").read_bytes()).hexdigest()
    origine = disque()
    cmd = [
        "qemu-system-x86_64",
        "-machine",
        "q35,accel=tcg",
        "-cpu",
        "max,vendor=GenuineIntel,+x2apic",
        "-m",
        "64M",
        "-smp",
        "1",
        "-nodefaults",
        "-display",
        "none",
        "-serial",
        "none",
        "-monitor",
        "none",
        "-S",
        "-bios",
        root / "sonde.rom",
        "-qmp",
        "stdio",
        "-qtest",
        "unix:bus,server=on,wait=off",
        "-qtest-log",
        "/dev/null",
        "-device",
        "intel-iommu,intremap=on,eim=" + ("on" if mode == "x2apic" else "off"),
        "-netdev",
        "hubport,id=clos,hubid=0",
        "-device",
        "e1000e,id=ethernet,addr=03.0,netdev=clos,romfile=",
        "-drive",
        "if=none,id=interne,format=raw,file=interne.raw",
        "-device",
        "ide-hd,drive=interne,bus=ide.0",
        "-D",
        "trace.log",
        "-trace",
        "vtd_ir_remap*",
        "-trace",
        "e1000e_irq_*notify*",
    ]
    with Path("qemu.log").open("xb") as log, subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log, bufsize=0
    ) as proc:
        try:
            q = Qmp(proc)
            with socket.socket(socket.AF_UNIX) as s:
                s.settimeout(8)
                s.connect("bus")
                with s.makefile("rwb", buffering=0) as io:
                    result = essai(q, io, mode, msix, mauvaise_source)
        finally:
            proc.terminate()
            proc.wait(timeout=10)
    exiger(disque() == origine, "Intégrité du témoin")
    trace = Path("trace.log").read_text()
    tentative = "vtd_ir_remap_msi_req addr 0xfee000b0 data 0x0"
    livraison = "vtd_ir_remap_msi (addr 0xfee000b0, data 0x0)"
    notification = "e1000e_irq_msix_notify_vec " if msix else "e1000e_irq_msi_notify "
    exiger(
        tentative in trace
        and notification in trace
        and (livraison in trace) != mauvaise_source,
        "Trace indépendante du vecteur Ethernet",
    )
    if mauvaise_source:
        exiger(
            "invalid IRTE SID (index=5, sid=24, source_id=25)"
            in Path("qemu.log").read_text(),
            "Diagnostic du remappeur sans attribution",
        )
    result["sha256_sata"] = origine
    Path("resultat.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    a = p.parse_args()
    root = repertoire(a.sortie, neuf=True)
    construire(root)
    with qualification(
        NOVA.parent.parent / "OS-worktrees",
        {},
        action="82574L IRQ remappées, ROM témoin",
    ):
        for mode in ("xapic", "x2apic"):
            for msix in (False, True):
                for mauvaise_source in (False, True):
                    lancer(root, mode, msix, mauvaise_source)
