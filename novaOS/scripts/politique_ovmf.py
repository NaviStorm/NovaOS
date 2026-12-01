"""Accords locaux à usage unique pour les constructeurs de magasins OVMF."""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import time

PROFILS = {
    "variables-ordinaires-a8": (),
    "initialisation-ovmf-a8": ("certdb=04000000", "VendorKeysNv=01"),
    "copie-execution-a8": (),
    "5E": ("PK", "KEK", "db", "dbx", "SecureBootEnable"),
    "5H": ("PK", "KEK", "db", "dbx", "SecureBootEnable"),
    "5F-db-tierce": ("db",),
    "5M": ("db",), "5O": ("db",), "5R": ("db",),
    "5W": ("PK", "KEK", "db", "dbx", "SecureBootEnable"),
    "ethernet-pci": ("db",), "diagnostic-a8": ("db",), "diagnostic-a8-historique": ("db",),
    "ethernet-q35": ("PK", "KEK", "db", "dbx", "SecureBootEnable"),
    "stockage-q35": ("PK", "KEK", "db", "dbx", "SecureBootEnable"),
}


def verifier_accord(profil, sortie, **entrees):
    """Le fichier privé est fourni après décision MOE. Aucun lanceur ne le crée."""
    nom = os.environ.get("NOVAOS_ACCORD_OVMF")
    if not nom:
        raise PermissionError("Accord OVMF ponctuel absent pour " + profil)
    accord = Path(nom)
    demande = dict(version=1, profil=profil, destination=str(Path(sortie).resolve()),
                   variables=list(PROFILS[profil]), entrees=entrees)
    if accord.is_dir():
        ident = sha256(json.dumps(demande, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        accord = accord / (ident + ".json")
    dossier = accord.parent
    if not accord.is_absolute() or accord != accord.resolve(strict=True):
        raise PermissionError("Chemin de l’accord OVMF")
    parent = dossier.stat()
    if parent.st_uid != os.getuid() or parent.st_mode & 0o077:
        raise PermissionError("Répertoire privé de l’accord requis")
    fd = os.open(accord, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        if (not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid()
                or meta.st_mode & 0o077 or meta.st_nlink != 1 or meta.st_size > 8192):
            raise PermissionError("Fichier privé d’accord invalide")
        raw = f.read(8193)
    if len(raw) > 8192:
        raise PermissionError("Accord OVMF trop long")
    donnees = json.loads(raw)
    if not isinstance(donnees, dict) or type(donnees.get("version")) is not int:
        raise PermissionError("Format de l’accord OVMF")
    expire = donnees.get("expire_unix")
    if type(expire) is not int or time.time() >= expire:
        raise PermissionError("Accord OVMF expiré ou sans échéance")
    attendu = dict(demande, expire_unix=expire)
    if donnees != attendu:
        raise PermissionError("Profil, destination, entrées ou variables hors accord OVMF")
    with accord.with_name(accord.name + ".consomme").open("xb") as f:
        f.write(sha256(raw).hexdigest().encode("ascii"))


def verifier_flash_reseau(args, arch):
    """Profil des deux banques des bancs Ethernet Q35 et ArmVirt archivés."""
    banques = {}
    for i, opt in enumerate(args):
        if opt in {"-pflash", "-bios", "-readconfig", "-blockdev"} or "uefi-vars" in opt:
            raise PermissionError("Autre fournisseur de variables UEFI")
        if "pflash" not in opt or (i and args[i-1] == "-global" and
                                  opt == "driver=cfi.pflash01,property=secure,value=on"):
            continue
        if not i or args[i-1] != "-drive":
            raise PermissionError("Option pflash non admise")
        paires = [champ.partition("=") for champ in opt.split(",")]
        champs = {k:v for k, sep, v in paires if sep}
        if len(champs) != len(paires) or "file" not in champs or "unit" not in champs:
            raise PermissionError("Arguments pflash ambigus")
        unit = champs.pop("unit")
        fichier = Path(champs.pop("file")).name
        noms = ("code.fd", "vars.fd") if arch == "arm" else ("OVMF_CODE.fd", "variables.fd")
        if unit not in {"0","1"} or unit in banques or fichier != noms[int(unit)]:
            raise PermissionError("Banque de firmware inattendue")
        attendu = {"if":"pflash", "format":"raw", ("readonly" if unit=="0" else "snapshot"):"on"}
        if champs != attendu:
            raise PermissionError("Écriture persistante ou option pflash non admise")
        banques[unit] = fichier
    if len(banques) != 2:
        raise PermissionError("Les deux banques UEFI sont requises")
