"""Contrôles négatifs sur des enregistrements synthétiques en RAM."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from banque import BASES, comparer_bases, utilisation


class Bases(unittest.TestCase):
    def setUp(self):
        self.ref = {(n,b"guid"):(b"meta", n.encode()) for n in (*BASES, "SecureBootEnable", "CustomMode")}
        self.admis = {**self.ref, ("db",b"guid"):(b"meta", b"db admise")}
        self.h = sha256(b"db admise").hexdigest()

    def test_variables_ordinaires(self):
        boot = {**self.admis, ("Boot0001",b"guid"):(b"meta",b"USB")}
        self.assertEqual(comparer_bases(self.ref, boot, self.h),
                         comparer_bases(self.ref, self.admis, self.h))

    def test_toutes_les_bases(self):
        for nom in (*BASES,"SecureBootEnable","CustomMode"):
            key = (nom,b"guid")
            for mutation in ("valeur","attribut","absence","ambiguite"):
                with self.subTest(nom=nom, mutation=mutation):
                    etat = self.admis.copy()
                    if mutation == "absence":
                        del etat[key]
                    elif mutation == "ambiguite":
                        etat[(nom,b"autre")] = etat[key]
                    elif mutation == "attribut":
                        etat[key] = (b"autre",etat[key][1])
                    else:
                        etat[key] = (etat[key][0],b"corrompu")
                    with self.assertRaises(ValueError):
                        comparer_bases(self.ref,etat,self.h)

    def test_cycle_des_descripteurs_sur_fichier_factice(self):
        with tempfile.TemporaryDirectory() as temp:
            racine = Path(temp).resolve()
            prive = racine / "OS-build" / "essai"
            prive.mkdir(mode=0o700, parents=True)
            chemin = prive / "admission.fd"
            chemin.write_bytes(b"fixture")
            chemin.chmod(0o400)
            etat = dict(fichier="debut", bases={"PK":"temoin"})
            with patch("banque.NOVA", racine/"OS"/"novaOS"), patch("banque.controler", return_value=etat):
                for ecriture in (True, False):
                    suivi = {}
                    with utilisation(chemin, suivi, attendu="debut", inscriptible=ecriture) as fd:
                        if ecriture:
                            lecteur, editeur = fd
                            self.assertEqual(lecteur.read(), b"fixture")
                            self.assertNotEqual(editeur.fileno(), lecteur.fileno())
                        else:
                            self.assertIsNone(fd)
                    self.assertEqual(suivi["avant"], suivi["apres"])
                    self.assertEqual(chemin.stat().st_mode & 0o777, 0o400)
                with self.assertRaises(ValueError):
                    with utilisation(chemin, {}, attendu="autre", inscriptible=True):
                        self.fail("banque substituée admise")
            for ecriture in (True, False):
                different = dict(fichier="fin", bases={"PK":"modifie"})
                with patch("banque.NOVA", racine/"OS"/"novaOS"), patch(
                        "banque.controler", side_effect=[etat, different]), self.assertRaises(ValueError):
                    with utilisation(chemin, {}, attendu="debut", inscriptible=ecriture):
                        pass

if __name__ == "__main__":
    unittest.main()
