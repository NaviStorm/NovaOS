# SPDX-License-Identifier: MIT
"""Relire les images archivées et leurs ELF reconstruits, sans monter de volume."""
import hashlib
import json
import mmap
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

NOVA = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(NOVA / "boot/novalogs"))
from q35 import fat_files, geometry

HISTORIQUE = (
    ("v025-confinement", "99d5bb00ac1f64477361832bb35184ab43d71b2a44c2608300f2918a3f339549"),
    ("v025-lecture-isolee", "668323329c3b28e3a227fbe0ffd3bd964879ffcc1df4cbb04507f69f785f9135"),
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verifier(ok, motif):
    if not ok:
        raise ValueError(motif)


def texte(elf):
    with tempfile.TemporaryDirectory(dir=NOVA.parent.parent / "OS-build") as tmp:
        p = Path(tmp) / "noyau"
        p.write_bytes(elf)
        subprocess.run(["llvm-objcopy", "--dump-section", ".text=code", "noyau", "copie"],
                       cwd=tmp, check=True)
        return sha((p.parent / "code").read_bytes())


def comparer(archives, reconstructions):
    resultats = []
    noyaux = []
    for (nom, attendu), fichier in zip(HISTORIQUE, reconstructions, strict=True):
        with (archives / nom / "novaos-passif.img").open("rb") as f, mmap.mmap(
            f.fileno(), 0, access=mmap.ACCESS_READ
        ) as image:
            verifier(len(image) == 4_005_560_320 and sha(image) == attendu, nom)
            fat = fat_files(image, geometry(image)["NOVAOS"], "NOVAOS")
            elf = fat["NOVAOS.ELF"]
            reconstruit = fichier.read_bytes()
            code = texte(elf)
            verifier(texte(reconstruit) == code, "Code noyau divergent")
            noyaux.append((elf, reconstruit))
            resultats.append(dict(image=attendu, noyau=sha(elf), texte=code,
                                  reconstruction=sha(reconstruit), efi=sha(fat["EFI/BOOT/BOOTX64.EFI"])))
    (ancien, reconstruction), (recent, copie) = noyaux
    verifier(recent == copie, "Reconstruction du noyau en régression")
    # Vérifier la totalité des écarts de reconstruction de l'ancien ELF. Les
    # exécutables imbriqués sont bornés par leur propre table de sections.
    controle = bytearray(reconstruction)
    communs = 0
    differents = 0
    for m in re.finditer(b"\x7fELF\x02\x01\x01", ancien):
        i = m.start()
        if not i:
            continue
        table = struct.unpack_from("<Q", ancien, i + 40)[0]
        taille, nombre = struct.unpack_from("<HH", ancien, i + 58)
        fin = i + table + taille * nombre
        if taille != 64 or not nombre or fin > len(ancien):
            continue
        bloc = ancien[i:fin]
        verifier(bloc in recent, "ELF embarqué divergent")
        communs += 1
        differents += bloc != controle[i:fin]
        controle[i:fin] = bloc
    verifier(communs > 0 and controle == ancien, "Écart hors ELF embarqués")
    return dict(images=resultats, occurrences_elf_communes=communs,
                occurrences_differentes_dans_reconstruction=differents)


if __name__ == "__main__":
    print(json.dumps(comparer(Path(sys.argv[1]), list(map(Path, sys.argv[2:]))), indent=2))
