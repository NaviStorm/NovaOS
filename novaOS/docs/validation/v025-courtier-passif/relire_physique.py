# SPDX-License-Identifier: MIT
"""Relecture documentaire hors ligne. Offline evidence replay, private inputs only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / "v025-r05-msi"))
from photos import planche
from relire import assembler, decoder, page, prefixe_efi

# Cadrage sur la grille historique de 650 points, spécifique aux originaux.
GEOMETRIE = {5737: (26, 96, 131, 69, 69, .1, 0), 5740: (21, 65, 149, 75, 75, .5, 0)}
SOURCE = "0d1b245bfd59998d99d16daa89219ca4416ad103"
IMAGE = "965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def exiger(ok, message):
    if not ok:
        raise ValueError(message)


def texte(obj):
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def unique(doc, genre):
    r, = (x for x in doc["enregistrements"] if x["type"] == genre)
    return r


def extraire(a, n):
    image = a.originaux / f"IMG_{n}.HEIC"
    if a.pages:
        return (a.pages / f"{n}.pages").read_text().splitlines()
    if n not in GEOMETRIE:
        return subprocess.check_output([a.lecteur, image], text=True).splitlines()
    with tempfile.TemporaryDirectory(dir=a.sortie) as d:
        return list(planche(image, a.lecteur, Path(d), *GEOMETRIE[n]))


def reconstituer(a, n, total):
    lignes = sorted(extraire(a, n), key=lambda x: page(x)[1])
    blocs = [page(x) for x in lignes]
    exiger([x[1] for x in blocs] == list(range(total)), f"Indices {n}")
    cle = blocs[0][0]
    version, attendu, nombre, codec, pas, taille, longueur = cle
    exiger(version == 2 and nombre == total and codec == int(n not in GEOMETRIE)
           and all(x[0] == cle for x in blocs), f"En-têtes {n}")
    flux = b"".join(x[2] for x in blocs)
    brut = assembler(lignes)
    doc = decoder(brut)
    prefixe = prefixe_efi(brut, unique(doc, "bilan_natif"))
    exiger(len(flux) == taille and len(brut) == longueur and not doc["budget_epuise"]
           and sha(brut) == attendu.hex() == doc["sha256"]
           and sha(prefixe) == doc["sha256_efi"], f"Intégrité {n}")
    (a.sortie / f"{n}.pages").write_text("\n".join(lignes) + "\n")
    (a.sortie / f"{n}.bin").write_bytes(brut)
    (a.sortie / f"{n}.json").write_text(texte(doc))
    preuve = dict(codec=codec, pas=pas, transport=taille, octets=longueur,
                  sha256=sha(brut), sha256_flux=sha(flux), sha256_efi=sha(prefixe),
                  pages=[sha(bytes.fromhex(x[5:])) for x in lignes])
    return brut, doc, preuve


def machine(a, nom, precedent, ancien, brut, doc, nombre, retraits, unites):
    ref = (a.precedent / f"{ancien}.bin").read_bytes()
    exiger(sha(ref) == precedent["qr"][str(ancien)]["sha256"], "Témoin historique")
    avant = decoder(ref)
    b = unique(doc, "bilan_natif")
    r = unique(doc, "remise_ethernet")
    lignes = doc["enregistrements"]
    pci = [x["bdf"] for x in lignes if x["type"] == "fonction_native"]
    drhd = {x["base"]: {k: hex(v) for k, v in x["lecture_passive"].items()}
            for x in lignes if x["type"] == "unite_native"}
    historique = precedent["machines"][nom]
    exiger(len(pci) == len(set(pci)) == b["fonctions"] == nombre
           and len(drhd) == b["unites"] == unites and drhd == historique["drhd"]
           and b["retraits"] == retraits and b["retrait_incertain"] is False
           and r["activation_autorisee"] is False, "Inventaire ou droits")
    exiger(prefixe_efi(brut, b) == prefixe_efi(ref, unique(avant, "bilan_natif")),
           "Variation EFI")
    anciens = avant["enregistrements"]
    exiger(len(lignes) == len(anciens), "Nombre d'enregistrements")
    changements = [x["type"] for x, y in zip(lignes, anciens) if x != y]
    if nom == "Dynabook":
        exiger(changements == ["remise_ethernet"] and r["bdf"] == "0000:00:1f.6", "Écart TGP")
        diag = unique(avant, "remise_ethernet")
        exiger({k for k in r if r[k] != diag[k]} == {"brut", "diagnostic"}, "Champs TGP")
        remplacements = {
            "PI 6a000000+1a420000 type 3 titulaire 1 attr 1 caps c300000000026001":
            "PI 6a000000+1a420000 type 3 titulaire 4097 attr 1 caps c300000000026001",
            "BAR0 refuse | ressource PI occupee ou incompatible":
            "BAR0 refuse | delegation exclusive absente",
        }
        exiger(all(diag["diagnostic"].count(k) == 1 for k in remplacements)
               and r["diagnostic"] == [remplacements.get(s, s) for s in diag["diagnostic"]],
               "Autre différence TGP")
    else:
        exiger(ref == brut and r["bdf"] == "0000:03:00.0"
               and any("BAR0 refuse" in s and "GM107" in s for s in r["diagnostic"]), "Écart MSI")
    # Projection publique bornée. Les photos, séries et données binaires restent privées.
    return dict(pci=nombre, retraits=retraits, incertain=False, activation=False,
                drhd=drhd, bdf=r["bdf"], lignes=[s for s in r["diagnostic"]
                if s.startswith(("PI ", "BAR0 ", "DRHD ", "Pont ", "Alias/P2P"))],
                enregistrements=len(lignes), differences=changements,
                precedent=sha(ref), identique_au_precedent=brut == ref,
                meme_prefixe_efi=True, brut_egal_decompresse=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for nom in ("originaux", "precedent", "sortie"):
        cli.add_argument(nom, type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--lecteur", type=Path)
    mode.add_argument("--pages", type=Path)
    a = cli.parse_args()
    os.umask(0o077)
    a.sortie.mkdir(mode=0o700)
    precedent = json.loads((ICI.parent / "v025-remise-ethernet/preuves-physiques.json").read_bytes())
    heic = {p.name: sha(p.read_bytes()) for p in
            (a.originaux / f"IMG_{i}.HEIC" for i in range(5735, 5741))}
    resultat = dict(candidat=SOURCE, image_declaree=IMAGE, heic=heic, qr={}, machines={})
    for nom, i, j, total, ancien, pci, retraits, unites in (
        ("Dynabook", 5736, 5737, 26, 5732, 21, 8860, 4),
        ("MSI", 5739, 5740, 21, 5729, 16, 4999, 2),
    ):
        x, doc, resultat["qr"][i] = reconstituer(a, i, 3)
        y, autre, resultat["qr"][j] = reconstituer(a, j, total)
        exiger(x == y and doc == autre, "Divergence brut/Zstd")
        resultat["machines"][nom] = machine(a, nom, precedent, ancien, x, doc, pci, retraits, unites)
    print(texte(resultat), end="")


if __name__ == "__main__":
    main()
