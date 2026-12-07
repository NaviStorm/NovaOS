# SPDX-License-Identifier: MIT
"""Reproduire les chemins relatifs Rust dans un témoin privé."""
from pathlib import Path


def lecteur(temp, courant):
    a = Path(__file__).resolve().parent
    t = Path(temp) / a.name
    t.mkdir()
    if courant:
        for nom in ("arbre_pci.rs", "../diagnostic-5u/acs_intel.rs"):
            cible = t / nom
            cible.parent.mkdir(exist_ok=True)
            cible.write_bytes((a / nom).read_bytes())
    return t
