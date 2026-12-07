"""Contrôle du résultat NBD avec un deuxième lecteur FAT32 en lecture seule."""
import argparse
import hashlib
import json
import mmap
import os
from pathlib import Path
import stat

from implantation import geometry
from lecture import CAPACITES, moderne, exiger


def verifier(image, preuve):
    from pyfatfs.PyFatFS import PyFatFS
    exiger(image == image.resolve(strict=True) and stat.S_ISREG(image.stat().st_mode),
           "Un fichier image ordinaire est requis")
    fd = os.open(image, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f, mmap.mmap(fd, 0, access=mmap.ACCESS_READ) as data:
        exiger(hashlib.sha256(data).hexdigest() == preuve["apres"], "Image différente de la preuve")
        debut, _ = geometry(data)["NOVALOGS"]
        noms = {f"BOOT{v['boot']:04d}": v for v in preuve["demarrages_simules"]}
        with PyFatFS(str(image), offset=debut, read_only=True) as fat:
            exiger(set(fat.listdir("/")) == noms.keys(), "Inventaire des rapports")
            for boot, attendu in noms.items():
                exiger(set(fat.listdir(boot)) == CAPACITES.keys(), "Inventaire des fichiers")
                blocs = {n: fat.readbytes(boot + "/" + n) for n in CAPACITES}
                exiger(all(len(blocs[n]) == t for n,t in CAPACITES.items()), "Taille FAT")
                _, fichiers = moderne(boot, blocs)
                exiger(hashlib.sha256(fichiers["COLLECTE.BIN"]).hexdigest() == attendu["collecte_sha256"],
                       "Collecte FAT divergente")
        exiger(hashlib.sha256(data).hexdigest() == preuve["apres"], "Image modifiée par la lecture")
    return len(noms)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("image", type=Path)
    cli.add_argument("mesures", type=Path)
    args = cli.parse_args()
    print(verifier(args.image.resolve(strict=True), json.loads(args.mesures.read_text())), "rapports FAT32 vérifiés")
