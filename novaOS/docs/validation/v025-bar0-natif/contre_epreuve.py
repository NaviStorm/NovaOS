# SPDX-License-Identifier: MIT
"""Conserver la vérification historique sans accepter un manifeste altéré.
Preserve historical verification without accepting a modified manifest.
"""
from pathlib import Path
import sys
import tempfile

ici = Path(__file__).resolve().parent
sys.path.insert(0, str(ici.parents[2] / "tests/vtd_natif"))
from verifier_bar import verifier_hotes


def verifier(d):
    verifier_hotes(d, False, False, False, False, False, False)


ancien = ici.parent / "v025-courtier-ethernet"
verifier(ancien)
with tempfile.TemporaryDirectory() as t:
    d = Path(t)
    for nom in ("qualification.json", "acteurs.json", "hotes-bar.json"):
        (d / nom).write_bytes((ancien / nom).read_bytes())
    for nom, motif in (("hotes-bar.json", "Manifeste historique du courtier passif"),
                       ("acteurs.json", "Origine des projections, témoins et code de rejeu")):
        p = d / nom
        initial = p.read_bytes()
        p.write_bytes(initial + b" ")
        try:
            verifier(d)
        except ValueError as erreur:
            if str(erreur) != motif:
                raise
        else:
            raise AssertionError(nom)
        p.write_bytes(initial)
print("965e8fcc OK, 2 mutations refusées / rejected")
