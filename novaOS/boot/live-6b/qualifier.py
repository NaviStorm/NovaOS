"""Mesurer une image 6B depuis l'entrée EFI, sur fichiers ordinaires, avec le verrou QEMU."""
import argparse
import json
import re
import runpy
import struct
import subprocess
import sys
import time
from pathlib import Path

BOOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BOOT / "live-6a"), str(BOOT / "live-5z")]
from pixels import TEXTE, png, verifier
b = runpy.run_path(str(BOOT / "live-5z/banc.py"))
from acpi_fige import tables

PROFILS = {
    "1": (1, "1", "max,-x2apic", 256),
    "2": (2, "2,sockets=1,cores=2,threads=1", "max,-x2apic", 384),
    "4-smt": (4, "4,sockets=1,cores=2,threads=2", "max,vendor=GenuineIntel,+x2apic", 512),
    "6-discontinus": (6, "6,sockets=2,cores=3,threads=1", "max,-x2apic", 512),
    "8-smt": (8, "8,sockets=1,cores=4,threads=2", "max,vendor=GenuineIntel,-x2apic", 512),
    "16": (16, "16,sockets=1,cores=8,threads=2", "max,vendor=GenuineIntel,-x2apic", 1024),
}
ETAPES = {3: "Calibrage APIC", 5: "Attente ordonnanceurs", 8: "Preemption utilisateur", 9: "Calcul distribue", 12: "Rendez-vous", 15: "Termine"}

def attendre(motif, secondes=120):
    limite = time.monotonic() + secondes
    while time.monotonic() < limite:
        buf = Path("serie.log").read_bytes()
        match = re.search(motif, buf)
        if match:
            return match
        time.sleep(0.1)
    raise TimeoutError(f"Jalon série absent {motif!r}, fin {buf[-180:]!r}")

def etat_cpu(q):
    resultat = []
    for cpu in sorted(q.call("query-cpus-fast"), key=lambda v: v["cpu-index"]):
        n = cpu["cpu-index"]
        regs = q.call("human-monitor-command", **{"command-line": "info registers", "cpu-index": n})
        apic = q.call("qom-get", path=cpu["qom-path"], property="apic-id")
        resultat.append(dict(index=n, apic=apic, topologie=cpu["props"], registres=regs))
    return resultat


def processeurs_madt(q):
    """Extraire les CPU activés de la MADT hors invité, avant la première instruction EFI."""
    trouves = []

    def retenir(adresse, table):
        if table[:4] == b"APIC":
            trouves.append(table)

    tables(q, retenir)
    if len(trouves) != 1 or len(trouves[0]) < 44:
        raise ValueError("MADT absente, multiple ou tronquée")
    table = trouves[0]
    cpus = []
    offset = 44
    while offset < len(table):
        if len(table) - offset < 2:
            raise ValueError("En-tête MADT tronqué")
        typ, taille = table[offset:offset + 2]
        if taille < 2 or offset + taille > len(table):
            raise ValueError("Longueur de sous-table MADT")
        if typ == 0:
            if taille != 8:
                raise ValueError("Entrée LAPIC MADT")
            uid, apic, flags = struct.unpack_from("<BBI", table, offset + 2)
        elif typ == 9:
            if taille != 16:
                raise ValueError("Entrée x2APIC MADT")
            apic, flags, uid = struct.unpack_from("<III", table, offset + 4)
        if typ in (0, 9) and flags & 1:
            cpus.append(dict(uid=uid, apic=apic, type=typ))
        offset += taille
    if len(set(c["uid"] for c in cpus)) != len(cpus):
        raise ValueError("UID ACPI dupliqué")
    Path("madt.bin").write_bytes(table)
    return cpus


def valider(out, build, image, fw, var, profil, panne, tcg, progression=False, calibrage=False, collecte=None):
    injection = panne
    refus_cal = calibrage and 5 <= injection <= 11
    if calibrage and injection in (12, 13):  # Repli RTC ou IRQ0 PIC masquée depuis le démarrage.
        panne = 0
    if calibrage and progression:
        raise ValueError("La capture intermédiaire 6B utilise la géométrie historique")
    n, topo, model, ram = PROFILS[profil]
    opts = dict(cpu_model=model, tcg_threads=tcg)
    elf = build / "stage/NOVAOS.ELF"
    syms = b["symboles"](elf, ("NOVA6B_PROGRES", "NOVA6A_JOURNAL", "novaos::boot::MP") +
                         (("NOVA6B_PANNE", "NOVA6B_ORDO_FIGE") if injection else ()) +
                         (("NOVA6B1_CAL", "NOVA6B1_IRQ") if calibrage else ()) +
                         (("novaos::smp::launch",) if progression else ()))
    if collecte:
        opts.update(collecte.options())
    if not injection:
        noms = subprocess.check_output(["llvm-nm", "--defined-only", elf])
        if any(nom in noms for nom in (b"NOVA6B_PANNE", b"NOVA6B_ORDO_FIGE")):
            raise ValueError("Crochet de panne dans le candidat")
    with b["machine"](out / "localisation", image, fw, var, ram, topo, **opts) as q:
        q.call("cont")
        try:
            entree = int(attendre(rb"NOVA5Z EFI entree=([a-f0-9]+)")[1], 16)
        except TimeoutError:
            q.call("stop")
            b["enregistrer"]("cpu.json", etat_cpu(q))
            q.call("screendump", filename="ecran.ppm")
            raise
    with b["machine"](out / "mesure", image, fw, var, ram, topo, **opts) as q:
        d = b["Debug"]()
        try:
            d.sock.settimeout(150)
            b["atteindre"](d, entree)
            st = struct.unpack_from("<Q", bytes.fromhex(d.command("g")), 24)[0]
            if b["gmem"](d, st, 8) != b"IBI SYST":
                raise ValueError("Entrée EFI")
            if collecte:
                collecte.entree(q, d, entree)
            madt = processeurs_madt(q)
            sata = q.stats()
            pci_efi = b["state"](q)["pci"]
            canari = b["digest"](Path("interne.raw"))
            for event in b["TRACE"]:
                q.call("trace-event-set-state", name=event, enable=True)
            b["atteindre"](d, syms["nova_start"])
            if collecte:
                collecte.noyau(q)
            mem = b["relais_memoire"](d, syms, elf)
            mp_ptr = int.from_bytes(b["gmem"](d, syms["novaos::boot::MP"] + 40, 8), "little")
            rev, flags, bsp, count, infos = struct.unpack("<QIIQQ", b["gmem"](d, mp_ptr, 32))
            if count != n:
                raise ValueError("Nombre de CPU remis par Limine")
            entries = struct.unpack(f"<{n}Q", b["gmem"](d, infos, n * 8))
            limine = [struct.unpack("<II", b["gmem"](d, x, 8)) for x in entries]
            if injection:
                addr = syms["NOVA6B_PANNE"]
                if b["gmem"](d, addr, 1) != bytes(1) or d.command(f"M{addr:x},1:{injection:02x}") != "OK" or b["gmem"](d, addr, 1) != bytes([injection]):
                    raise ValueError("Sélecteur du seul ELF de pannes")
            b["atteindre"](d, syms["novaos::sched::start"])
            pages = b["controle_pages"](q, syms, ram, mem)
            if collecte:
                collecte.prefixe(d)
            if progression:
                b["atteindre"](d, syms["novaos::smp::launch"])
                etat = struct.unpack("<5Q", b["gmem"](d, syms["NOVA6B_PROGRES"], 40))
                if etat != (4, 1, 1, 0, 0):
                    raise ValueError(f"État avant la remise aux secondaires {etat}")
                ids = [bsp] + [apic for _, apic in limine if apic != bsp]
                lignes = TEXTE[:4] + ["", "", f"CPU {n:02} partis 01 sched 01",
                                       "RDV 0000 finis 0000", "Etape Lancement AP"]
                for i in range(0, n, 2):
                    lignes.append(f"APIC {i:02}: " + " ".join(f"{x:08x}" for x in ids[i:i + 2]))
                q.call("screendump", filename="lancement.ppm")
                capture = Path("lancement.ppm").read_bytes()
                verifier(capture, lignes, hauteur=232)
                Path("lancement.png").write_bytes(png(capture))
                b["enregistrer"]("lancement.json", dict(etat=etat, lignes=lignes, rip=d.pc()))
            q.call("cont")
            blocage = 0
            if panne == 4:
                limite = time.monotonic() + 20
                while time.monotonic() < limite:
                    time.sleep(0.1)
                    q.call("stop")
                    blocage = int.from_bytes(b["gmem"](d, syms["NOVA6B_ORDO_FIGE"], 8), "little")
                    if blocage == 2:
                        etat = struct.unpack("<5Q", b["gmem"](d, syms["NOVA6B_PROGRES"], 40))
                        processeurs = etat_cpu(q)
                        r = processeurs[1]["registres"]
                        if etat != (8, 3, 3, 0, 0) or "HLT=0" not in r or int(re.search(r"RFL=([0-9a-f]+)", r)[1], 16) & 0x200:
                            raise ValueError("Arrêt local avant réordonnancement non observé")
                        b["enregistrer"]("blocage.json", dict(cpu=processeurs, etat=etat, masque=blocage))
                    q.call("cont")
                    if blocage == 2:
                        break
                else:
                    raise TimeoutError("Secondaire bloqué avant dispatch non observé")
            temoignage = attendre(rb"NOVA6A journal=(0x[0-9a-f]+) refus=R(\d\d)")
            time.sleep(0.25)
            q.call("stop")
            cpus = etat_cpu(q)
            phase, partis, sched, arrives, finis = struct.unpack("<5Q", b["gmem"](d, syms["NOVA6B_PROGRES"], 40))
            journal = int.from_bytes(b["gmem"](d, syms["NOVA6A_JOURNAL"], 8), "little")
            mask = (1 << n) - 1
            goal = mask >> 1 if panne == 1 else mask
            if refus_cal:
                goal = 1
            attendu = 3 if refus_cal else {0: 15, 1: 5, 2: 12, 3: 9, 4: 8}[panne]
            if (len(cpus), phase, partis, sched, journal) != (n, attendu, goal, goal, 0x50017 if panne else 31):
                raise ValueError(f"Etat {phase=} {partis=:x} {sched=:x} {journal=:x}")
            if int(temoignage[1], 16) != journal or int(temoignage[2]) != (5 if panne else 0):
                raise ValueError("Journal série discordant")
            rendezvous_attendu = {0: (mask, mask), 1: (0, 0), 2: (mask >> 1, 0), 3: (0, 0), 4: (0, 0)}
            if (arrives, finis) != ((0, 0) if refus_cal else rendezvous_attendu[panne]):
                raise ValueError("Masques de rendez-vous")
            ids = [c["apic"] for c in cpus]
            if sorted(ids) != sorted(x[1] for x in limine) or bsp not in ids:
                raise ValueError("Topologie Limine et QOM")
            if sorted(c["apic"] for c in madt) != sorted(ids):
                raise ValueError("Identités MADT et QOM")
            if "smt" in profil or profil == "16":
                if {c["topologie"]["thread-id"] for c in cpus} != {0, 1}:
                    raise ValueError("SMT absent")
            serie = Path("serie.log").read_text(errors="replace")
            if panne == 4 and "processus utilisateur sans progression" not in serie:
                raise ValueError("Panne d’ordonnancement masquée par un autre refus")
            if n > 1 and injection != 11 and ("SMP LAPIC " + ("x2APIC" if flags & 1 else "xAPIC")) not in serie:
                raise ValueError("Mode APIC")
            if profil == "4-smt" and not flags & 1:
                raise ValueError("x2APIC demandé mais absent")
            if not panne:
                lignes_cpu = re.findall(r"SMP cpu=(\d+) materiel=(\d+) ticks=\d+", serie)
                materiel = [v for _, v in sorted((int(a), int(v)) for a, v in lignes_cpu)]
                if sorted(materiel) != sorted(ids):
                    raise ValueError("Identités CPUID et QOM")
                ids = materiel
                procs = re.findall(r"SMP utilisateur pid=(\d+) cpu=(\d+) preemptions=(\d+) progres=(\d+)", serie)
                if (sorted(int(v[1]) for v in procs) != sorted(list(range(n))*2) or
                        len({v[0] for v in procs}) != 2 * n or not all(int(v[2]) and int(v[3]) for v in procs)):
                    raise ValueError("Préemption/utilisateur")
            if profil == "6-discontinus" and set(ids) == set(range(n)):
                raise ValueError("Topologie contiguë")
            for cpu in cpus:
                if panne == 1 and cpu["index"] == n - 1 or refus_cal and cpu["apic"] != bsp:
                    continue
                regs = cpu["registres"]
                if "HLT=1" not in regs or int(re.search(r"RFL=([a-f0-9]+)", regs)[1], 16) & 0x200:
                    raise ValueError("Arrêt local")
            active = [c for c in cpus if c["apic"] == bsp] if refus_cal else (cpus[:-1] if panne == 1 else cpus)
            piles = [int(re.search(r"RSP=([a-f0-9]+)", c["registres"])[1], 16) for c in active]
            if len(set(piles)) != len(active):
                raise ValueError("Piles CPU non distinctes")
            lignes = TEXTE[:4] + (["", "REFUS R05 - execution ou SMP"] if panne else [f"4  SMP verifie - {n:02} CPU", TEXTE[5]])
            lignes += [f"CPU {n:02} partis {partis.bit_count():02} sched {sched.bit_count():02}", f"RDV {arrives:04x} finis {finis:04x}", "Etape " + ETAPES[phase]]
            for i in range(0, n, 2):
                lignes.append(f"APIC {i:02}: "+" ".join(f"{x:08x}" for x in ids[i:i + 2]))
            details_cal = {}
            if calibrage:
                from observateur_apic import observer
                details_cal, panneau = observer(q, d, b["gmem"], syms, injection, flags)
                lignes += [""] * (17 - len(lignes)) + panneau
            if collecte:
                collecte.terminal(d, n, panne, phase, partis, sched, journal)
                lignes += [""] * (28 - len(lignes)) + ["Journal RAM - USB sans bail"]
            q.call("screendump", filename="terminal.ppm")
            pixels = Path("terminal.ppm").read_bytes()
            surface = verifier(pixels, lignes, hauteur=379 if collecte else 366 if calibrage else 232)
            Path("terminal.png").write_bytes(png(pixels))
            q.call("cont")
            time.sleep(0.25)
            q.call("stop")
            q.call("screendump", filename="stable.ppm")
            if Path("stable.ppm").read_bytes() != pixels:
                raise ValueError("Écran instable")
            if collecte:
                collecte.fin(q)
            fin = q.stats()
            if b["state"](q)["pci"] != pci_efi:
                raise ValueError("Configuration PCI modifiée")
            if fin != sata or b["digest"](Path("interne.raw")) != canari:
                raise ValueError("E/S SATA")
            for event in b["TRACE"]:
                q.call("trace-event-set-state", name=event, enable=False)
            rapport = dict(
                profil=profil, panne=injection, **details_cal, topologie=topo, cpu_model=model, tcg=tcg,
                ram_mio=ram, firmware=b["digest"](fw), variables=b["digest"](var),
                image=b["digest"](image), entree=entree, sata_efi=sata, sata_fin=fin,
                canari=canari, pci=pci_efi, madt=madt, limine=limine, limine_flags=flags,
                bsp_apic=bsp, cpu=cpus, phase=phase, masques=[partis, sched, arrives, finis],
                blocage_ordo=blocage, journal=journal, lignes=lignes, surface=surface, pages=pages,
                apic=re.findall(r"SMP LAPIC (\w+)", serie),
            )
        finally:
            d.sock.close()
    # QEMU a fermé sa trace : inclure toute écriture tamponnée.
    for ligne in (out / "mesure/transactions.log").read_text().splitlines():
        m = re.fullmatch(r"pci_cfg_write qemu-xhci ([0-9a-f:.]+) @0x4 <- (0x[0-9a-f]+)", ligne)
        if not m or pci_efi["0000:"+m[1]]["cmd"] != int(m[2], 16):
            raise ValueError("Transaction hors profil " + ligne)
    b["enregistrer"](out / "mesure/qualification.json", rapport)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("build", type=Path)
    p.add_argument("sortie", type=Path)
    p.add_argument("profil", choices=PROFILS)
    p.add_argument("--sha256", required=True)
    p.add_argument("--panne", type=int, choices=range(14), default=0)
    p.add_argument("--firmware", required=True, type=Path)
    p.add_argument("--variables", required=True, type=Path)
    p.add_argument("--calibrage", action="store_true", help="Contrôler le panneau APIC du profil 6B.1")
    p.add_argument("--progression", action="store_true", help="Observer aussi le panneau avant lancement des AP")
    p.add_argument("--tcg", choices=("multi", "single"), default="multi")
    a = p.parse_args()
    build = a.build.resolve()
    out = a.sortie.resolve()
    image = build / "novaos-live.img"
    if image.stat().st_size != 4005560320 or b["digest"](image) != a.sha256:
        raise ValueError("Image non identifiée")
    if a.panne > 4 and not a.calibrage:
        raise ValueError("Ces pannes exigent le noyau de qualification 6B.1")
    if a.panne and a.profil != "2":
        raise ValueError("Panne prévue à deux CPU")
    out.mkdir(parents=True, exist_ok=False)
    with b["qualification"](b["NOVA"].parents[1], {}):
        valider(out, build, image, a.firmware.resolve(), a.variables.resolve(),
                a.profil, a.panne, a.tcg, a.progression, a.calibrage)

if __name__ == "__main__":
    main()
