"""Contrôle du fichier de variables privé avant et après chaque démarrage OVMF."""
from contextlib import contextmanager
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import struct
from virt.firmware.varstore.edk2 import Edk2VarStore

NOVA = Path(__file__).resolve().parents[2]
ARCHIVE = NOVA / "docs/validation/diagnostic-uefi-5o/magasin-ovmf-test.fd.gz"
ARCHIVE_SHA = "0489d119f99ab2929228d82fdebccfe56e26b3ed700bf07b9bf65f479e6436b9"
DB_ADMISE = "28589a041ea993f9c036a1476722251fee9b874d48c301464bd2812d6deb1cad"
BASES = ("PK", "KEK", "db", "dbx")


class Memoire(Edk2VarStore):
    def readfile(self):
        self.filedata = self.filename


def records(raw, historique=None):
    store = Memoire(raw)
    pos = store.start
    vus = {}
    while pos < store.end:
        if raw[pos:pos+2] == b"\xff\xff":
            break
        if pos+60 > store.end or raw[pos:pos+2] != b"\xaa\x55":
            raise ValueError("En-tête de variable EDK II")
        etat = raw[pos+2]
        n, taille = struct.unpack_from("<II", raw, pos+36)
        fin = pos+60+n+taille
        if n < 2 or n % 2 or fin > store.end or raw[pos+58+n:pos+60+n] != bytes(2):
            raise ValueError("Limites de la variable EDK II")
        nom = raw[pos+60:pos+58+n].decode("utf-16le")
        if historique is not None:
            historique.append((nom, raw[pos+44:pos+60], etat, raw[pos:fin]))
        if etat == 0x3f:
            cle = (nom, raw[pos+44:pos+60])
            if cle in vus:
                raise ValueError("Variable active dupliquée")
            # Tous les octets de métadonnées, sauf la longueur du contenu (db grandit).
            metadonnees = raw[pos:pos+40] + raw[pos+44:pos+60+n]
            vus[cle] = (metadonnees, raw[pos+60+n:fin])
        elif nom in BASES:
            raise ValueError("Changement d’état d’une base de confiance")
        pos = (fin+3) & ~3
    return vus


def controler(chemin):
    gz = ARCHIVE.read_bytes()
    if sha256(gz).hexdigest() != ARCHIVE_SHA:
        raise ValueError("Archive 5O différente")
    initial = records(gzip.decompress(gz))
    raw = chemin.read_bytes()
    actuel = records(raw)
    return dict(bases=comparer_bases(initial, actuel, DB_ADMISE),
                fichier=sha256(raw).hexdigest(), variables=len(actuel))


def comparer_bases(initial, actuel, db_attendue):
    resultat = {}
    for nom in (*BASES, "SecureBootEnable", "CustomMode"):
        origines = [k for k in initial if k[0] == nom]
        observes = [k for k in actuel if k[0] == nom]
        if len(origines) != 1 or origines != observes:
            raise ValueError("Identité UEFI différente pour " + nom)
        cle = origines[0]
        meta, donnees = actuel[cle]
        attendu = db_attendue if nom == "db" else sha256(initial[cle][1]).hexdigest()
        if meta != initial[cle][0] or sha256(donnees).hexdigest() != attendu:
            raise ValueError("Politique UEFI modifiée pour " + nom)
        resultat[nom] = dict(donnees=attendu, metadonnees=sha256(meta).hexdigest())
    return resultat



@contextmanager
def utilisation(chemin, suivi, *, attendu, inscriptible, verifier_politique=None):
    mesurer = verifier_politique or controler
    chemin = Path(chemin)
    root = (NOVA.parent.parent/"OS-build").resolve(strict=True)
    s = chemin.lstat()
    if (chemin != chemin.resolve(strict=True) or root not in chemin.parents
            or chemin.name != "admission.fd" or chemin.parent.stat().st_mode & 0o077
            or not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or s.st_uid != os.getuid()
            or s.st_mode & 0o077):
        raise PermissionError("La banque unique doit être privée sous OS-build")
    avant = mesurer(chemin)
    suivi["avant"] = avant
    if avant["fichier"] != attendu:
        raise ValueError("Banque différente de celle autorisée pour ce démarrage")
    mode = stat.S_IMODE(s.st_mode)
    try:
        if not inscriptible:
            yield None
            return
        chemin.chmod(0o600)
        fd = os.open(chemin, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "r+b", buffering=0) as f, chemin.open("rb", buffering=0) as lecture:
            if not all(os.path.samestat(s, os.fstat(d.fileno())) for d in (lecture, f)):
                raise ValueError("Identité du descripteur flash")
            yield (lecture, f)
    finally:
        if inscriptible:
            chemin.chmod(mode)
        try:
            apres = mesurer(chemin)
        except (OSError, ValueError) as erreur:
            suivi["refus_apres"] = str(erreur)
            raise
        suivi["apres"] = apres
        if (not os.path.samestat(s, chemin.stat()) or avant["bases"] != apres["bases"]
                or (not inscriptible and avant != apres)):
            raise ValueError("Substitution ou modification de confiance pendant le démarrage")
