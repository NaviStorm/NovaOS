"""Deux profils OVMF, un seul candidat passif et une banque privée par profil."""
import argparse
from contextlib import contextmanager
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
from uuid import UUID

from preuves import pixels
from banque import ARCHIVE, ARCHIVE_SHA, comparer_bases, records, utilisation
from banc_a8 import NOVA, live, observer
from politique_ovmf import verifier_accord
from support_a8 import require, verifier

IMAGE = "fc1bbe42a3b14d71c9a4c66056065a439d72555a76f1efe072ebc1ea5b81da58"
ARCHIVE_OFF = NOVA / "docs/validation/diagnostic-uefi-5m/supports.tar.gz"
ARCHIVE_OFF_SHA = "89a08e1980ebd69c2e55f8cc7aa6d6e123b1a8ce927f7dc6fbfc37f44daf3a8c"
OFF = "8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0"
DB_DEV = "ad8e8017746acfde4a142e295e19bb364a7a49bc6774f481736e9bca3e866522"
COPIE_DEV = "9a8426a946c77b592118f7aaa7e25fa06c4441d51f5f302a48020fdd00f049ac"
FW = Path("/opt/homebrew/share/qemu/edk2-x86_64-secure-code.fd")
FW_SHA = "32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a"


def h(data):
    return sha256(data).hexdigest()


EXCEPTIONS = {"certdb": "04000000", "VendorKeysNv": "01"}
VARIABLES = {
    ("8be4df61-93ca-11d2-aa0d-00e098032b8c", 7): {
        "Boot0000", "Boot0001", "Boot0002", "Boot0003", "Boot0004", "BootOrder", "Key0000", "Key0001",
        "ConIn", "ConOut", "ErrOut", "Lang", "PlatformLang", "Timeout"},
    ("59324945-ec44-4c0d-b1cd-9db139df070c", 3): {f"Attempt {i}" for i in range(1, 9)},
    ("4b47d616-a8d6-4552-9d44-ccad2e0f4cf9", 3): {"InitialAttemptOrder"},
    ("eb704011-1402-11d3-8e77-00a0c969723b", 7): {"MTC"},
    ("4c19049f-4137-4dd3-9c10-8b97a83ffdfa", 3): {"MemoryTypeInformation"},
    ("04b37fe8-f6ae-480b-bdd5-37d98c5e89aa", 7): {"VarErrorFlag"},
    ("d9bee56e-75dc-49d9-b4d7-b534210f637a", 39): {"certdb"},
    ("9073e4e0-60ec-4b6e-9903-4c223c260f3c", 35): {"VendorKeysNv"},
}


def verifier_variables(etat, bases, cle_limine):
    speciales = {}
    for (nom, guid), (meta, data) in etat.items():
        if nom in bases or (nom, guid) == cle_limine:
            continue
        attr = struct.unpack_from("<I", meta, 4)[0]
        require(nom in VARIABLES.get((str(UUID(bytes_le=guid)), attr), ()),
                "Variable ou attribut hors accord : " + nom)
        if nom in EXCEPTIONS:
            require(data.hex() == EXCEPTIONS[nom], "Valeur hors accord : " + nom)
            speciales[nom] = data.hex()
    return speciales


def verifier_journal(brut, bases, limine):
    """Contrôler aussi les anciennes entrées encore visibles dans la flash EDK II."""
    historique = []
    etat = records(brut, historique)
    speciales = verifier_variables(etat, bases, limine)
    comptes = {}
    for nom, guid, statut, record in historique:
        if nom in bases or nom in EXCEPTIONS or (nom, guid) == limine:
            require(statut == 0x3f and (nom, guid) in etat, "Réécriture de " + nom)
            comptes[nom] = comptes.get(nom, 0) + 1
            require(comptes[nom] == 1, "Historique contradictoire : " + nom)
        else:
            attr = struct.unpack_from("<I", record, 4)[0]
            require(nom in VARIABLES.get((str(UUID(bytes_le=guid)), attr), ()),
                    "Historique firmware hors accord : " + nom)
    return speciales


def originaux():
    actif, inactif = ARCHIVE.read_bytes(), ARCHIVE_OFF.read_bytes()
    require((h(actif), h(inactif)) == (ARCHIVE_SHA, ARCHIVE_OFF_SHA), "Archives originales")
    with tarfile.open(fileobj=io.BytesIO(inactif), mode="r:gz") as t:
        ref = t.extractfile("inactif.fd").read()
    require(h(ref) == OFF, "Original 5M inactif")
    return {"actif": gzip.decompress(actif), "inactif": ref}


def verifier_chemins(r, mode):
    base = (NOVA.parent.parent / "OS-build").resolve(strict=True)
    require(base in r.parents and r == r.resolve(strict=True) and r.stat().st_mode & 0o077 == 0,
            "Répertoire OS-build privé")
    require(mode in ("actif", "inactif"), "Profil OVMF")
    return r / mode / "admission.fd"


def preparer(r, mode):
    banque = verifier_chemins(r, mode)
    ref = originaux()
    require(live.digest(FW) == FW_SHA, "Firmware OVMF différent")
    image = r / "final1.img"
    require(image.is_file() and not image.is_symlink() and image.stat().st_size == 4005560320
            and verifier(image, r / "final-live1/stage") == IMAGE, "Support exact")
    banque.parent.mkdir(mode=0o700, exist_ok=False)
    if mode == "actif":
        return json.loads(subprocess.check_output([sys.executable, "-B", Path(__file__).with_name("magasin.py"),
                                                  "developpement", r / "final-live1/stage", banque.parent]))
    verifier_accord("copie-execution-a8", banque, magasin=OFF, firmware=FW_SHA, image=IMAGE)
    with banque.open("xb") as f:
        f.write(ref[mode])
    banque.chmod(0o400)
    require(live.digest(banque) == OFF, "Copie inactive")
    return {"copie": OFF, "ajouts": []}


def mesurer(r, mode, police):
    banque = verifier_chemins(r, mode)
    attendu = live.digest(banque)
    precedent = "aebf34813b7a03a3a9f40c862a58db49e97873c9d229a70d981ba40364156648"
    calibre = "7f51acacc2314a79447c7499fc447452408f6a422a503002f41bf3b5e31e1070"
    require(attendu in ((COPIE_DEV,) if mode == "actif" else (OFF, precedent, calibre)), "Banque de départ")
    img = r / "final1.img"
    run = banque.parent / ("q35-reprise" if attendu == calibre else "q35-final")
    require(live.digest(FW) == FW_SHA and verifier(img, r / "final-live1/stage") == IMAGE, "Entrées du banc")
    refs = originaux()
    initial = records(refs[mode])
    db, = (v[1] for k, v in initial.items() if k[0] == "db")
    db_attendue = DB_DEV if mode == "actif" else h(db)
    verrou, suivi = {}, {}

    temoin = records(banque.read_bytes())
    cle_limine = ("LimineLastBootedEntry", UUID("513ee0d0-6e43-cb05-b272-f146a2fcb88a").bytes_le)

    def controler(path):
        brut = path.read_bytes()
        etat = records(brut)
        bases = comparer_bases(initial, etat, db_attendue)
        require(etat.get(cle_limine) == temoin.get(cle_limine), "Écriture du chargeur")
        speciales = verifier_journal(brut, bases, cle_limine)
        # Relever les noms, sans exporter le contenu des variables ordinaires.
        autres = sorted(n for (n, _guid) in etat if n not in bases)
        return dict(bases=bases, fichier=h(brut), metadonnees_firmware=speciales, autres_variables=autres)

    def controle_entree():
        mesure = controler(banque)
        require(mesure["metadonnees_firmware"] == EXCEPTIONS,
                "Initialisation OVMF manquante à la première instruction")
        suivi["entree_efi"] = mesure

    @contextmanager
    def ouvrir(out, support, nv):
        require((out, support, nv) == (run, img, banque), "Destination de démarrage")
        verifier_accord("initialisation-ovmf-a8", banque, fichier=attendu,
                        firmware=FW_SHA, image=IMAGE, essai=str(out))
        with utilisation(banque, suivi, attendu=attendu, inscriptible=True, verifier_politique=controler) as fd:
            with live.machine(out, support, FW, nv, 384, 1, iommu=True, profil_a8=True,
                              tcg_threads="single", banque_a8=fd) as q:
                yield q

    try:
        # Même OVMF et géométrie. Le point d'arrêt candidat est vérifié sur les octets du premier EFI.
        historique = NOVA / "docs/validation/preparation-a8" / ("admis.json" if mode == "actif" else "inactif.json")
        # Le placement mémoire diffère entre une banque neuve et une banque initialisée.
        pc = tuple(dict.fromkeys((json.loads(historique.read_bytes())["entree"], 0x11a3c000)))
        with live.qualification(NOVA.parent.parent / "OS-worktrees", verrou, action="Diagnostic développement " + mode):
            row = observer(run, r / "final-live1", img, banque, pc, b"A8 VERDICT PASSIF OK", ouvrir=ouvrir,
                           verifier_efi=controle_entree)
        require(suivi["entree_efi"]["metadonnees_firmware"] == EXCEPTIONS
                and suivi["apres"]["metadonnees_firmware"] == EXCEPTIONS,
                "Initialisation hors du firmware")
        require(suivi["entree_efi"]["fichier"] == suivi["apres"]["fichier"],
                "Flash modifiée entre entrée EFI et arrêt")
        lignes = row["journal"]
        require(any(l.startswith("A8 Secure Boot " + mode + " |") for l in lignes)
                and any("Activation refusee" in l for l in lignes)
                and lignes[-1] == "A8 VERDICT PASSIF OK | arret local | A8 ferme", "Verdict")
        reduite = "A8 Developpement | confiance reduite | composants verifies"
        require((reduite in lignes) == (mode == "inactif"), "Niveau de confiance")
        ecran = (run / "ecran.ppm").read_bytes()
        row.update(image=IMAGE, firmware=FW_SHA, profil=mode, support_octets=img.stat().st_size,
                   pixels=pixels(ecran, lignes, police), sha256_ppm=h(ecran), banque=suivi,
                   verrou_libere="liberation" in verrou)
        require(live.digest(img) == IMAGE, "Support externe modifié")
        return row
    finally:
        require(originaux() == refs, "Magasin original différent après essai")
        with (banque.parent / (run.name + "-controle.json")).open("x") as f:
            json.dump(dict(originaux={"actif": ARCHIVE_SHA, "inactif": ARCHIVE_OFF_SHA},
                           banque=suivi, verrou=verrou), f, indent=2)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("preparer", "mesurer"))
    p.add_argument("mode", choices=("actif", "inactif"))
    p.add_argument("dossier", type=Path)
    p.add_argument("--police", type=Path)
    a = p.parse_args()
    root = a.dossier.resolve(strict=True)
    if a.action == "mesurer" and not a.police:
        p.error("--police requis pour vérifier les pixels")
    val = preparer(root, a.mode) if a.action == "preparer" else mesurer(root, a.mode, a.police.resolve(strict=True))
    print(json.dumps(val, indent=2, sort_keys=True))
