"""Conservation minimale des écritures synthétiques et vérification hors VM."""
import argparse
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import stat
import zipfile

from implantation import verifier
from lecture import CAPACITES, exiger, moderne, sha


def image_ordinaire(path, prive=False):
    mode = mmap.ACCESS_COPY if prive else mmap.ACCESS_READ
    exiger(path == path.resolve(strict=True) and stat.S_ISREG(path.lstat().st_mode),
           "Le contrôle exige un fichier ordinaire")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        return mmap.mmap(f.fileno(), 0, access=mode)


def tranches(d, zones):
    vu = set()
    for preuve in d["demarrages_simules"]:
        slot = preuve["boot"]
        exiger(type(slot) is int and slot not in vu and 1 <= slot <= len(zones), "Numéro de rapport")
        vu.add(slot)
        for i, (lba, blocs) in enumerate(preuve["secteurs"]):
            exiger(type(lba) is int and type(blocs) is int and 1 <= blocs <= 4, "Limites de la trace")
            p, n = lba*512, blocs*512
            exiger(any(debut <= p and p+n <= debut+t for debut,t in zones[slot-1]), "Dépôt hors BOOT")
            yield f"BOOT{slot:04d}/{i:04d}.bin", p, n
    exiger(len(vu) == len(zones), "Campagne de saturation incomplète")


def constituer(final, fichier, mesures):
    d = json.loads(mesures.read_bytes())
    with image_ordinaire(final) as data:
        exiger(sha(data) == d["apres"], "Image finale inattendue")
        zones = verifier(data)
        with zipfile.ZipFile(fichier, "x", compression=zipfile.ZIP_DEFLATED) as z:
            for nom,p,n in tranches(d, zones):
                z.writestr(zipfile.ZipInfo(nom, (2000,1,1,0,0,0)), data[p:p+n],
                           compress_type=zipfile.ZIP_DEFLATED)


def rejouer(initial, fichier, mesures):
    d = json.loads(mesures.read_bytes())
    with image_ordinaire(initial, prive=True) as data, zipfile.ZipFile(fichier) as z:
        exiger(sha(data) == d["avant"] and len(data) == d["support"], "Image initiale inattendue")
        zones = verifier(data)
        inclus = list(tranches(d, zones))
        exiger(z.namelist() == [nom for nom,_,_ in inclus], "Inventaire des tranches")
        curseur = 0
        hors = sha256()
        for nom,p,n in sorted(inclus, key=lambda a: a[1]):
            e = z.getinfo(nom)
            exiger(curseur <= p and e.file_size == n, "Chevauchement ou taille du dépôt")
            hors.update(memoryview(data)[curseur:p])
            data[p:p+n] = z.read(e)
            curseur = p+n
        hors.update(memoryview(data)[curseur:])
        exiger(hors.hexdigest() == d["hors_ecritures"] and sha(data) == d["apres"]
               and verifier(data) == zones, "Comparaison intégrale divergente")
        for slot, plages in enumerate(zones, 1):
            b = {nom:data[p:p+n] for nom,(p,n) in zip(CAPACITES,plages)}
            moderne(f"BOOT{slot:04d}", b)
    print(len(inclus), "dépôts rapprochés avec les deux empreintes du support")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["archiver", "rejouer"])
    cli.add_argument("image", type=Path)
    cli.add_argument("archive", type=Path)
    cli.add_argument("mesures", type=Path)
    a = cli.parse_args()
    (constituer if a.action == "archiver" else rejouer)(a.image.resolve(strict=True), a.archive, a.mesures)
