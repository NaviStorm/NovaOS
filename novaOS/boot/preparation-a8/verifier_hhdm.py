# SPDX-License-Identifier: MIT
"""Relecture indépendante du couple de chargeurs et de la photographie R02."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from pixels_regression import comparer

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests/input_6d"))
from trame import PAPER, raster


def exiger(condition, motif):
    if not condition:
        raise ValueError(motif)


def refus(rgb, historique=False):
    lignes = {
        0: "NovaOS - Diagnostic noyau",
        1: "R02 HHDM herite",
        2: "Missing ffff800100000000",
        5: "REFUS R02 - memoire noyau",
        6: "CPU 04 partis 01 sched 00",
        7: "RDV 0000 finis 0000",
        8: "Etape Topologie Limine",
        9: "APIC 00: 00000000 00000002",
        10: "APIC 02: 00000004 00000006",
    }
    police = raster(1920, 1080, historique)
    attendu = bytearray(PAPER * (1920*1080))
    for rang, texte in lignes.items():
        for colonne, lettre in enumerate(texte, 1):
            cellule = police.glyph(lettre)
            pas = 3*police.dx
            for j in range(police.dy-2):
                debut = 3*((rang*police.dy+j)*1920+colonne*police.dx)
                attendu[debut:debut+pas] = cellule[j*pas:(j+1)*pas]
    exiger(rgb == attendu, "Photographie du refus R02")


def conserver(source, dossier):
    a = json.loads((source/"comparaison.json").read_bytes())
    # Écarter les séquences d’échappement du menu et les chemins de démarrage.
    ancien = a["essais"]["ancienne"]
    ancien["panique"] = [s for s in ancien["panique"] if s.startswith(("Initialisation mémoire", "SMP ", "NOVA6A "))]
    for nom in ("ancienne", "corrigee", "compacte"):
        image = source/nom/("refus.png" if nom=="ancienne" else "photo.ppm")
        subprocess.run(["magick", image, "-strip", dossier/("hhdm-"+nom+".png")], check=True)
    with (dossier/"comparaison.json").open("x") as sortie:
        json.dump(a, sortie, indent=2, sort_keys=True)
        sortie.write("\n")


def verifier(dossier, police):
    a = json.loads((dossier/"comparaison.json").read_bytes())
    q = json.loads((dossier/"qualification.json").read_bytes())
    exiger(a["elf"] == q["stage"]["NOVAOS.ELF"], "Même noyau")
    exiger(a["retrait"] and a["original"] == q["original"] and
           a["firmware"] == "32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a",
           "Magasins")
    precedent = a["original"]
    bases = q["banques"]["standard"]["avant"]["bases"]
    haut = 1 << 32
    for nom in ("ancienne", "corrigee", "compacte"):
        banque = a["banques"][nom]
        exiger(banque["avant"]["fichier"] == precedent and
               banque["avant"]["bases"] == bases == banque["apres"]["bases"], "Continuité 5M")
        precedent = banque["apres"]["fichier"]
        r = a["essais"][nom]
        exiger(r["avant"] == r["terminal"] and set(r["avant"]) == {"media1","interne","temoin_nvme"}
               and all(not v["wr_bytes"] for v in r["avant"].values()), "E/S")
        f = r["frontiere"]
        exiger(f["va"] == f["offset"]+haut == 0xffff800100000000 and
               f["ram"] == [haut, 256<<20, 0] and f["ram"] in r["carte"]["descripteurs"]
               and [7, haut, 65536, 15] in f["efi"], "RAM haute")
        m = f["instantane"]
        exiger(m["avant"] < m["apres"] and m["dernier_avant"] == m["dernier_apres"] == haut,
               "Scission du descripteur")
        ancien = nom == "ancienne"
        chemin = f["chemin"]
        exiger([e[0] for e in chemin] == ([39,30] if ancien else [39,30,21]), "Niveaux")
        for (shift, _, entree), (suivant, adresse, _) in zip(chemin, chemin[1:]):
            exiger(entree & 1 and adresse == (entree & 0x000ffffffffff000) +
                   8*((f["va"] >> suivant) & 511), f"Lien niveau {shift}")
        feuille = chemin[-1][2]
        png = dossier/("hhdm-"+nom+".png")
        ppm = subprocess.check_output(["magick", png, "-depth", "8", "ppm:-"])
        if ancien:
            exiger(m["copies"] == m["avant"] and m["dernier_copie"] < haut and
                   feuille == 0 and f["physique"] is None and
                   any("Missing" in s for s in r["panique"]) and
                   any("refus=R02" in s for s in r["panique"]), "Contre-exemple")
            exiger(ppm.startswith(b"P6\n1920 1080\n255\n"), "Dimensions R02")
            serie=q["cas"]["standard"]["serie"]
            ancienne=(False if "A8 Console paginee Spleen native | journal RAM" in serie else
                      "fine" if "A8 Console paginee Spleen fine | journal RAM" in serie else
                      "compacte" if "A8 Console paginee Spleen compacte | journal RAM" in serie else True)
            refus(ppm.split(b"\n",3)[3], ancienne)
        else:
            exiger(m["copies"] == m["apres"] and m["dernier_copie"] == haut and
                   feuille & 129 == 129 and feuille & 0x000fffffffe00000 == haut == f["physique"],
                   "Feuille de 2 Mio")
            pixels = comparer(ppm, r["serie"], police)
            exiger(pixels == r["pixels"] and not pixels["divergents"] and
                   r["apics"] == [0,2,4,6] and any("VERDICT PASSIF OK" in s for s in r["serie"]),
                   "Console et SMP")
        print(nom, m, "OK")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dossier", type=Path)
    p.add_argument("police", type=Path)
    p.add_argument("--conserver", type=Path)
    args = p.parse_args()
    if args.conserver:
        conserver(args.conserver, args.dossier)
    verifier(args.dossier, args.police)
