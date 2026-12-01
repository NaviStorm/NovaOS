"""Injecter des contradictions uniquement dans les preuves synthétiques archivées."""
from io import BytesIO
import json
from pathlib import Path
import unittest
from zipfile import Path as ZipPath, ZipFile

from multidomaines import verifier

ARCHIVE = Path(__file__).resolve().parents[2] / "docs/validation/vtd-multidomaines-physiques/preuves.zip"


class Relecture(unittest.TestCase):
    def temoin(self, modifier, message):
        prefixe = "q35/valide1/"
        with ZipFile(ARCHIVE) as original:
            doc = json.loads(original.read(prefixe + "controle.json"))
            modifier(doc["ovmf"])
            memoire = BytesIO()
            with ZipFile(memoire, "w") as sortie:
                sortie.writestr(prefixe + "controle.json", json.dumps(doc))
                for f in ("ethernet.pcap", "qemu.log"):
                    sortie.writestr(prefixe + f, original.read(prefixe + f))
        with ZipFile(memoire) as entree, self.assertRaisesRegex(ValueError, message):
            verifier(ZipPath(entree, prefixe))

    def test_domaines(self):
        def partager(o):
            ds = o["jalons"][1]["tables"]["domaines"]
            ds["56"]["cadres"][0] = ds["64"]["cadres"][0]
        self.temoin(partager, "Cadre DMA partagé")

    def test_voisin_sans_progression(self):
        def figer(o):
            avant, apres = o["jalons"][2:4]
            apres["compteurs"]["donnees"] = avant["compteurs"]["donnees"]
        self.temoin(figer, "Aucune nouvelle E/S")

    def test_invalidation_globale(self):
        def substituer(o):
            o["jalons"][3]["tables"]["descripteurs"][-2] = "0x4"
        self.temoin(substituer, "Retrait IRQ non ciblé")

    def test_reemploi_anticipe(self):
        def avancer(o):
            o["reemplois"][0]["wait"] = o["jalons"][3]["tables"]["wait"]
        self.temoin(avancer, "Preuve de réemploi")

    def test_reponse_du_pair_absente(self):
        self.temoin(lambda o: o["pair"].pop(), "Échanges Ethernet")


if __name__ == "__main__":
    unittest.main()
