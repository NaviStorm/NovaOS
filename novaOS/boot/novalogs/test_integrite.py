"""Contrôles reproductibles du gardien de secteurs et du lecteur hors ligne."""
from contextlib import ExitStack
from pathlib import Path
from unittest import TestCase, main, mock
import json
import os
import struct
import tempfile
import time

from lecture import ANCIEN, CAPACITES, CHARGES, DIR, extraire, lire, moderne, somme
from media import Serveur
from esp_installation import nom_long


def fichiers():
    session = "12" * 16
    data = dict(zip(CHARGES, (json.dumps({"session": session}).encode(), b"journal\n",
                             b"NVPCID01" + struct.pack("<II", 16, 0))))
    meta = {"format": "NovaOS/NOVALOGS/2", "slot": "BOOT0001", "session": session,
            "octets": {k: len(v) for k, v in data.items()}}
    data["MANIFEST.JSON"] = (json.dumps(meta) + "\n").encode()
    data["SHA256SUMS"] = b"".join(somme(n, d) for n, d in data.items())
    return {n: b.ljust(CAPACITES[n], b"\0" if n in CHARGES else b" ") for n, b in data.items()}


class Lecture(TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.racine = Path(self.temp.name)
        self.slot = self.racine / "BOOT0001"
        self.slot.mkdir()
        self.fd = os.open(self.racine, DIR)
        self.addCleanup(os.close, self.fd)

    def ecrire(self, data):
        for nom, contenu in data.items():
            (self.slot / nom).write_bytes(contenu)

    def test_entree_vfat_de_treize_unites(self):
        plein = "MANIFEST.JSON"
        entree = nom_long(plein, b"MANIFE~1JSN")
        self.assertEqual(len(entree), 32)
        self.assertEqual(entree[1:11]+entree[14:26]+entree[28:32], plein.encode("utf-16-le"))
        with self.assertRaises(ValueError):
            nom_long(plein+"x", b"MANIFE~1JSN")

    def test_extraction_privee_et_non_ecrasement(self):
        self.ecrire(fichiers())
        etat, doc, resultats = lire(self.fd, self.slot.name)
        self.assertEqual(etat, "valide")
        self.assertEqual(doc["session"], "12"*16)
        sortie = self.racine / "export"
        extraire(sortie, resultats)
        self.assertEqual((sortie / "COLLECTE.BIN").stat().st_size, 16)
        self.assertFalse(any(f.stat().st_mode & 0o077 for f in sortie.iterdir()))
        with self.assertRaises(FileExistsError):
            extraire(sortie, resultats)

    def test_marqueur_absent_et_libre(self):
        self.ecrire({n: bytes(t) for n,t in CAPACITES.items()})
        self.assertEqual(lire(self.fd, self.slot.name)[0], "libre")
        self.ecrire({"JOURNAL.TXT": fichiers()["JOURNAL.TXT"]})
        self.assertEqual(lire(self.fd, self.slot.name)[0], "interrompu")

    def test_substitution_corruption_et_queue(self):
        for nom in CAPACITES:
            with self.subTest(nom=nom):
                b = fichiers()
                b[nom] = b[nom][:-1] + b"!"
                with self.assertRaises(ValueError):
                    moderne(self.slot.name, b)
        with self.assertRaises(ValueError):
            moderne("BOOT0002", fichiers())

    def test_champ_duplique_et_taille_bool(self):
        for champ in (b'"slot":"BOOT0001",', b'"octets":false,'):
            with self.subTest(champ=champ):
                b = fichiers()
                b["MANIFEST.JSON"] = b["MANIFEST.JSON"].replace(b"{", b"{"+champ, 1)
                with self.assertRaisesRegex(ValueError, "dupliqu"):
                    moderne(self.slot.name, b)

    def test_liens_et_chemin(self):
        self.ecrire(fichiers())
        nom = self.slot / "JOURNAL.TXT"
        dest = self.racine / "prive"
        nom.rename(dest)
        nom.symlink_to(dest)
        with self.assertRaises((ValueError, OSError)):
            lire(self.fd, self.slot.name)
        with self.assertRaises(ValueError):
            lire(self.fd, "../BOOT0001")

    def test_format_6c(self):
        b = {"rapport.json": b'{"test":true}'.ljust(2048), "JOURNAL.TXT": b"6C".ljust(1024)}
        b["VALIDES.SHA"] = b"".join(somme(n, v) for n, v in b.items()).ljust(511) + b"\n"
        self.ecrire(b)
        etat, doc, _ = lire(self.fd, self.slot.name)
        self.assertEqual((etat, doc), ("valide", {"test": True}))
        self.ecrire({n: v for n, v in fichiers().items() if n not in ANCIEN})
        with self.assertRaisesRegex(ValueError, "ambigu"):
            lire(self.fd, self.slot.name)


class Temoin:
    def __init__(self, path):
        self.path = path
        self.f = path.open("x+b", buffering=0)
        self.zones = []
        p = 512
        for taille in CAPACITES.values():
            self.zones.append((p, taille))
            p += taille
        self.slots = [self.zones]
        self.sessions = set()
        self.f.truncate(p + 512)
        self.immuable = os.fstat(self.f.fileno())

    def identite(self):
        if not os.path.samestat(self.immuable, self.path.lstat()):
            raise ValueError("Identité du fichier perdue")

    def controle(self):
        return [("libre", "synthetique")]


class Garde(TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.media = Temoin(self.root/"image")
        self.stack.callback(self.media.f.close)
        self.g = Serveur(self.media, self.root)
        self.stack.callback(self.g.socket.close)

    def admission(self):
        self.g.reserver()
        self.g.admettre(bytes([0x12])*16, time.monotonic()+2)

    def write(self, pos=512):
        return self.g.traiter(1, pos, 512, b"x"*512)[0]

    def test_ecriture_sans_bail(self):
        self.assertNotEqual(self.write(), 0)
        self.assertEqual(self.g.ecritures, [])

    def test_hors_zone_et_quarantaine(self):
        self.admission()
        self.assertNotEqual(self.write(0), 0)
        self.assertNotEqual(self.write(), 0)
        self.assertEqual(self.g.ecritures, [])

    def test_lecture_hors_relecture(self):
        self.admission()
        self.assertNotEqual(self.g.traiter(0, 0, 512, b"")[0], 0)
        self.assertNotEqual(self.write(), 0)

    def test_continuite_du_bail(self):
        self.admission()
        self.media.path.rename(self.root/"ancien")
        self.media.path.write_bytes(bytes(1024))
        self.assertNotEqual(self.write(), 0)
        self.media.path.unlink()
        (self.root/"ancien").rename(self.media.path)
        self.assertNotEqual(self.write(), 0)
        self.assertEqual(self.g.ecritures, [])

    def test_relecture_avant_flush(self):
        self.admission()
        self.assertEqual(self.write(), 0)
        self.assertNotEqual(self.g.traiter(0, 512, 512, b"")[0], 0)
        self.assertEqual(self.g.etat, "quarantaine")

    def test_flush_echoue(self):
        self.admission()
        self.assertEqual(self.write(), 0)
        with mock.patch("media.os.fsync", side_effect=OSError("test")):
            self.assertNotEqual(self.g.traiter(3, 0, 0, b"")[0], 0)
        self.assertNotEqual(self.write(1024), 0)
        self.assertEqual(self.g.fsync, 0)

    def test_relecture_divergente(self):
        self.admission()
        self.assertEqual(self.write(), 0)
        self.assertEqual(self.g.traiter(3, 0, 0, b"")[0], 0)
        with mock.patch("media.os.pread", return_value=bytes(512)):
            self.assertNotEqual(self.g.traiter(0, 512, 512, b"")[0], 0)
        self.assertNotEqual(self.write(1024), 0)

    def test_expiration(self):
        self.admission()
        self.g.deadline = 0
        self.assertNotEqual(self.write(), 0)
        self.assertEqual(self.g.ecritures, [])

    def test_revocation(self):
        self.admission()
        self.g.revoquer()
        self.assertNotEqual(self.write(), 0)
        self.assertEqual(self.g.ecritures, [])

    def test_epoque_deja_publiee(self):
        self.g.reserver()
        self.media.sessions.add("12"*16)
        with self.assertRaises(ValueError):
            self.g.admettre(bytes([0x12])*16, time.monotonic()+2)
        self.assertNotEqual(self.write(), 0)


if __name__ == "__main__":
    main()
