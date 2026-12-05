# SPDX-License-Identifier: MIT
"""Relecture privée des quatre images QR 3415574c. No camera files are published."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

A = Path(__file__).resolve().parents[3] / "boot/preparation-a8"
sys.path.insert(0, str(A))
from verifier_photos_pi import CAS, verifier, assembler, decoder, exiger


def lire(lecteur, image):
    return subprocess.check_output([lecteur, image], text=True).splitlines()


def planche(p, source, lecteur, n):
    # Géométrie de ces deux photos uniquement. Recentrage du symbole en
    # bord droit du Dynabook. Aucun octet du rapport attendu ne sert au décodage.
    nb, x, y, w, h, pente = ((22,89,124,56.5,55.5,.4) if n == 5691
                              else (18,70,125,56,55.5,-.25))
    original, tuile = p/"original.png", p/"tuile.png"
    subprocess.run(["sips","-s","format","png",source,"--out",original],
                   check=True,stdout=subprocess.DEVNULL)
    pages = set()
    for i in range(nb):
        a = round((x+i%8*w-(i//8)*1.4)*4032/520)
        b = round((y+i//8*h+pente*(i%8))*4032/520)
        essais = [(448, 0, 0, "-contrast-stretch 5%x5% -bordercolor white -border 50 -resize 180%")]
        for dx, dy in ((0, 0), (32, 15)):
            for style in ("", "-normalize -resize 240%", "-unsharp 0x1+1.3+0.02 -resize 170%",
                          "-threshold 55% -scale 200%", "-lat 23x23+4% -scale 240%",
                          "-normalize -unsharp 0x0.7+2+0 -resize 320%", "-auto-level -threshold 44%",
                          "-auto-level -threshold 63%", "-resize 200% -rotate 90"):
                essais.append((460, dx, dy, style+" -bordercolor white -border 70"))
        for taille, dx, dy, style in essais:
            gauche, haut = a-taille//2+dx, b-taille//2+dy
            subprocess.run(["magick",original,"-crop",f"{taille}x{taille}+{gauche}+{haut}",
                            "+repage","-colorspace","gray",*style.split(),tuile],check=True)
            pages.update(lire(lecteur,tuile))
            if any(int.from_bytes(bytes.fromhex(s[5:])[6:8],"big")==i for s in pages):
                break
    lus = {int.from_bytes(bytes.fromhex(s[5:])[6:8], "big") for s in pages}
    exiger(len(pages)==nb and lus==set(range(nb)), f"{n} pages absentes {sorted(set(range(nb))-lus)}")
    return sorted(pages)


def ponts(j):
    fs = {r["bdf"]:{m["offset"]:int(m["brut"],16) for m in r["mots"]}
          for r in j["enregistrements"] if r["type"]=="fonction_native"}
    gpu, alx = fs["0000:00:01.0"], fs["0000:00:1c.3"]
    # Suivre uniquement les en-têtes déjà observés. Ne jamais interpoler un mot absent.
    def chaine(m):
        vus, pos = {}, 0x100
        while pos:
            exiger(pos in m and pos not in vus,"Chaîne incomplète")
            vus[pos]=m[pos]&65535
            pos=m[pos]>>20
        return vus
    exiger(13 not in chaine(gpu).values() and chaine(alx)[0x140]==13 and
           alx[0x144]==15,"Contrôle des deux chemins ACS")
    return dict(acs_gpu_annonce=False,acs_alx_cap="000f",acs_alx_ctl="0000")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for nom in ("photos","lecteur","travail"):
        cli.add_argument(nom,type=Path)
    args=cli.parse_args()
    bilans=[]
    with tempfile.TemporaryDirectory(dir=args.travail) as tmp:
        p=Path(tmp)
        for cas in CAS:
            numero=cas[0]
            d=p/numero
            d.mkdir()
            pages=lire(args.lecteur,args.photos/("IMG_"+numero+".HEIC"))
            b=assembler(pages)
            j=decoder(b)
            (d/"pages.txt").write_text("\n".join(pages)+"\n")
            (d/"rapport.bin").write_bytes(b)
            (d/"rapport.json").write_text(json.dumps(j))
            bilan=verifier(p,*cas)
            n=int(numero)+1
            brut=planche(p,args.photos/f"IMG_{n}.HEIC",args.lecteur,n)
            exiger(all(bytes.fromhex(s[5:])[4]==0 for s in brut) and assembler(brut)==b,
                   "Différence entre les deux démarrages")
            bilan.update(photo_brute=f"IMG_{n}",pages_brutes=len(brut),identiques=True)
            if numero=="5693":
                bilan.update(ponts(j))
            bilans.append(bilan)
    print(json.dumps(bilans,indent=2))


if __name__=="__main__":
    main()
