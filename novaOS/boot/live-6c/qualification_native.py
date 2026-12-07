"""Qualification QEMU de la livraison 6C. Chaque cellule crée un répertoire neuf."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

ICI=Path(__file__).resolve().parent
COMPACT="3d78315015d8eea8dcf26ca90ad7974a5e23b9c87339cd6c854744fe030dc1cc"
EXACT="0e09e225555b41690311b41a930f7906a01f7539b6210100fb39342d9bb74b05"
PANNE="08817de0f8cf311ed0c542bad4eb72b93b4ad3deb784ffbfecd1e1d6c50b80eb"
FIRMWARE="a4132996f10655e34692e520873bd6062512e01f3664527e6c1cdb52bac10f2a"
PLUGIN="8d37d4ab6f0d9424fd0c0156fcfad40e9f76bb43dfd6318b8170bf5e48eb381b"
CELLULES=[*(f"cpu-{n}" for n in (1,2,4,8,16)), "capacite-exacte","refus-r05",
          "signature","expire","rejeu","incoherent","absent","lecture-seule","clone",
          "substitution","retrait-apres-bail","partition-absente","fat-corrompue","coupure","serie"]


def lancer(a, nom):
    if nom=="refus-r05":
        build, media, sha, cas, opts=a.pannes,"novaos-live.img",PANNE,"nominal",["--cpus","2","--r05"]
    elif nom=="capacite-exacte":
        build, media, sha, cas, opts=a.normal,"novaos-4005560320.img",EXACT,"nominal",["--cpus","4"]
    else:
        build, media, sha=a.normal,"novaos-live.img",COMPACT
        cas, opts=nom,[]
        if nom.startswith("cpu-"):
            n=nom.split("-")[1]
            cas, opts="nominal",["--cpus",n,"--threads","2" if n in ("4","8") else "1"]
        elif nom=="serie":
            cas,opts="nominal",["--suite"]
        elif nom=="rejeu":
            opts=["--recu-anterieur",str(a.sortie/"cpu-1/recu6c.bin")]
    out=a.sortie/nom
    debut=time.monotonic()
    subprocess.run([sys.executable,"-B",str(ICI/"transfert.py"),str(out),str(build/media),
                    str(a.firmware),str(a.plugin),str(a.base5j),str(build),"--terminal",
                    "--sha-firmware",FIRMWARE,"--sha-plugin",PLUGIN,"--sha-image",sha,
                    "--symboles",str(build/"noyau-symbolise.elf"),"--natif",cas,*opts],check=True)
    (out/"duree.json").write_text(json.dumps({"secondes_banc_avec_verrou":time.monotonic()-debut})+"\n")


def cellules(sortie):
    for nom in CELLULES:
        if nom=="serie":
            for i in range(1,10):
                yield f"serie-{i}",sortie/"serie"/f"boot-{i}"
        else:
            yield nom,sortie/nom


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("sortie","normal","pannes","firmware","plugin","base5j"):
        p.add_argument(n,type=Path)
    p.add_argument("--cellule",action="append",choices=CELLULES)
    a=p.parse_args()
    a.sortie.mkdir(mode=0o700,exist_ok=True)
    for nom in a.cellule or CELLULES:
        lancer(a,nom)
