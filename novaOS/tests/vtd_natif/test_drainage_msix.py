# SPDX-License-Identifier: MIT
"""Contre-épreuves sur les octets publiés, aucune VM."""
import copy
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from drainage_msix import verifier


class Retrait(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = Path(__file__).resolve().parents[2]/"docs/validation/v025-bar-inactives"
        cls.preuve = d/"retrait-msix.zip"
        with ZipFile(d/"ethernet.zip") as z:
            cls.o = json.loads(z.read("msix/controle.json"))["ovmf"]
            cls.trace = z.read("msix/qemu.log").decode("ascii")
        verifier(cls.o, cls.trace)

    def test_refus_conserve_et_essais_distincts(self):
        with ZipFile(self.preuve) as z:
            self.assertEqual(z.read("refus-msix/erreur.txt").decode().strip(),
                             "ValueError: Contexte résiduel")
            self.assertEqual(z.read("refus-msix/msix/entrees.json"),
                             z.read("avant-drainage/msix/entrees.json"))
            self.assertNotEqual(z.read("avant-drainage/msix/entrees.json"),
                                z.read("apres-drainage/msix/entrees.json"))
            serie = z.read("refus-msix/msix/serie.log")
            self.assertIn(b"IRQ=3 ICR=80500002", serie)
            self.assertIn(b"quarantaine masque=true IEC=true restitution=0", serie)
            for nom, nombre in (("refus-msix", 5), ("avant-drainage", 1), ("apres-drainage", 1)):
                r = json.loads(z.read(nom+"/retrait.json"))
                self.assertTrue(r["copie_supprimee"] and r["verrou_libere"])
                self.assertEqual(len(r["controles"]), nombre)
                self.assertTrue(all(c["bases_verifiees"] for c in r["controles"]))
                o = json.loads(z.read(nom+"/msix/controle.json"))["ovmf"]
                self.assertEqual(o["avant"]["bases"], o["apres"]["bases"])
                self.assertEqual(o["compteurs_entree"], o["compteurs_fin"])
                trace = z.read(nom+"/msix/qemu.log").decode("ascii")
                if nom == "apres-drainage":
                    verifier(o, trace)
                else:
                    with self.assertRaises(ValueError):
                        verifier(o, trace)

    def test_chaque_preuve_est_necessaire(self):
        lignes = self.trace.splitlines()
        for i, ligne in enumerate(lignes):
            if "0xfee00000, data 0x0) ->" in ligne:
                continue
            with self.subTest(i=i), self.assertRaises(ValueError):
                verifier(self.o, "\n".join(lignes[:i] + lignes[i+1:]))

    def test_retard_apres_masque_ou_double(self):
        lignes = self.trace.splitlines()
        i = max(i for i, l in enumerate(lignes) if "notify_postponed" in l)
        for t in (lignes[:i]+lignes[i+2:]+lignes[i:i+2], lignes+lignes[i:i+2]):
            with self.assertRaises(ValueError):
                verifier(self.o, "\n".join(t))

    def test_reemploi_pba_et_masques(self):
        for k, v in (("pba", 1), ("pba", 16), ("controle", 0x8004),
                     ("masques", [1, 1, 1, 1, 0])):
            o = copy.deepcopy(self.o)
            o["msix_fin"][k] = v
            with self.assertRaises(ValueError):
                verifier(o, self.trace)
        with self.assertRaises(ValueError):
            verifier(dict(self.o, reemploi_cpu=0), self.trace)

    def test_perte_compte_invite(self):
        for ligne in self.o["noyau"]:
            if ligne.startswith("VTDM MSI-X "):
                with self.assertRaises(ValueError):
                    verifier(dict(self.o, noyau=[v for v in self.o["noyau"] if v != ligne]), self.trace)


if __name__ == "__main__":
    unittest.main()
