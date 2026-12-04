# SPDX-License-Identifier: MIT
"""Contre-épreuves hors VM des deux points de capture et de la géométrie."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import struct
import unittest
from zipfile import Path as ZipPath, ZipFile

from liaison_pci import LOCAL
from qualifier import trames, verifier
from verifier_ecam import verifier_geometrie


DOSSIER = Path(__file__).resolve().parents[2] / "docs/validation/v025-geometrie-ecam"


class Geometrie(unittest.TestCase):
    def test_geometrie_absente_sur_une_entree(self):
        q = json.loads((DOSSIER / "qualification.json").read_bytes())
        verifier_geometrie(DOSSIER, q)
        serie = q["cas"]["qr_fragment"]["serie"]
        serie[:] = [s for s in serie if not s.startswith("A8 PCIEXBAR 256 Mio")]
        with self.assertRaisesRegex(ValueError, "Géométrie Q35 qr_fragment"):
            verifier_geometrie(DOSSIER, q)

    def test_capture_destination(self):
        with ZipFile(DOSSIER / "ethernet.zip") as z:
            destination = z.read("suite/livraison.pcap")
            fil = z.read("suite/ethernet.pcap")
            avant = fil[:24] + b"".join(
                struct.pack("<IIII", 0, 0, len(f), len(f)) + f
                for f in trames(fil) if f[6:12] == LOCAL
            )
            variantes = {
                "avant_pertes": avant,
                "meme_nombre_octets": destination[:-1] + bytes([destination[-1] ^ 1]),
                "aucune_livraison": destination[:24],
            }
            for cas, capture in variantes.items():
                with self.subTest(cas=cas):
                    copie = BytesIO()
                    with ZipFile(copie, "w") as sortie:
                        for nom in ("controle.json", "ethernet.pcap", "qemu.log"):
                            sortie.writestr("suite/" + nom, z.read("suite/" + nom))
                        sortie.writestr("suite/livraison.pcap", capture)
                    with ZipFile(copie) as entree, redirect_stdout(StringIO()):
                        with self.assertRaisesRegex(ValueError, "seconde capture"):
                            verifier(ZipPath(entree, "suite/"))
