"""Reconstitue la même ESP à la capacité exacte, exclusivement en fichier ordinaire neuf."""

import argparse
import gzip
from hashlib import sha256
from pathlib import Path
import tempfile
from support_a8 import NOVA, ROLES, construire, fat_files, geometry, require

REFERENCE = "e42c560e8a8ed844f6b1d842a8e485ff8687f79d5ee48cc68cccfc77f41c146e"
LIVRAISON = NOVA / "docs/validation/preparation-a8/novaos-a8-labo-68mio.img.gz"


def adapter(archive, dest, taille):
    with gzip.open(archive, "rb") as f:
        raw = f.read((68 << 20) + 1)
    require(
        len(raw) == 68 << 20 and sha256(raw).hexdigest() == REFERENCE,
        "Image de référence inconnue",
    )
    parts = geometry(raw)
    esp = fat_files(raw, parts["NOVAOS"], "NOVAOS")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)
        for nom, _, _ in ROLES:
            (stage / nom).write_bytes(esp[nom])
        (stage / "BOOTX64.EFI").write_bytes(esp["EFI/BOOT/BOOTX64.EFI"])
        return construire(dest, stage, taille)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    p.add_argument("--octets", type=int, required=True)
    p.add_argument("--archive", type=Path, default=LIVRAISON)
    a = p.parse_args()
    print(adapter(a.archive, a.sortie, a.octets))
