"""Contrôle hors ligne d'une copie du magasin 5O, exclusivement pour OVMF."""

import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path
import sys
import uuid
import pefile
from virt.peutils.pesign import pe_authenticode_hash

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "boot/diagnostic-5m"))
from supports import Edk2VarStore, OWNER, comparer_magasin

ARCHIVE = NOVA / "docs/validation/diagnostic-uefi-5o/magasin-ovmf-test.fd.gz"
ARCHIVE_SHA = "0489d119f99ab2929228d82fdebccfe56e26b3ed700bf07b9bf65f479e6436b9"
PE_SHA = "61856c13511ddbe3e2d687274714daa44ccaa887436f962cc3855da0ed560f90"


def creer(stage, temp):
    temp = temp.resolve(strict=True)
    if (NOVA.parent.parent / "OS-build").resolve() not in temp.parents:
        raise ValueError("Magasin jetable sous OS-build requis")
    archive = ARCHIVE.read_bytes()
    pe = (stage / "BOOTX64.EFI").read_bytes()
    if sha256(archive).hexdigest() != ARCHIVE_SHA or sha256(pe).hexdigest() != PE_SHA:
        raise ValueError("Magasin original ou PE hors mandat")
    original, copie = temp / "original.fd", temp / "admission.fd"
    with original.open("xb") as f:
        f.write(gzip.decompress(archive))
    # Réserver une destination neuve avant la sérialisation des variables UEFI.
    with copie.open("xb"):
        pass
    with pefile.PE(data=pe) as exe:
        digest = pe_authenticode_hash(exe)
    s = Edk2VarStore(str(original))
    vs = s.get_varlist()
    if not vs["db"].sigdb.add_hash(uuid.UUID(OWNER), digest):
        raise ValueError("Empreinte déjà présente")
    vs["db"].data = bytes(vs["db"].sigdb)
    s.write_varstore(str(copie), vs)
    diff = comparer_magasin(original, copie, [digest.hex()])
    if ARCHIVE.read_bytes() != archive or original.read_bytes() != gzip.decompress(
        archive
    ):
        raise ValueError("Original modifié")
    return dict(
        archive_sha256=ARCHIVE_SHA,
        pe_sha256=PE_SHA,
        authenticode=digest.hex(),
        comparaison=diff,
    )


def politique(initial, final):
    a = Edk2VarStore(str(initial)).get_varlist()
    b = Edk2VarStore(str(final)).get_varlist()
    return {
        n: all(
            getattr(a[n], c) == getattr(b[n], c)
            for c in ("guid", "attr", "count", "pkidx", "time", "data")
        )
        for n in ("PK", "KEK", "dbx", "db")
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("preparer", "comparer", "empreinte"))
    p.add_argument("chemins", type=Path, nargs="+")
    a = p.parse_args()
    if a.action == "preparer":
        resultat = creer(*a.chemins)
    elif a.action == "comparer":
        resultat = politique(*a.chemins)
    else:
        with pefile.PE(str(a.chemins[0])) as pe:
            resultat = pe_authenticode_hash(pe).hex()
    print(json.dumps(resultat))
