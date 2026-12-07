# SPDX-License-Identifier: MIT
"""Photos locales, anciennes vidéos ou mélange de vues du même rapport."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from relire import assembler, decoder, exiger


def lire(lecteur, photos):
    # L'échec d'une photo arrête le traitement avant toute création de fichier.
    def lignes():
        for photo in photos:
            with subprocess.Popen([lecteur,photo.resolve(strict=True)],stdout=subprocess.PIPE) as p:
                try:
                    while ligne:=p.stdout.readline(4621):
                        yield ligne.decode("ascii")
                    exiger(p.wait()==0,"Lecture impossible")
                finally:
                    if p.poll() is None:
                        p.terminate()
    flux=lignes()
    try:
        return assembler(flux)
    finally:
        flux.close()


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lecteur",type=Path,required=True,help="Exécutable macOS lire-qr")
    cli.add_argument("--sortie",type=Path,required=True,help="Nouveau fichier JSON privé")
    cli.add_argument("photos",type=Path,nargs="+")
    a=cli.parse_args()
    brut=lire(a.lecteur.resolve(strict=True),a.photos)
    doc=decoder(brut)
    exiger(not doc["budget_epuise"],"Collecte tronquée à la source")
    data=(json.dumps(doc,ensure_ascii=False,indent=2)+"\n").encode()
    with os.fdopen(os.open(a.sortie,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:
        f.write(data)
    print(len(brut),"octets | SHA-256",doc["sha256"])


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError) as e:
        sys.exit(str(e))
