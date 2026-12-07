"""Q35 jetable. Le client et le pilote Ring 3 communiquent avec le 82574L QEMU de la même VM."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import time

from invite import BASE, HERE, NOVA, construire, repertoire
from qemu_82574 import Qmp, acces_qtest, exiger, legacy, qualification, until

MAC = bytes.fromhex("525400123456")
PAIR = bytes.fromhex("024e56000001")
IOVAS = [0x1000, 0x2000] + [
    base + 4096 * i for base in (0x100000, 0x200000) for i in range(128)
]
DROITS = [3, 3] + [1] * 128 + [2] * 128
RING_BASES = [
    (0x3800, 4096),
    (0x3804, 0),
    (0x3808, 4096),
    (0x3810, 0),
    (0x3818, 0),
    (0x2800, 8192),
    (0x2804, 0),
    (0x2808, 4096),
    (0x2810, 0),
    (0x2818, 0),
]
PHY_QEMU = 0x01410CB1


class Controleur:
    def __init__(self, q, io, peer, frames, mailbox):
        self.q, self.peer = q, peer
        self.reg, self.write, self.read, self.pci = acces_qtest(io)
        self.tx = self.termine = self.pretes = self.rx = self.bases = 0
        self.actif = self.negocie = False
        self.frames = frames
        self.mailbox = mailbox
        self.arret = 0
        self.moteurs = []
        self.trames = []
        self.temps = []
        self.observations = []
        self.unit = 0xFED90000
        exiger(
            len(set(frames + [mailbox])) == 268
            and all(0 < a < 256 << 20 and a % 4096 == 0 for a in frames + [mailbox]),
            "Cadres hôtes disjoints",
        )
        exiger(
            all(self.read(f, 4096) == bytes(4096) for f in frames),
            "Zone de qualification déjà utilisée",
        )
        self.pt = frames[:7]
        self.pages = dict(zip(IOVAS, frames[7:265], strict=True))
        self.tables_sata = frames[265:]
        self.avant = q.stats()

    def installer_temoin_stockage(self):
        # Fixture de laboratoire avant admission du NIC. Le SATA du banc est
        # placé dans son domaine fermé : aucune permission ni page de données.
        # Aucun registre du contrôleur SATA n'est écrit.
        u = self.unit
        exiger(
            self.reg(u + 28) == 0 and self.reg(u + 32, 8) == 0,
            "Racine VT-d préexistante",
        )
        satas = [rid for rid in range(256) if self.pci(rid, 8) >> 8 == 0x010601]
        exiger(len(satas) == 1, "Contrôleur AHCI témoin indéterminé")
        self.sata = satas[0]
        self.commande_sata = self.pci(self.sata, 4, size=2)
        ctx, empty = self.tables_sata
        self.reg(ctx + 16 * self.sata + 8, 8, 0x202)
        self.reg(ctx + 16 * self.sata, 8, empty | 1)
        self.reg(self.pt[0], 8, ctx | 1)
        self.reg(u + 32, 8, self.pt[0])
        self.reg(u + 24, val=1 << 30)
        self.reg(u + 24, val=1 << 31)
        releve = self.relever([self.pt[0], ctx, empty], set())
        exiger(
            releve == {self.sata: {"did": 2, "mappings": []}},
            "Témoin SATA ouvert avant le NIC",
        )
        self.sceau_sata = self.empreinte_sata()

    def empreinte_sata(self):
        # L'entrée de racine du bus SATA et toutes ses tables enfant.
        data = self.read(self.pt[0], 16) + b"".join(
            self.read(p, 4096) for p in self.tables_sata
        )
        return hashlib.sha256(data).hexdigest()

    def relever(self, tables, feuilles):
        u = self.unit
        unit = dict(
            ver=self.reg(u),
            gsts=self.reg(u + 28),
            rtaddr=self.reg(u + 32, 8),
            cap=self.reg(u + 8, 8),
        )
        exiger(unit["rtaddr"] == self.pt[0], "Racine commune remplacée")
        return legacy(unit, {p: self.read(p, 4096) for p in tables}, feuilles)

    def admettre(self):
        # Port PCIe neuf du seul banc. OVMF a réservé une fenêtre de hotplug.
        bridge = 3 << 3
        exiger(self.pci(bridge, 8) >> 8 == 0x060400, "Pont de qualification absent")
        bus = (self.pci(bridge, 0x18) >> 8) & 255
        win = self.pci(bridge, 0x20)
        debut = (win & 0xFFF0) << 16
        fin = (win & 0xFFF00000) | 0xFFFFF
        exiger(
            bus > 0
            and self.pci(bridge, 4, size=2) & 2
            and 0x10000000 <= debut
            and debut + 0x20000 <= fin + 1,
            "Fenêtre PCIe réservée absente",
        )
        self.rid = bus << 8
        exiger(self.pci(self.rid, 0) == 0xFFFFFFFF, "Le port PCIe est occupé")
        self.installer_temoin_stockage()
        exiger(
            self.reg(self.pt[0] + 16 * bus, 8) == 0, "Entrée du bus NIC déjà occupée"
        )
        self.q.call(
            "device_add",
            driver="e1000e",
            id="nic",
            bus="prise",
            addr="0",
            netdev="pair",
            mac="52:54:00:12:34:56",
            romfile="",
        )
        rid = self.rid
        exiger(
            self.pci(rid, 0) == 0x10D38086
            and self.pci(rid, 8) == 0x02000000
            and self.pci(rid, 4, size=2) & 7 == 0,
            "Fonction neuve divergente ou déjà active",
        )
        self.bar = debut
        self.pci(rid, 0x10, debut)
        self.pci(rid, 4, 2, 2)
        exiger(self.pci(rid, 0x10) & ~15 == debut, "BAR non assignée")
        t = self.pt
        self.reg(t[1], 8, t[2] | 1)
        self.reg(t[1] + 8, 8, 0x102)
        for i, j in [(2, 3), (3, 4), (4, 5)]:
            self.reg(t[i], 8, t[j] | 3)
        self.reg(t[4] + 8, 8, t[6] | 3)
        for a, d in zip(IOVAS, DROITS, strict=True):
            self.reg(t[5 + (a >> 21)] + 8 * ((a >> 12) & 511), 8, self.pages[a] | d)
        # Publier le nouveau contexte en dernier. Le RID est neuf et BME est fermé.
        self.reg(t[0] + 16 * bus, 8, t[1] | 1)
        self.verifier()
        self.q.call(
            "trace-event-set-state", name="e1000e_irq_legacy_notify", enable=True
        )

    def verifier(self):
        u = self.unit
        releve = self.relever(self.pt + self.tables_sata, set(self.pages.values()))
        exiger(
            set(releve) == {self.rid, self.sata}
            and releve[self.rid]["did"] == 1
            and releve[self.sata] == {"did": 2, "mappings": []}
            and self.empreinte_sata() == self.sceau_sata
            and self.pci(self.sata, 4, size=2) == self.commande_sata,
            "Domaine ou commande PCI du témoin modifiés",
        )
        feuilles = {
            a["iova"]: (a["cadre"], a["droits"]) for a in releve[self.rid]["mappings"]
        }
        exiger(
            feuilles
            == {a: (self.pages[a], d) for a, d in zip(IOVAS, DROITS, strict=True)},
            "Permission divergente",
        )
        exiger(self.reg(u + 0x34) & 127 == 0, "Faute VT-d")
        self.observations.append((self.tx, self.rx, len(feuilles)))

    def mdio(self, idx, v=None):
        cmd = (
            (1 << 21)
            | (idx << 16)
            | ((2 if v is None else 1) << 26)
            | (0 if v is None else v)
        )
        self.reg(self.bar + 32, val=cmd)
        r = until(lambda: (val if (val := self.reg(self.bar + 32)) & (1 << 28) else 0))
        exiger(r & (1 << 30) == 0 and (r >> 16) & 31 == idx, "Réponse MDIC")
        return r & 0xFFFF

    def gpa(self, adresse, longueur):
        page, offset = divmod(adresse, 4096)
        exiger(0 < longueur <= 4096 - offset, "Intervalle DMA invalide")
        return self.pages[page * 4096] + offset

    def pair_echo(self, frame):
        def exact(n):
            data = bytearray()
            while len(data) < n:
                v = self.peer.recv(n - len(data))
                if not v:
                    raise EOFError("Pair fermé")
                data += v
            return bytes(data)

        n = struct.unpack("!I", exact(4))[0]
        exiger(n == len(frame) and n in (60, 1514), "Taille de la trame TX")
        recu = exact(n)
        exiger(
            recu == frame and recu[:14] == PAIR + MAC + b"\x88\xb5",
            "TX différente sur le fil",
        )
        pos = 15 if self.tx < 16 else 18
        retour = MAC + PAIR + recu[12:pos] + bytes(b ^ 0xA5 for b in recu[pos:])
        self.peer.sendall(struct.pack("!I", n) + retour)
        self.trames.extend((recu, retour))

    def executer(self, m, data):
        r = self.reg
        b = self.bar
        op = m[0]
        if op == 1 and m == b"\x01" and not self.actif:
            return (
                struct.pack(
                    "<BIBIII",
                    1,
                    self.pci(self.rid, 0),
                    0,
                    0x020000,
                    r(b + 0x5400),
                    r(b + 0x5404),
                )
                + PAIR
                + b"\x88\xb5"
                + struct.pack("<5Q", 4096, 8192, 0, 0x100000, 0x200000)
            ), b""
        if op == 14 and len(m) == 1 and self.bases == 0:
            samples = [(self.mdio(2) << 16) | self.mdio(3) for _ in range(2)]
            exiger(samples == [PHY_QEMU] * 2, "PHY 82574L inattendu")
            return (
                struct.pack(
                    "<BIHBB5I",
                    1,
                    0x20000,
                    self.pci(self.rid, 4, size=2),
                    1,
                    1,
                    PHY_QEMU,
                    *samples,
                    0,
                    0,
                ),
                b"",
            )
        if op == 10 and self.bases < len(RING_BASES) and not self.actif:
            _, bits, reg, val = struct.unpack("<BBHI", m)
            exiger(
                bits == 32 and (reg, val) == RING_BASES[self.bases],
                "Registre de base hors délégation",
            )
            r(b + reg, val=val)
            self.bases += 1
        elif op == 11 and len(m) == 15 and self.bases == 10 and not self.negocie:
            bar, *commandes = struct.unpack_from("<H3I", m, 1)
            exiger(
                bar == 0x20 and commandes == [0x08200000, 0x08240000, 0x08290000],
                "Lecture PHY hors profil",
            )
            return struct.pack("<3H", *(self.mdio(i) for i in (0, 4, 9))), b""
        elif op == 12 and len(m) == 7 and self.bases == 10 and not self.negocie:
            bar, cmd = struct.unpack_from("<HI", m, 1)
            valeur = self.mdio(0) | 0x1200
            exiger(
                bar == 0x20 and cmd == (0x04200000 | valeur),
                "Commande BMCR hors profil",
            )
            self.mdio(0, valeur)
            self.negocie = True
        elif op == 16 and self.pretes == 8 and self.negocie and not self.actif:
            _, etape, reg, mask, val = struct.unpack("<BBHII", m)
            permis = [
                (0x5008, 0x8000, 0x8000),
                (0x100, 0xFFFFFFFF, 0x04000002),
                (0x400, 0xFFFFFFFF, 0x400FA),
                (0xD0, 0x85, 0x85),
            ]
            exiger(
                etape == len(self.moteurs)
                and etape < 4
                and (reg, mask, val) == permis[etape],
                "Politique MAC",
            )
            self.moteurs.append((reg, mask, val))
        elif op == 13 and len(m) == 1 and len(self.moteurs) == 4 and not self.actif:
            self.verifier()
            r(b + 0xD8, val=0xFFFFFFFF)
            r(b + 0xC0)
            for reg, mask, val in self.moteurs:
                ancien = 0 if reg == 0xD0 else r(b + reg)
                r(b + reg, val=(ancien & ~mask) | val)
            self.pci(self.rid, 4, 6, 2)
            self.actif = True
        elif op in (2, 15) and len(m) == 1 and self.negocie:
            if op == 15:
                exiger(
                    not self.actif and self.pretes == 0, "Attente PHY hors négociation"
                )
                fin = time.monotonic() + 1
                while self.mdio(1) & 0x24 != 0x24 and time.monotonic() < fin:
                    time.sleep(0.005)
            return struct.pack("<HHI", self.mdio(1), self.mdio(1), r(b + 8)), b""
        elif op in (3, 4) and len(m) == 36:
            idx = m[1]
            serie = int.from_bytes(m[2:10], "little")
            desc = m[11:27]
            addr = int.from_bytes(desc[:8], "little")
            reg, bits, val, n = struct.unpack("<HBIH", m[27:])
            tx = op == 3
            compte = self.tx if tx else self.pretes
            exiger(
                idx == compte % 256
                and serie == compte + 1
                and bits == 32
                and m[10] == 16,
                "Index ou génération",
            )
            exiger(
                reg == (0x3818 if tx else 0x2818)
                and val == ((idx + 1) % 256 if tx else idx),
                "Doorbell étrangère",
            )
            exiger(
                addr == (0x100000 if tx else 0x200000) + 2048 * idx,
                "Buffer DMA étranger",
            )
            if tx:
                exiger(
                    self.actif
                    and self.tx - self.termine < 8
                    and n == len(data)
                    and 60 <= n <= 1514,
                    "Crédit TX",
                )
                exiger(
                    desc[8:] == struct.pack("<HBBI", n, 0, 11, 0),
                    "Commande TX non admise",
                )
                self.write(self.gpa(addr, n), data)
            else:
                exiger(
                    not data
                    and n == 0
                    and desc[8:] == bytes(8)
                    and self.pretes - self.rx < 8,
                    "Crédit RX",
                )
            self.write(self.gpa((0x1000 if tx else 0x2000) + idx * 16, 16), desc)
            r(b + reg, val=val)
            if tx:
                self.pair_echo(data)
                self.tx += 1
            else:
                self.pretes += 1
        elif op == 6 and len(m) == 2 and 1 <= m[1] <= 8 and self.actif:
            if self.termine == self.tx:
                return b"\x00", b""
            idx = self.termine % 256
            desc = self.read(self.gpa(4096 + idx * 16, 16), 16)
            if not desc[12] & 1:
                return b"\x00", b""
            self.termine += 1
            return struct.pack("<BIQH", 1, r(b + 0xC0), self.termine, idx) + desc, b""
        elif op == 5 and len(m) == 1 and self.actif:
            if self.rx == self.tx:
                return b"\x00", b""
            idx = self.rx % 256
            desc = self.read(self.gpa(8192 + 16 * idx, 16), 16)
            if not desc[8] & 1:
                return b"\x00", b""
            n = struct.unpack_from("<H", desc, 12)[0]
            exiger(60 <= n <= 1514 and self.rx < self.pretes, "Longueur RX matérielle")
            frame = self.read(self.gpa(0x200000 + idx * 2048, n), n)
            exiger(
                frame == self.trames[2 * self.rx + 1], "Octets RX différents du pair"
            )
            self.rx += 1
            return struct.pack("<BIQBH", 1, r(b + 0xC0), self.rx, idx, n) + desc, frame
        elif op == 17 and self.actif:
            _, etape, reg, mask, val = struct.unpack("<BBHII", m)
            permis = [(0xD8, 0xFFFFFFFF, 0xFFFFFFFF), (0x100, 2, 0), (0x400, 2, 0)]
            exiger(
                etape == self.arret and etape < 3 and (reg, mask, val) == permis[etape],
                "Arrêt hors politique",
            )
            ancien = 0 if reg == 0xD8 else r(b + reg)
            r(b + reg, val=(ancien & ~mask) | val)
            self.arret += 1
        elif op == 9 and m == bytes([9, 1]) and self.actif and self.arret == 3:
            exiger(
                self.tx == self.rx == self.termine == 36,
                "Comptes terminaux incohérents",
            )
            self.verifier()
            exiger(
                r(b + 0x100) & 2 == 0 and r(b + 0x400) & 2 == 0, "Files encore actives"
            )
            self.pci(self.rid, 4, 2, 2)
            self.actif = False
            return bytes([0, 1]), b""
        else:
            raise ValueError(f"Opération non admise {op} après {self.tx} TX")
        return b"\x00", b""

    def servir(self, proc):
        seq = 1
        base = self.mailbox + 0x100
        while proc.poll() is None:
            until(lambda: self.reg(base, 8) == seq)
            start = time.monotonic()
            n = self.reg(base + 16, 8)
            z = self.reg(base + 24, 8)
            exiger(1 <= n <= 128 and z <= 1514, "Message du relais invalide")
            msg = self.read(base + 64, n)
            data = self.read(base + 256, z) if z else b""
            reply, frame = self.executer(msg, data)
            self.write(base + 64, reply)
            if frame:
                self.write(base + 256, frame)
            self.reg(base + 32, 8, len(reply))
            self.reg(base + 40, 8, len(frame))
            self.reg(base + 8, 8, seq)
            self.temps.append(time.monotonic() - start)
            if msg[0] == 9:
                break
            seq += 1
        return seq


def capture(path, attendues):
    data = path.read_bytes()
    endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[data[:4]]
    exiger(struct.unpack_from(endian + "I", data, 20)[0] == 1, "PCAP non Ethernet")
    pos = 24
    for attendu in attendues:
        size, wire = struct.unpack_from(endian + "II", data, pos + 8)
        pos += 16
        exiger(
            size == wire == len(attendu) and attendu == data[pos : pos + size],
            "PCAP divergent",
        )
        pos += size
    exiger(pos == len(data), "Paquets supplémentaires")
    subprocess.run(["tcpdump", "-nn", "-r", path], check=True, capture_output=True)
    return hashlib.sha256(data).hexdigest()


def observer(out, media, kernel):
    firmware = (
        Path(subprocess.check_output(["brew", "--prefix", "qemu"], text=True).strip())
        / "share/qemu"
    )
    iso = out / "sonde.iso"
    subprocess.run(
        ["sh", NOVA / "scripts/iso.sh", "sdk-example", iso],
        env={
            **os.environ,
            "NOVA_KERNEL_ELF": str(kernel),
            "NOVA_ARCH": "x86_64",
            "NOVAOS_TMPDIR": str(out),
        },
        check=True,
        stdout=subprocess.DEVNULL,
    )
    os.chdir(out)
    with open("interne.raw", "xb") as f:
        f.truncate(4 << 20)
    digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    h = digest("interne.raw")
    rapport = {
        "base": BASE,
        "qemu": subprocess.check_output(
            ["qemu-system-x86_64", "--version"], text=True
        ).splitlines()[0],
        "elf": digest(media / "e1000e.elf"),
        "noyau_banc": digest(kernel),
        "canari_sha256": h,
    }
    with qualification(
        NOVA.parent.parent / "OS-worktrees",
        rapport,
        action="Client Ethernet v1 Ring3 sur 82574L QEMU",
    ):
        a, b = socket.socketpair()
        a.settimeout(4)
        args = [
            "qemu-system-x86_64",
            "-machine",
            "q35,accel=tcg",
            "-cpu",
            "max",
            "-m",
            "256",
            "-smp",
            "1",
            "-nodefaults",
            "-display",
            "none",
            "-monitor",
            "none",
            "-serial",
            "file:serie.log",
            "-D",
            "irq.log",
            "-vga",
            "std",
            "-no-reboot",
            "-qmp",
            "stdio",
            "-qtest",
            "unix:qtest.sock,server=on,wait=off",
            "-qtest-log",
            "/dev/null",
            "-drive",
            f"if=pflash,unit=0,format=raw,readonly=on,file={firmware/'edk2-x86_64-code.fd'}",
            "-drive",
            f"if=pflash,unit=1,format=raw,snapshot=on,file={firmware/'edk2-i386-vars.fd'}",
            "-drive",
            "if=none,id=cd,file=sonde.iso,media=cdrom,format=raw,readonly=on",
            "-device",
            "ide-cd,drive=cd,bus=ide.1,bootindex=1",
            "-drive",
            "if=none,id=interne,format=raw,file=interne.raw",
            "-device",
            "ide-hd,drive=interne,bus=ide.0",
            "-device",
            "intel-iommu,aw-bits=48,device-iotlb=off",
            "-device",
            "pcie-root-port,id=prise,addr=03.0,chassis=1,slot=1,mem-reserve=2M",
            "-netdev",
            f"socket,id=pair,fd={b.fileno()}",
            "-object",
            "filter-dump,id=cap,netdev=pair,file=pair.pcap",
        ]
        try:
            with open("qemu.log", "xb") as log, subprocess.Popen(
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
                    end = time.monotonic() + 35
                    while time.monotonic() < end:
                        serie = Path("serie.log").read_text(errors="replace")
                        marker = re.search(r"BANC PCI relais ([0-9a-f]+)", serie)
                        if marker:
                            break
                        if "Panique du noyau" in serie:
                            raise RuntimeError(serie[-700:])
                        time.sleep(0.025)
                    else:
                        raise TimeoutError("Aucune remise du relais")
                    frames = {
                        int(i): int(a, 16)
                        for i, a in re.findall(
                            r"BANC PCI cadre (\d+) ([0-9a-f]+)", serie
                        )
                    }
                    exiger(set(frames) == set(range(267)), "Cadres du noyau incomplets")
                    with socket.socket(socket.AF_UNIX) as s:
                        s.settimeout(8)
                        s.connect("qtest.sock")
                        with s.makefile("rwb", buffering=0) as io:
                            c = Controleur(
                                q,
                                io,
                                a,
                                [frames[i] for i in range(267)],
                                int(marker[1], 16),
                            )
                            c.admettre()
                            n = c.servir(proc)
                            until(
                                lambda: "Ethernet PCI qualification Ring3 terminee"
                                in Path("serie.log").read_text(errors="replace")
                            )
                            exiger(
                                q.stats() == c.avant, "E/S internes durant le parcours"
                            )
                            rapport.update(
                                tx=c.tx,
                                rx=c.rx,
                                octets_tx=sum(map(len, c.trames[::2])),
                                messages_prives=n,
                                temps_courtier_s=round(sum(c.temps), 4),
                                relectures_vtd=c.observations,
                                sata_domaine=2,
                                sata_feuilles=0,
                                sata_tables_avant=c.sceau_sata,
                                sata_tables_apres=c.empreinte_sata(),
                                permission_pages={"R": 128, "W": 128, "RW": 2},
                                pages_dma_retenues=258,
                                rx_encore_postes=c.pretes - c.rx,
                                interne_delta={
                                    "rd_bytes": 0,
                                    "wr_bytes": 0,
                                    "flush": 0,
                                },
                                journal=[
                                    l
                                    for l in Path("serie.log").read_text().splitlines()
                                    if l.startswith("Ethernet PCI")
                                ],
                            )
                    q.call("quit")
                    proc.wait(timeout=8)
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait(timeout=8)
            rapport["pcap_sha256"] = capture(out / "pair.pcap", c.trames)
            etats = [
                s.rsplit(" ", 1)[-1]
                for s in Path("irq.log").read_text().splitlines()
                if s.startswith("e1000e_irq_legacy_notify ")
            ]
            exiger(
                set(etats) == {"0", "1"} and digest("interne.raw") == h,
                "IRQ ou canari divergent",
            )
            rapport["intx"] = {
                "niveau_1": etats.count("1"),
                "niveau_0": etats.count("0"),
            }
        finally:
            a.close()
            b.close()
    (out / "integre.json").write_text(json.dumps(rapport, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("media", type=Path)
    p.add_argument("sortie", type=Path)
    opt = p.parse_args()
    out = repertoire(opt.sortie, neuf=True)
    media = opt.media.resolve(strict=True)
    observer(out, media, construire(out, media, emulation=True))
