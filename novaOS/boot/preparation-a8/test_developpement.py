"""Contre-épreuves en mémoire des deux seules exceptions accordées à OVMF."""
import struct
import unittest
from uuid import UUID
from developpement import EXCEPTIONS, verifier_variables


class Metadonnees(unittest.TestCase):
    def setUp(self):
        self.limine = ("LimineLastBootedEntry", bytes(16))
        self.entrees = {}
        for nom, guid, attr in (
            ("certdb", "d9bee56e-75dc-49d9-b4d7-b534210f637a", 39),
            ("VendorKeysNv", "9073e4e0-60ec-4b6e-9903-4c223c260f3c", 35),
        ):
            self.entrees[(nom, UUID(guid).bytes_le)] = (struct.pack("<II", 0, attr), bytes.fromhex(EXCEPTIONS[nom]))

    def test_exactes(self):
        self.assertEqual(verifier_variables(self.entrees, {}, self.limine), EXCEPTIONS)

    def test_refus_contenu_attribut_espace_de_noms_et_variable_inconnue(self):
        for (nom, guid), (meta, data) in self.entrees.items():
            for cle, valeur in (
                ((nom, guid), (meta, data + b"\0")),
                ((nom, guid), (bytes(8), data)),
                ((nom, bytes(16)), (meta, data)),
                (("dbt", guid), (meta, data)),
            ):
                with self.subTest(cle=cle), self.assertRaises(ValueError):
                    verifier_variables({cle: valeur}, {}, self.limine)
