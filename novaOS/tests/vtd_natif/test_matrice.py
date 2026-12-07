# SPDX-License-Identifier: MIT
import unittest
from verifier_ecam import matrice


class Entrees(unittest.TestCase):
    def test_ancien_et_planche(self):
        noms = "standard mono six huit qr standard_fragment qr_fragment standard_haut qr_haut ancien_fragment"
        cas = {k: {"serie": []} for k in noms.split()}
        cas["ancien_fragment"] = {}  # Le témoin R02 historique ne contient pas cette série.
        q = {"cas": cas}
        self.assertEqual(len(matrice(q)), 9)
        cas["qr"]["serie"] = ["NVPLAN Zstd 7194 1774 1 11"]
        with self.assertRaises(ValueError):
            matrice(q)
        q["optique_brut"] = {}
        with self.assertRaises(ValueError):
            matrice(q)
        cas["qr_brut"] = {"serie": cas["qr"]["serie"]}
        with self.assertRaises(ValueError):
            matrice(q)
        cas["qr_brut"]["serie"] = ["NVPLAN brut 7194 7194 4 5"]
        self.assertEqual(len(matrice(q)), 10)
        del cas["six"]
        with self.assertRaises(ValueError):
            matrice(q)
