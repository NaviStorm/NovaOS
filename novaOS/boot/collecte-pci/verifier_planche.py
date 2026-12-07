# SPDX-License-Identifier: MIT
"""Vérifier les PNG terminaux, la reconstruction Vision et chaque pixel de la planche."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile
from photos import lire
from relire import assembler, decoder, exiger


def verifier(d, outils):
    q=json.loads((d/"qualification.json").read_bytes())
    with ZipFile(d/"traces.zip") as z:
        for nom in ("qr","qr_fragment","qr_haut","qr_brut"):
            m=q["cas"][nom]["pixels"]
            w,h=m["largeur"],m["hauteur_planche"]
            image=d/(nom+".png")
            b=lire(outils/"lire-qr",[image])
            exiger(b==assembler(z.read("pages-"+nom+".txt").decode().splitlines()),"Pixels et pages")
            exiger(not decoder(b)["budget_epuise"],"Rapport tronqué")
            with tempfile.TemporaryDirectory(dir=outils) as tmp:
                p=Path(tmp)
                (p/"rapport").write_bytes(b)
                r=subprocess.check_output([outils/"cargo/release/rendu",p/"rapport",p,str(w),str(h),
                    "brut" if nom=="qr_brut" else "zstd"],text=True)
                exiger(not r.startswith("REFUS"),"Rendu refusé")
                mono=(p/"planche.pgm").read_bytes().split(b"\n",3)[3]
                rgb=bytearray(len(mono)*3)
                for i in range(3):
                    rgb[i::3]=mono
                capture=subprocess.check_output(["magick",image,"-depth","8","rgb:-"])
                exiger(capture[:w*h*3]==rgb and hashlib.sha256(rgb).hexdigest()==m["planche"],
                       "Pixels de la planche divergents")
                print(nom,w,h,len(b),*r.split()[:5],hashlib.sha256(b).hexdigest(),"OK")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dossier",type=Path)
    cli.add_argument("outils",type=Path)
    a=cli.parse_args()
    verifier(a.dossier,a.outils)
