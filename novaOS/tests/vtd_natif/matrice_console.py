"""Rejouer les modes annoncés par la VM témoin, avec le même verrou et le même magasin."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def essai(racine, largeur, hauteur, carte):
    serie = f"v{largeur}x{hauteur}" if carte == "VGA" else "bochs1366"
    commande = [sys.executable, "-B", str(Path(__file__).with_name("mmio.py")), str(racine),
                "candidat", "mono", "--serie", serie, "--video", "--mode-video",
                str(largeur), str(hauteur), "--carte-video", carte]
    r = subprocess.run(commande, capture_output=True, text=True)
    if r.returncode:
        run = racine/"inactif"/("mmio-final-mono-"+serie)
        ecart = (carte,largeur,hauteur) == ("VGA",1366,768)
        if ecart and r.stderr.rstrip().endswith("GOP et capture divergents") and (run/"ecran.ppm").is_file():
            with (run/"ecran.ppm").open("rb") as f:
                if f.readline() == b"P6\n" and f.readline() == b"1360 768\n":
                    print("VGA 1366x768 : écart de scanout conservé")
                    return
        sys.stderr.write(r.stderr)
        raise subprocess.CalledProcessError(r.returncode, commande)
    print(carte, largeur, hauteur, "OK")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("racine", type=Path)
    b = cli.parse_args().racine
    mono = json.loads((b/"inactif/mmio-final-mono-bar/resultat.json").read_bytes())
    for w,h in sorted(set(map(tuple,mono["gop"]["modes"])) | {(3840,2160)}):
        essai(b,w,h,"VGA")
    essai(b,1366,768,"bochs-display")
