# SPDX-License-Identifier: MIT
"""Projection publique figée. Aucun accès matériel."""
import hashlib
import json
from pathlib import Path

racine = Path(__file__).resolve().parent
preuve = (racine.parent / "v025-remise-ethernet/preuves-physiques.json").read_bytes()
if hashlib.sha256(preuve).hexdigest() != "71f3d4dc57f0c5ce0396e28e426602c4e088ee5139815e860182edd7716622e2":
    raise ValueError("projection matérielle différente")
for nom, machine in json.loads(preuve)["machines"].items():
    modele = {"Dynabook":"dynabook-tecra-a50-j","MSI":"msi-ge62-6qc"}[nom]
    dmar = json.loads((racine.parents[2]/"tests/fixtures/hardware"/modele/"inventaire.json").read_bytes())["dmar"]
    if dmar["largeur"] != 39:
        raise ValueError("largeur")
    for base, u in machine["drhd"].items():
        print(nom, base, u["VER"], u["CAP"], u["ECAP"], u["GSTS"], hex(dmar["drapeaux"]))
