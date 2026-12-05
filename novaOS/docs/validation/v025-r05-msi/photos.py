# SPDX-License-Identifier: MIT
"""Comparer les planches privées d'une machine, sans publier leurs données."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parents[2] / "boot/collecte-pci"))
from relire import assembler, decoder


def verifier_materiel(numero, rapport):
    entrees = rapport["enregistrements"]
    if numero in (5712, 5713):
        chemin = ICI.parents[2] / "boot/preparation-a8/rejeu_bar/peg.pci"
        attendu = {}
        for ligne in chemin.read_text().splitlines():
            if ligne.strip() and not ligne.startswith("#"):
                bdf, *mots = ligne.split()
                attendu[bdf] = [tuple(int(v, 16) for v in mot.split("=")) for mot in mots]
        observe = {
            r["bdf"]: [(m["offset"], int(m["brut"], 16)) for m in r["mots"]]
            for r in entrees if r["type"] == "fonction_native" and r["bdf"] in attendu
        }
        if observe != attendu or len(observe) != 2 or sum(map(len, observe.values())) != 59:
            raise ValueError("Pont PEG ou GM107 différent du stimulus")
    else:
        versions = {int(r["base"], 16): r["lecture_passive"]["VER"]
                    for r in entrees if r["type"] == "unite_native"}
        if versions != {0xfed90000: 0x40, 0xfed91000: 0x10, 0xfed84000: 0x10, 0xfed85000: 0x10}:
            raise ValueError("Relevé DRHD différent")


def planche(image, lecteur, dossier, nb, x, y, dx, dy, pente, gauche):
    source = dossier / "original.png"
    case = dossier / "case.png"
    vue = dossier / "vue.png"
    subprocess.run(["sips", "-s", "format", "png", image, "--out", source],
                   check=True, stdout=subprocess.DEVNULL)
    for i in range(nb):
        ligne, colonne = divmod(i, 8)
        cx = round((x + colonne * dx - ligne * gauche) * 4032 / 650)
        cy = round((y + ligne * dy + colonne * pente) * 4032 / 650)
        trouve = set()
        for marge in (0, -2, 2, 4):
            cote = round((dx + marge) * 4032 / 650)
            cadre = f"{cote}x{cote}+{cx-cote//2}+{cy-cote//2}"
            filtres = ["-bordercolor", "white", "-border", "60"]
            if image.name == "IMG_5720.HEIC" and nb == 25 and i == 23:
                # Perspective mesurée sur la photo brute du Dynabook.
                # Les quatre coins proviennent exclusivement de cette case.
                cadre = "520x520+3460+1430"
                filtres = ["-define", "distort:viewport=654x654+0+0", "-filter", "point",
                           "-distort", "Perspective",
                           "47,45 0,0 497,51 654,0 495,491 654,654 47,485 0,654",
                           "+repage", "-threshold", "52%", "-scale", "872x872",
                           "-bordercolor", "white", "-border", "80"]
            subprocess.run(["magick", source, "-crop", cadre, "+repage", "-colorspace",
                            "gray", *filtres, case], check=True)
            for style in ("", "-contrast-stretch 5%x5% -resize 180%", "-normalize -resize 240%",
                          "-unsharp 0x1+1.3+0.02 -resize 240%", "-lat 23x23+4% -scale 240%",
                          "-resize 200% -rotate 90"):
                subprocess.run(["magick", case, *style.split(), vue], check=True)
                for s in subprocess.check_output([lecteur, vue], text=True).splitlines():
                    if s.startswith("NVP2:") and int.from_bytes(bytes.fromhex(s[5:])[6:8], "big") == i:
                        trouve.add(s)
                if trouve:
                    break
            if trouve:
                break
        if len(trouve) != 1:
            raise ValueError(f"Case {i} illisible ou ambiguë")
        yield trouve.pop()


def comparer(photos, lecteur, sortie, compresse, brut, geometrie):
    rapports = []
    for numero in (compresse, brut):
        image = photos / f"IMG_{numero}.HEIC"
        if numero == compresse:
            pages = subprocess.check_output([lecteur, image], text=True).splitlines()
        else:
            with tempfile.TemporaryDirectory(dir=sortie) as tmp:
                pages = list(planche(image, lecteur, Path(tmp), *geometrie))
        contenu = assembler(pages)
        rapport = decoder(contenu)
        empreinte = hashlib.sha256(contenu).hexdigest()
        if rapport["budget_epuise"] or rapport["sha256"] != empreinte:
            raise ValueError(f"Relevé incomplet {numero}")
        verifier_materiel(numero, rapport)
        with (sortie / f"{numero}.bin").open("xb") as f:
            f.write(contenu)
        with (sortie / f"{numero}.json").open("x") as f:
            json.dump(rapport, f, indent=2)
        print(numero, len(set(pages)), len(contenu), empreinte, flush=True)
        rapports.append(contenu)
    if rapports[0] != rapports[1]:
        raise ValueError("Divergence entre les planches")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("photos", "lecteur", "sortie"):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    args.sortie.mkdir(mode=0o700)
    comparer(args.photos, args.lecteur, args.sortie, 5712, 5713, (19, 74, 132, 74, 74, .68, .6))
    comparer(args.photos, args.lecteur, args.sortie, 5719, 5720, (25, 81, 120, 74.3, 73, .38, 1.8))
