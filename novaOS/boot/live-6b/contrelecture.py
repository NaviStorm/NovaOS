"""Contre-lecture hors VM du dossier 6B extrait, avec la bibliothèque standard."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live-6a"))
from pixels import TEXTE, png, verifier

CANDIDAT = "e687c26d8eaef6f21f4588b75720f4e76086504847daa572dbda9a75e92c3cd0"
PANNES = "fbef05169224fd69fd01a9570d9985856dd157888908f2643614e7766605b229"
PROFILS = {"1": 1, "2": 2, "4-smt": 4, "6-discontinus": 6, "8-smt": 8, "16": 16}
REFUS = {
    "panne-1": (5, [1, 1, 0, 0], "Attente ordonnanceurs"),
    "panne-2": (12, [3, 3, 1, 0], "Rendez-vous"),
    "panne-3": (9, [3, 3, 0, 0], "Calcul distribue"),
    "panne-4": (8, [3, 3, 0, 0], "Preemption utilisateur"),
}


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def ecran(dossier, nom, lignes):
    source = (dossier / (nom + ".ppm")).read_bytes()
    surface = verifier(source, lignes, hauteur=232)
    exiger(png(source) == (dossier / (nom + ".png")).read_bytes(), "Conversion PNG")
    return surface, hashlib.sha256(source).hexdigest()


def lignes_apic(ids):
    return [
        f"APIC {i:02}: " + " ".join(f"{valeur:08x}" for valeur in ids[i:i + 2])
        for i in range(0, len(ids), 2)
    ]


def verifier_cas(dossier):
    nom = dossier.name
    panne = nom in REFUS
    n = 2 if panne else PROFILS[nom]
    info = json.loads((dossier / "qualification.json").read_bytes())
    serie = (dossier / "serie.log").read_text()
    masque = (1 << n) - 1
    phase, masques, etape = REFUS[nom] if panne else (15, [masque] * 4, "Termine")
    exiger(info["phase"] == phase and info["masques"] == masques, "Étape ou masques RAM")
    exiger(info["image"] == (PANNES if panne else CANDIDAT), "Image incorrecte")
    exiger(info["journal"] == (0x50017 if panne else 31), "Journal RAM")
    exiger(f"NOVA6A journal={info['journal']:#x} refus=R{5 if panne else 0:02}" in serie,
           "Journal série")
    madt = (dossier / "madt.bin").read_bytes()
    exiger(madt[:4] == b"APIC" and len(madt) == int.from_bytes(madt[4:8], "little")
           and not sum(madt) % 256, "Intégrité MADT")
    cpu = info["cpu"]
    ids = [c["apic"] for c in cpu]
    exiger(len(cpu) == len(set(ids)) == n, "Nombre de processeurs indépendants")
    exiger(sorted(ids) == sorted(c["apic"] for c in info["madt"]) ==
           sorted(c[1] for c in info["limine"]), "Topologie ACPI, Limine et QOM")
    if nom == "6-discontinus":
        exiger(ids == [0, 1, 2, 4, 5, 6], "Identités non contiguës")
    if nom == "4-smt":
        exiger(info["limine_flags"] & 1 and "SMP LAPIC x2APIC" in serie, "Mode x2APIC")
    if not panne:
        mesures = sorted(tuple(map(int, m)) for m in re.findall(
            r"SMP cpu=(\d+) materiel=(\d+) ticks=(\d+)", serie))
        exiger([c for c, _, _ in mesures] == list(range(n)) and
               sorted(apic for _, apic, _ in mesures) == sorted(ids) and
               all(t >= 4 for _, _, t in mesures), "Présence et minuterie de chaque processeur")
        ids = [apic for _, apic, _ in mesures]
        taches = [tuple(map(int, m)) for m in re.findall(
            r"SMP utilisateur pid=(\d+) cpu=(\d+) preemptions=(\d+) progres=(\d+)", serie)]
        exiger(len({p for p, _, _, _ in taches}) == 2*n and
               sorted(c for _, c, _, _ in taches) == sorted(list(range(n))*2) and
               all(t > 0 and v > 0 for _, _, t, v in taches), "Préemptions Ring 3")
    if nom == "panne-4":
        avant = json.loads((dossier / "blocage.json").read_bytes())
        exiger(avant["masque"] == info["blocage_ordo"] == 2 and
               avant["etat"] == [8, 3, 3, 0, 0], "Secondaire sans distribution")
        registre = avant["cpu"][1]["registres"]
        exiger("HLT=0" in registre and not int(re.search(r"RFL=([0-9A-Fa-f]+)", registre)[1], 16) & 0x200,
               "Interruption avant choix du prochain thread")
        exiger("processus utilisateur sans progression" in serie, "Expiration du test de préemption")
    piles = set()
    actifs = cpu[:-1] if nom == "panne-1" else cpu
    for c in actifs:
        r = c["registres"]
        exiger("HLT=1" in r and not int(re.search(r"RFL=([0-9A-Fa-f]+)", r)[1], 16) & 0x200,
               "Arrêt CPU")
        piles.add(int(re.search(r"RSP=([0-9A-Fa-f]+)", r)[1], 16))
    exiger(len(piles) == len(actifs), "Piles CPU")
    a, s, r, f = masques
    demarres, planifies = bin(a).count("1"), bin(s).count("1")
    lignes = TEXTE[:4] + (["", "REFUS R05 - execution ou SMP"] if panne else
                           [f"4  SMP verifie - {n:02} CPU", TEXTE[5]])
    lignes += [f"CPU {n:02} partis {demarres:02} sched {planifies:02}",
               f"RDV {r:04x} finis {f:04x}", "Etape " + etape] + lignes_apic(ids)
    surface, empreinte = ecran(dossier, "terminal", lignes)
    exiger(surface == info["surface"] and
           empreinte == (dossier / "stable.sha256").read_text().strip(), "Stabilité du panneau")
    brut = (dossier / "compteurs-qmp.jsonl").read_text().splitlines()
    exiger(len(brut) == 2, "Nombre de relevés E/S")
    for ligne in brut:
        ligne_sata, = (d for d in json.loads(ligne) if d["device"] == "interne")
        stats = {k: v for k, v in ligne_sata["stats"].items() if k.endswith(("_bytes", "_operations"))}
        exiger(stats == info["sata_efi"] == info["sata_fin"], "Compteurs SATA")
    for ligne in (dossier / "transactions.log").read_text().splitlines():
        m = re.fullmatch(r"pci_cfg_write qemu-xhci ([0-9a-f:.]+) @0x4 <- (0x[0-9a-f]+)", ligne)
        exiger(m and info["pci"]["0000:" + m[1]]["cmd"] == int(m[2], 16),
               "Trace de périphérique hors profil")
    pages = info["pages"]
    exiger(pages["wp"] and pages["nxe"] and pages["groupes"] ==
           {"code": 220, "constantes": 1132, "donnees": 18, "requetes": 1}, "Permissions CPU")
    print(f"{nom}: {n} CPU, {surface[2]} pixels, R{5 if panne else 0:02}, delta SATA nul")


def relire(racine):
    for nom in (*PROFILS, *REFUS):
        verifier_cas(racine / nom)
    d = racine / "lancement-8"
    info = json.loads((d / "lancement.json").read_bytes())
    exiger(info["etat"] == [4, 1, 1, 0, 0], "État avant lancement des AP")
    lignes = TEXTE[:4] + ["", "", "CPU 08 partis 01 sched 01", "RDV 0000 finis 0000",
                           "Etape Lancement AP"] + lignes_apic(list(range(8)))
    ecran(d, "lancement", lignes)
    print("8 CPU: lancement des secondaires vérifié avant le rendez-vous")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dossier", type=Path)
    relire(parser.parse_args().dossier)
