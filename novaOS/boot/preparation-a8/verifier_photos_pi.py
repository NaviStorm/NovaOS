# SPDX-License-Identifier: MIT
"""Contrôle privé des deux flux 3415574c. La sortie ne contient aucun original."""
import argparse
import json
from pathlib import Path
import sys

A = Path(__file__).resolve().parent
sys.path.insert(0, str(A.parent / "collecte-pci"))
from relire import assembler, decoder, exiger, prefixe_efi

CAS = (
    ("5690", "5687", 3, 17410, 2519, "821be0ddccbfd0c22b0479c0a3e6f6fb2cd8a722972834dcbf3035c410bbf87c",
     {"fed90000", "fed91000", "fed84000", "fed85000"}, "ressource PI occupee ou incompatible"),
    ("5693", "5684", 2, 13992, 996, "0d5dfb3bb4ef28eae2f892b6ead2730150ff10f18d6109cf4d318c06d17857ce",
     {"fed90000", "fed91000"}, "VSEC NVIDIA | effets et ressources GM107 non prouves"),
)


def verifier(p, numero, ancien, n, taille, retraits, sha, bases, motif):
    pages = (p / numero / "pages.txt").read_text().splitlines()
    exiger(len(pages) == len(set(pages)) == n and all(x.startswith("NVP2:") and
           bytes.fromhex(x[5:])[4] == 1 for x in pages), "Pages compressées attendues")
    brut = assembler(reversed(pages))
    j = decoder(brut)
    exiger(len(brut) == taille and j["sha256"] == sha and not j["budget_epuise"], "Intégrité")
    exiger(brut == (p / numero / "rapport.bin").read_bytes() and
           j == json.loads((p / numero / "rapport.json").read_text()), "Reconstruction")
    def groupe(t):
        return [x for x in j["enregistrements"] if x["type"] == t]
    bilan, = groupe("bilan_natif")
    fs = groupe("fonction_native")
    us = groupe("unite_native")
    efi = decoder(prefixe_efi(brut, bilan))
    exiger(efi["sha256"] == j["sha256_efi"] and efi["topologie"] == j["topologie"], "Préfixe")
    exiger(bilan["retraits"] == retraits and not (bilan["retrait_incertain"] or bilan["arret"])
           and bilan["veto"] == (motif if numero == "5693" else ""), "Bilan")
    exiger(len(us) == len(bases) and {format(int(u["base"], 16), "x") for u in us} == bases and
           all(u.get("refus") == motif and not u["segment"] for u in us), "Unités")
    # Vérifier l'identité intégrale des mots rejoués, indépendamment du verdict.
    source = (A / "rejeu_bar/fa8940c9.pci").read_text().split("# IMG_"+ancien+" ")[1].split("# IMG_")[0]
    attendus = {}
    for ligne in source.splitlines()[1:]:
        if not ligne or ligne.startswith("#"):
            continue
        bdf, _, *mots = ligne.split()
        attendus[bdf] = {int(m[:m.index("=")], 16): int(m.split("=")[1], 16) for m in mots}
    commandes = {}
    total = 0
    for f in fs:
        bdf = f["bdf"]
        mots = {m["offset"]: int(m["brut"], 16) for m in f["mots"]}
        exiger(len(mots) == len(f["mots"]) and mots == attendus.pop(bdf), "Différence ECAM "+bdf)
        exiger(mots[0] == int(f["ident_efi"], 16) and mots[8] == int(f["classe_efi"], 16), "Identité")
        total += len(mots)
        gpu = mots[0] == 0x139b10de
        exiger((f["resultat"], f["motif"]) == (("refus", motif) if gpu else ("observation_locale", "")), bdf)
        if gpu:
            exiger(mots[0x600] == 0x9001000b and mots[0x604] == 0x02410001 and
                   not any(0x608 <= o < 0x900 for o in mots), "VSEC")
        if mots[0] in (0x9a238086, 0x9a258086):
            exiger((mots[0xa00], mots[0xa04]) == (0x1001d, 0x20), "DPC")
        if (mots[8] >> 16 in (0x0200, 0x0302, 0x0106, 0x0108) or mots[8] >> 8 == 0x0c0330):
            commandes[bdf] = dict(pci=f"{mots[0]&65535:04x}:{mots[0]>>16:04x}",
                                  commande=f"{mots[4]&65535:04x}", bme=bool(mots[4] & 4))
    exiger(not attendus, "Fonctions manquantes")
    return dict(photo="IMG_"+numero, pages=n, octets=taille, sha256=sha, prefixe_efi=j["sha256_efi"],
                fonctions=len(fs), mots=total, retraits=retraits, incertains=0,
                refus_drhd={b: motif for b in sorted(bases)}, commandes=commandes)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("collectes", type=Path)
    p = cli.parse_args().collectes
    print(json.dumps([verifier(p, *c) for c in CAS], indent=2))
