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
from supports import Edk2VarStore, OWNER, comparer_variables
sys.path.insert(0, str(NOVA / "scripts"))
from politique_ovmf import verifier_accord
from banque import Memoire

ARCHIVE = NOVA / "docs/validation/diagnostic-uefi-5o/magasin-ovmf-test.fd.gz"
ARCHIVE_SHA = "0489d119f99ab2929228d82fdebccfe56e26b3ed700bf07b9bf65f479e6436b9"
PE_SHA = "61856c13511ddbe3e2d687274714daa44ccaa887436f962cc3855da0ed560f90"


AUTH = "5205b7ad84ca2abee2ffe007fc68c80e8fc95fa588530a3b03ba2069e1d2380c"
COPIE = "ecb887da56099205b7b8d3a253f43cd7f605b25517976c378f31a608dc53cb72"


def creer(stage, temp, *, original_sur_disque=False):
    temp = temp.resolve(strict=True)
    if (NOVA.parent.parent / "OS-build").resolve() not in temp.parents:
        raise ValueError("Magasin jetable sous OS-build requis")
    if temp.stat().st_mode & 0o077:
        raise ValueError("Répertoire privé requis")
    archive = ARCHIVE.read_bytes()
    pe = (stage / "BOOTX64.EFI").read_bytes()
    if sha256(archive).hexdigest() != ARCHIVE_SHA or sha256(pe).hexdigest() != PE_SHA:
        raise ValueError("Magasin original ou PE hors mandat")
    with pefile.PE(data=pe) as exe:
        digest = pe_authenticode_hash(exe)
    if digest.hex() != AUTH:
        raise ValueError("Empreinte Authenticode différente")
    copie = temp / "admission.fd"
    profil = "diagnostic-a8-historique" if original_sur_disque else "diagnostic-a8"
    verifier_accord(profil, copie, archive=ARCHIVE_SHA, pe=PE_SHA, authenticode=AUTH)
    initial = gzip.decompress(archive)
    store = Memoire(initial)
    vs = store.get_varlist()
    if not vs["db"].sigdb.add_hash(uuid.UUID(OWNER), digest):
        raise ValueError("Empreinte déjà présente")
    vs["db"].data = bytes(vs["db"].sigdb)
    final = store.bytes_varstore(vs)
    diff = comparer_variables(Memoire(initial).get_varlist(),
                              Memoire(final).get_varlist(), initial, final, [AUTH])
    if diff["copie"] != COPIE or ARCHIVE.read_bytes() != archive:
        raise ValueError("Magasin hors qualification")
    if original_sur_disque:
        with (temp / "original.fd").open("xb") as f:
            f.write(initial)
    f = copie.open("xb")
    try:
        with f:
            f.write(final)
        copie.chmod(0o400)
        if sha256(copie.read_bytes()).hexdigest() != COPIE:
            raise ValueError("Relecture du magasin")
    except BaseException:
        copie.unlink()
        raise
    return dict(archive_sha256=ARCHIVE_SHA, pe_sha256=PE_SHA,
                authenticode=AUTH, comparaison=diff)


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
    p.add_argument("action", choices=("preparer", "copie-unique", "comparer", "empreinte"))
    p.add_argument("chemins", type=Path, nargs="+")
    a = p.parse_args()
    if a.action in {"copie-unique", "preparer"}:
        resultat = creer(*a.chemins, original_sur_disque=a.action == "preparer")
    elif a.action == "comparer":
        resultat = politique(*a.chemins)
    else:
        with pefile.PE(str(a.chemins[0])) as pe:
            resultat = pe_authenticode_hash(pe).hex()
    print(json.dumps(resultat))
