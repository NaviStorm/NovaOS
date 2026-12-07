"""Vérifie que la relecture rejette cinq contradictions dans la preuve nominale."""
from io import BytesIO
import json
from pathlib import Path
import unittest
from zipfile import Path as ZipPath, ZipFile

from qualifier import verifier

ARCHIVE = Path(__file__).resolve().parents[2] / "docs/validation/vtd-backend-production/preuves.zip"


class Relecture(unittest.TestCase):
    def test_refus_contradictions(self):
        cas = [
            ("tables_avant", "sid", 64, "Source DMA/IRQ ou destination inattendue"),
            ("tables_apres", "wait", 7, "Ordre des invalidations au retrait"),
            ("tables_avant", "feuilles", [3, 3, 3, 2], "Tables matérielles"),
            (None, "reemploi_cpu", 6, "Admis, retrait et réemploi"),
            ("compteurs_fin", "wr_operations", 1, "Accès au disque protégé"),
        ]
        with ZipFile(ARCHIVE) as original:
            for partie, champ, valeur, motif in cas:
                with self.subTest(champ=champ):
                    doc = json.loads(original.read("q35/msi/controle.json"))
                    cible = doc["ovmf"] if partie is None else doc["ovmf"][partie]
                    self.assertNotEqual(cible[champ], valeur)
                    cible[champ] = valeur
                    copie = BytesIO()
                    with ZipFile(copie, "w") as sortie:
                        sortie.writestr("cas/controle.json", json.dumps(doc))
                        for nom in ("ethernet.pcap", "qemu.log"):
                            sortie.writestr("cas/" + nom, original.read("q35/msi/" + nom))
                    with ZipFile(copie) as entree, self.assertRaises(ValueError) as refus:
                        verifier(ZipPath(entree, "cas/"))
                    self.assertEqual(str(refus.exception), motif)


if __name__ == "__main__":
    unittest.main()
