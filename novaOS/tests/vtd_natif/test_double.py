# SPDX-License-Identifier: MIT
"""Contre-épreuves du rapprochement des deux captures et des titulaires Ring 3."""
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from liaison_pci import LOCAL
from qualifier import trames
from verifier_double import confinement, livraison, titulaires


class Double(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Cette référence immuable reste disponible avant toute nouvelle VM.
        archive = Path(__file__).resolve().parents[2] / "docs/validation/v025-geometrie-ecam/ethernet.zip"
        with ZipFile(archive) as z:
            o = json.loads(z.read("suite/controle.json"))["ovmf"]
            cls.lignes = o["noyau"]
            cls.liaison = o["liaison"]
            cls.tx = [f for f in trames(z.read("suite/ethernet.pcap")) if f[6:12] == LOCAL]
            cls.livrees = trames(z.read("suite/livraison.pcap"))

    def test_livraison_independante(self):
        livraison(self.tx, self.livrees, self.liaison)
        for capture in (self.tx, self.livrees[:-1], self.livrees[::-1]):
            with self.assertRaisesRegex(ValueError, "trames livrées"):
                livraison(self.tx, capture, self.liaison)
        for pertes in ([7, 8, 25, 25], [0, 7, 8, 25], [7, 8, 25, len(self.tx) + 1]):
            with self.assertRaisesRegex(ValueError, "Indices"):
                livraison(self.tx, self.livrees, dict(self.liaison, pertes_tx_base_un=pertes))
        with self.assertRaisesRegex(ValueError, "Empreinte"):
            livraison(self.tx, self.livrees, dict(self.liaison, livres_sha256="0" * 64))

    def test_sorties_distinctes(self):
        titulaires(self.lignes)
        for prefixe in ("PROC pid=", "VTDM serveur SDK TCP Exit", "VTDM application SDK UDP pid="):
            with self.assertRaises(ValueError):
                titulaires([s for s in self.lignes if not s.startswith(prefixe)])
        with self.assertRaises(ValueError):
            titulaires([s.replace("serveur SDK TCP pid=5", "serveur SDK TCP pid=4") for s in self.lignes])

    def test_confinement_explicite(self):
        o = dict(confinement_ip=True, liaison_locale="AF_UNIX sous verrou NovaOS")
        confinement(o)
        for faux in ({}, dict(o, confinement_ip=1), dict(o, liaison_locale="")):
            with self.assertRaisesRegex(ValueError, "Confinement"):
                confinement(faux)
