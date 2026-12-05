# SPDX-License-Identifier: MIT
"""Rejouer les deux chemins du comparateur avant de réserver le banc."""
import unittest
from pathlib import Path

from pixels_regression import comparer


class Pixels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.police, = Path.home().glob(".cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs")
        cls.font = (Path(__file__).resolve().parents[2] /
                    "kernel/src/hardware/framebuffer/spleen-8x16.bin").read_bytes()

    def ecran(self, lignes, qr=False):
        # Fixture indépendante, cellules de 9 × 18. La zone optique est
        # volontairement factice. verifier_planche contrôle les vrais codes.
        fond, texte = (b"\xff"*3, bytes(3)) if qr else (bytes((5, 12, 22)), b"\xff"*3)
        rgb = bytearray(fond * (900*180))
        if qr:
            rgb[:3] = texte
        for y, ligne in lignes.items():
            for x, ch in enumerate(ligne):
                i = (ord(ch)-32)*16
                for j, bits in enumerate(self.font[i:i+16]):
                    for k, bit in enumerate(f"{bits:08b}"):
                        if bit == "1":
                            p = 3*((18*y+j)*900+9*x+k)
                            rgb[p:p+3] = texte
        return b"P6\n900 180\n255\n" + rgb

    def test_standard(self):
        titre = "NovaOS | Diagnostic passif des decodeurs VT-d"
        for mesures in ([], ["Temps inclusifs us/appels | PCI 1/1",
                             "Temps inclusifs us/appels | alias 2/1"]):
            visible = mesures + [titre, "VERDICT PASSIF OK"]
            journal = ["A8 Console paginee Spleen native | journal RAM",
                       "A8 hors synthese"] + ["A8 "+s for s in visible]
            ppm = self.ecran(dict(enumerate(visible)) | {9: "OK | 1/1"})
            self.assertEqual(comparer(ppm, journal, self.police)["divergents"], 0)
            self.assertEqual(comparer(ppm[:-1]+b"X", journal, self.police)["divergents"], 1)

    def test_qr(self):
        journal = ["A8 Console paginee Spleen native | journal RAM", "A8 OK",
                   "NVPLAN Zstd 32 20 1 3"]
        titre = "NovaOS QR fixes | Zstd 32 -> 20 octets | 1 codes a photographier"
        for temps in ("", "Zstd 1 us | rendu 2 us", "Zstd ? us | rendu ? us"):
            pied = titre + (" | "+temps if temps else "")
            ppm = self.ecran({8: pied, 9: "OK"}, qr=True)
            lignes = journal + (["NVCHRONO "+temps] if temps else [])
            self.assertEqual(comparer(ppm, lignes, self.police)["divergents"], 0)
        with self.assertRaisesRegex(ValueError, "mesure QR"):
            comparer(ppm, journal + ["NVCHRONO illisible"], self.police)


if __name__ == "__main__":
    unittest.main()
