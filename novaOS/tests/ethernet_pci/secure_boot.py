"""Qualifier uniquement l’empreinte du candidat Ethernet sur une copie de db OVMF 5O."""

import argparse
import gzip
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess
import sys
import uuid

from refus import MAGASIN, SOURCE, NOVA, banc, creer, repertoire

sys.path.insert(0, str(NOVA / "boot/diagnostic-5m"))
from supports import Edk2VarStore, OWNER, comparer_magasin, pe_info

PE_AUTORISE = "534af5bff075acdf191d0306d1ccb8da2503341fc04439745b1c757f47770039"


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from politique_ovmf import verifier_accord


def verifier(condition, message):
    if not condition:
        raise ValueError(message)


def politique(path):
    variables = Edk2VarStore(str(path)).get_varlist()
    return {
        nom: tuple(
            getattr(variables[nom], champ)
            for champ in ("guid", "attr", "count", "pkidx", "time", "data")
        )
        for nom in ("PK", "KEK", "dbx", "db")
    }


def qualifier(media, sortie):
    verifier_accord("ethernet-pci", sortie, pe=PE_AUTORISE, source=SOURCE)
    out = repertoire(sortie, neuf=True)
    qemu = (
        Path(subprocess.check_output(["brew", "--prefix", "qemu"], text=True).strip())
        / "share/qemu"
    )
    fw = qemu / "edk2-x86_64-secure-code.fd"
    info = json.loads((media / "image.json").read_text())
    pe = (media / "cargo/x86_64-unknown-uefi/release/standard.efi").read_bytes()
    autorise = pe_info(pe)
    verifier(autorise["sha256"] == PE_AUTORISE == info["efi"], "PE hors du mandat")
    img = media / "novaos-ethernet-x86_64.img"
    with img.open("rb") as f:
        verifier(
            file_digest(f, "sha256").hexdigest() == info["sha256"],
            "image différente du candidat",
        )
    magasin = MAGASIN.read_bytes()
    verifier(sha256(magasin).hexdigest() == SOURCE, "référence 5O inconnue")
    original = out / "original-5o.fd"
    original.write_bytes(gzip.decompress(magasin))
    copie = out / "admission.fd"
    store = Edk2VarStore(str(original))
    variables = store.get_varlist()
    verifier(
        variables["db"].sigdb.add_hash(
            uuid.UUID(OWNER), bytes.fromhex(autorise["authenticode"])
        ),
        "empreinte déjà présente",
    )
    variables["db"].data = bytes(variables["db"].sigdb)
    store.write_varstore(str(copie), variables)
    diff = comparer_magasin(original, copie, [autorise["authenticode"]])
    # Un seul octet dans une signature embarquée. La structure PE et la même
    # entrée UEFI restent intactes. Aucune empreinte de ce témoin n’est admise.
    temoin = (media / "alx.sig").read_bytes()
    verifier(pe.count(temoin) == 1, "signature témoin ambiguë")
    offset = pe.index(temoin) + len(temoin) - 1
    altere = bytearray(pe)
    altere[offset] ^= 1
    modifie = pe_info(altere)
    verifier(
        modifie["authenticode"] != autorise["authenticode"],
        "mutation hors du périmètre Authenticode",
    )
    mauvais = out / "substitution.img"
    creer(mauvais, info["octets"], altere)
    result = dict(
        efi=PE_AUTORISE,
        image=info["sha256"],
        magasin_5o_gz=SOURCE,
        qemu=subprocess.check_output(
            ["qemu-system-x86_64", "--version"], text=True
        ).splitlines()[0],
        firmware=sha256(fw.read_bytes()).hexdigest(),
        comparaison=diff,
        substitution=dict(
            offset=offset,
            sha256=modifie["sha256"],
            authenticode=modifie["authenticode"],
        ),
    )
    with banc.qualification(
        NOVA.parent.parent / "OS-worktrees",
        result,
        action="Admission Secure Boot Ethernet PCI",
    ):
        result["original"] = banc.essai(
            out / "initial", fw, original, img, True, refus_fw=True
        )
        bornes = banc.essai(out / "calibration", fw, copie, img, True)
        essai = banc.essai(
            out / "autorise", fw, copie, img, True, bornes_prevues=bornes
        )
        journal = essai["journal"]
        for attendu in (
            "Secure Boot actif",
            "e1000e 82574L ELF verifie, laboratoire",
            "activation refusee",
            "Inventaire termine",
        ):
            verifier(any(attendu in l for l in journal), "témoin absent : " + attendu)
        result["admission"] = dict(
            journal=journal,
            entree=essai["entree"]["interne"],
            fin=essai["fin"]["interne"],
            trace=essai["trace"],
            arret=essai["arret_cpu"],
            disque_intact=essai["disque_intact"],
        )
        result["refus_substitution"] = banc.essai(
            out / "modifie", fw, copie, mauvais, True, refus_fw=True
        )
        result["apres_arret"] = {}
        for nom, initial in [
            ("initial", original),
            ("calibration", copie),
            ("autorise", copie),
            ("modifie", copie),
        ]:
            before, after = politique(initial), politique(out / nom / "vars.fd")
            result["apres_arret"][nom] = {k: before[k] == after[k] for k in before}
            verifier(
                all(result["apres_arret"][nom].values()),
                "politique UEFI modifiée par " + nom,
            )
    verifier(
        MAGASIN.read_bytes() == magasin
        and original.read_bytes() == gzip.decompress(magasin),
        "original 5O modifié",
    )
    verifier(
        comparer_magasin(original, copie, [autorise["authenticode"]]) == diff,
        "copie initiale altérée",
    )
    (out / "secure-boot.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        "PE admis sur copie, refus sur original et après substitution, PK/KEK/dbx vérifiés."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("media", type=Path)
    p.add_argument("sortie", type=Path)
    a = p.parse_args()
    qualifier(a.media.resolve(strict=True), a.sortie)
