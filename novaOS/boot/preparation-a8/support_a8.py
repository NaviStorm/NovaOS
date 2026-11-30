"""GPT à la capacité exacte, deux FAT32 et admission du contenu de l'ESP."""

import argparse
from hashlib import blake2b, sha256
import mmap
import os
from pathlib import Path
import stat
import sys

NOVA = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NOVA / "boot/diagnostic-5n"), str(NOVA / "boot/diagnostic-5o")]
from support import ESP, LOG, S, gpt, notices, require, volume
from verifier5n import geometry, fat_files
from image5o import secteurs

ROLES = (
    ("NOVAOS.ELF", b"NOVAOS  ELF", None),
    ("limine.conf", b"LIMINE~1CON", "limine.conf"),
    ("TIERS.TXT", b"TIERS   TXT", None),
)


def verifier(path, stage):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), "rb") as f:
        require(stat.S_ISREG(os.fstat(f.fileno()).st_mode), "Fichier ordinaire requis")
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            parts = geometry(data)
            esp = fat_files(data, parts["NOVAOS"], "NOVAOS")
            logs = fat_files(data, parts["NOVALOGS"], "NOVALOGS")
            attendu = {n: (stage / n).read_bytes() for n, _, _ in ROLES}
            attendu.update(
                {
                    "EFI/BOOT/BOOTX64.EFI": (stage / "BOOTX64.EFI").read_bytes(),
                    "LICENCES.TXT": notices(),
                }
            )
            require(
                esp == attendu
                and len(logs) == 24
                and all(not any(x) for x in logs.values()),
                "Contenu FAT32",
            )
            digest_kernel = blake2b(esp["NOVAOS.ELF"]).hexdigest().encode()
            require(
                b"boot():/NOVAOS.ELF#" + digest_kernel + b"\n" in esp["limine.conf"],
                "Noyau hors configuration",
            )
            return sha256(data).hexdigest()


def construire(path, stage, octets):
    layout = gpt(secteurs(octets))
    entries = [
        (short, long, (stage / name).read_bytes()) for name, short, long in ROLES
    ]
    layout.update(
        volume(
            ESP, "NOVAOS", (stage / "BOOTX64.EFI").read_bytes(), fichiers_racine=entries
        )[0]
    )
    layout.update(volume(LOG, "NOVALOGS")[0])
    with path.open("xb") as f:
        f.truncate(octets)
        for lba, data in sorted(layout.items()):
            f.seek(lba * S)
            f.write(data)
    return verifier(path, stage)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", type=Path)
    p.add_argument("image", type=Path)
    p.add_argument("--octets", type=int, default=68 << 20)
    p.add_argument("--verifier", action="store_true")
    a = p.parse_args()
    print(
        verifier(a.image, a.stage)
        if a.verifier
        else construire(a.image, a.stage, a.octets)
    )
