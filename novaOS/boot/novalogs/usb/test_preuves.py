# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur des traces natives Q35. Aucun démarrage."""
import json
from copy import deepcopy
from pathlib import Path
import unittest
import zipfile

from preuves import lectures_natives
from pages_cpu import verifier as verifier_pages_cpu


class TracesNatives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preuve = Path(__file__).resolve().parents[3] / "docs/validation/mmio-vtd-remise-usb/q35.zip"
        with zipfile.ZipFile(preuve) as archive:
            cls.obs = json.loads(archive.read("releve.json"))["cas"]["origine"]
            debut, fin = cls.obs["trace_intervalle"]
            empreinte = cls.obs["trace_sha256"]
            cls.trace = archive.read(f"traces/{empreinte}.log")[debut:fin].splitlines()
            cls.serie = archive.read("origine/serie.log").decode().splitlines()

    def test_temoins_concordants(self):
        lectures_natives("origine", self.obs, self.trace, self.serie)

    def test_port_invente_dans_le_journal(self):
        journal = [s.replace("connectes 1 ", "connectes 2 ") for s in self.serie]
        with self.assertRaisesRegex(ValueError, "État xHCI du noyau"):
            lectures_natives("origine", self.obs, self.trace, journal)

    def test_irq_effacee_dans_le_journal(self):
        journal = [s.replace("IE true IP true", "IE true IP false") for s in self.serie]
        with self.assertRaisesRegex(ValueError, "État IR0 du noyau"):
            lectures_natives("origine", self.obs, self.trace, journal)

    def test_port_omis_dans_la_trace(self):
        trace = [s for s in self.trace if not s.startswith(b"usb_xhci_port_read port 1,")]
        with self.assertRaisesRegex(ValueError, "Décompte MMIO indépendant"):
            lectures_natives("origine", self.obs, trace, self.serie)

    def test_pte_modifie_ou_conserve_apres_lecture(self):
        rts, = {int(l.rsplit(b" ", 1)[1], 16) for l in self.trace
                if l.startswith(b"usb_xhci_cap_read off 0x0018,")}
        for etat, bit in (("observer", 2), ("interrupteur", 4), ("terminal", 1)):
            with self.subTest(etat=etat):
                pages = deepcopy(self.obs["pages_cpu"])
                pages[etat]["page"]["mots"][-1][1] |= bit
                with self.assertRaises(ValueError):
                    verifier_pages_cpu(pages, rts)

    def test_pat_modifie(self):
        rts, = {int(l.rsplit(b" ", 1)[1], 16) for l in self.trace
                if l.startswith(b"usb_xhci_cap_read off 0x0018,")}
        pages = deepcopy(self.obs["pages_cpu"])
        pages["observer"]["pat"] = 0x0606060606060606
        with self.assertRaisesRegex(ValueError, "Type PAT"):
            verifier_pages_cpu(pages, rts)


if __name__ == "__main__":
    unittest.main()
