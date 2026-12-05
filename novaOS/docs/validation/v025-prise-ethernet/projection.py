# SPDX-License-Identifier: MIT
"""Projection publique minimale des deux relevés R05 privés / public projection."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "boot/collecte-pci"))
import relire


def unique(items):
    x, = items
    return x


def lire(dossier, n, digest, ident):
    data = (dossier / f"{n}.bin").read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Relevé différent")
    rows = relire.decoder(data)["enregistrements"]
    nic = unique(r for r in rows if r.get("ident_efi") == ident)
    mots = {w["offset"]: w["brut"] for w in nic["mots"]}
    if mots[0] != ident or mots[8] != nic["classe_efi"]:
        raise ValueError("Identité instable")
    groupes = unique(r["groupes"] for r in rows if r["type"] == "cartes_natives")
    unites = []
    for g in groupes:
        if g["cible"] != "DRHD":
            continue
        lecture = unique(r["lecture_passive"] for r in rows
                         if r["type"] == "unite_native" and r["base"] == g["base"])
        unites.append(dict(base=g["base"], fonctions=len(g["fonctions_declarees"]),
                           ethernet=nic["bdf"] in g["fonctions_declarees"],
                           **{k: format(lecture[k], "x") for k in ("VER","CAP","ECAP","GSTS","FSTS")}))
    unique(u for u in unites if u["ethernet"])
    return dict(source=n, sha256=digest, bdf=nic["bdf"], id=ident, classe_revision=mots[8],
                commande=mots[4][-4:], unites=unites)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    print(json.dumps([
        lire(root, 5722, "51852d0969e4bc7638b5bfef829b0efea2ca77e36d55fadb69b5447a48605ba7", "e0a11969"),
        lire(root, 5725, "52a257efaa4d2d2f01caa119df223ada261858c8585bbb3dbe38238eee3b0d7f", "15fc8086")
    ], indent=2))
