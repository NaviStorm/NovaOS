"""Refuser des preuves incohérentes en relisant les observations publiées."""
from io import BytesIO
import json
from pathlib import Path
import unittest
from zipfile import Path as ZipPath, ZipFile

from archives import FICHIERS
from archives_multi import chaine
from icmp import lire, verifier_echange
from qualifier import trames, verifier


ARCHIVE = Path(__file__).resolve().parents[2] / "docs/validation/vtd-remise-materielle/preuves.zip"


class RelectureRemise(unittest.TestCase):
    def test_modification_voisin_et_registre(self):
        for partie, champ, valeur, message in (
            ("apres_fermeture", "descripteurs", 1, "Fermeture BME"),
            ("propres", "FSTS", 2, "Désaccord QMP"),
            ("avant_fermeture", "rtaddr", 4096, "Fermeture BME"),
            ("apres_fermeture", "autre_bme", 3, "Fermeture BME"),
        ):
            with self.subTest(champ=champ), ZipFile(ARCHIVE) as original:
                doc = json.loads(original.read("q35/reseau/controle.json"))
                etat = doc["ovmf"][partie]
                if champ == "autre_bme":
                    self.assertNotEqual(etat["commandes"]["0030"], valeur)
                    etat["commandes"]["0030"] = valeur
                else:
                    self.assertNotEqual(etat[champ], valeur)
                    etat[champ] = valeur
                mem = BytesIO()
                with ZipFile(mem, "w") as copie:
                    for nom in FICHIERS:
                        brut = json.dumps(doc) if nom == "controle.json" else original.read("q35/reseau/" + nom)
                        copie.writestr("run/" + nom, brut)
                with ZipFile(mem) as entree, self.assertRaisesRegex(ValueError, message):
                    verifier(ZipPath(entree, "run/"))

    def test_reponse_d_une_autre_incarnation(self):
        with ZipFile(ARCHIVE) as z:
            p = trames(z.read("q35/partage/ethernet.pcap"))
        with self.assertRaisesRegex(ValueError, "non associée"):
            verifier_echange([p[0], p[3]])
        for i in (0, 12, 14, 16, 22, 24, 34, 36, 48, 59):
            with self.subTest(octet=i), self.assertRaises(ValueError):
                mauvaise = bytearray(p[0])
                mauvaise[i] ^= 1
                lire(mauvaise, True)

    def test_chaine_des_ouvertures_ovmf(self):
        with ZipFile(ARCHIVE) as z:
            d = json.loads(z.read("controle-ovmf.json"))
        for index, champ, valeur in ((0, "avant", "absent"), (-1, "bases_verifiees", False),
                                      (-1, "initialisations", {"VendorKeysNv": "00"})):
            with self.subTest(champ=champ), self.assertRaises(ValueError):
                essai = d["controles"][index] | {champ: valeur}
                controles = list(d["controles"])
                controles[index] = essai
                chaine(d | {"controles": controles})


if __name__ == "__main__":
    unittest.main()
