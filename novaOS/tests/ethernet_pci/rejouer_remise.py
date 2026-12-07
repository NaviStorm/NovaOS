# SPDX-License-Identifier: MIT
"""Relecture privée R05. Sortie publique minimale / minimal public projection."""
import hashlib
import json
from pathlib import Path
import struct
import sys

NOVA = Path(__file__).resolve().parents[2]
PRE = NOVA / "docs/validation/v025-prise-ethernet"
sys.path.insert(0, str(NOVA / "boot/collecte-pci"))
import relire


def exiger(ok, raison):
    if not ok:
        raise ValueError(raison)


def mots(f):
    m = {w["offset"]: int(w["brut"], 16) for w in f["mots"]}
    exiger(len(m) == len(f["mots"]) and m[0] == int(f["ident_efi"], 16)
           and m[8] == int(f["classe_efi"], 16), "Vue PCI ambiguë")
    return m


def analyser(dossier, ref):
    n = ref["source"]
    brut = (dossier / f"{n}.bin").read_bytes()
    exiger(hashlib.sha256(brut).hexdigest() == ref["sha256"], "Campagne différente")
    pages = []
    for photo in (n + 1, n + 2):
        lignes = (dossier / f"{photo}.pages").read_text().splitlines()
        exiger(relire.assembler(lignes) == brut, "Divergence optique")
        pages.append(len(lignes))
    rows = relire.decoder(brut)["enregistrements"]
    bilan, = [r for r in rows if r["type"] == "bilan_natif"]
    exiger(not bilan["retrait_incertain"], "Retrait incertain")
    fs = {r["bdf"]: r for r in rows if r["type"] == "fonction_native"}
    gs, = [r["groupes"] for r in rows if r["type"] == "cartes_natives"]
    us = {r["base"]: r["lecture_passive"] for r in rows if r["type"] == "unite_native"}
    exiger(len(us) == len(ref["unites"]), "Couverture DRHD")
    for u in ref["unites"]:
        exiger(all(us[u["base"]][k] == int(u[k], 16)
                   for k in ("VER", "CAP", "ECAP", "GSTS", "FSTS")), "DRHD modifiée")
    bdf = ref["bdf"]
    f = fs[bdf]
    m = mots(f)
    exiger(f["ident_efi"] == ref["id"] and f["classe_efi"] == ref["classe_revision"]
           and m[4] & 65535 == int(ref["commande"], 16), "Profil ou commande")
    g, = [x for x in gs if bdf in x.get("fonctions_declarees", [])]
    voisins = g["fonctions_declarees"]
    etat = us[g["base"]]["GSTS"]
    exiger(g["base"] == "00000000fed91000" and m[4] & 4, "Garde BME")
    actifs = sorted(b for b in voisins if mots(fs[b])[4] & 4)
    stockage = sorted(b for b in voisins if fs[b]["classe_efi"].startswith("01"))
    if n == 5722:
        profil = "Alx"
        amont = fs["0000:00:1c.3"]
        p = mots(amont)
        exiger(p[0] == 0xa1138086 and (p[24] >> 8) & 65535 == 0x303 and
               p[0x140] & 0xfffff == 0x1000d and p[0x144] == 15 and p[0x148] == 0,
               "Pont ALX ou paire ACS Intel décalée différente")
        exiger(fs["0000:01:00.0"]["indicateur"] and "0000:01:00.0" in voisins, "Veto GPU")
        obstacle = dict(acs_cap=p[0x144], acs_ctl=p[0x148], manque=0x1d & ~p[0x144],
                        veto_gpu=True)
    else:
        profil = "Tgp"
        exiger(etat == 1 << 30 and len(voisins) == 18, "Racine héritée")
        obstacle = dict(rtps=True, tes=False, titulaire=None)
    # Contre-épreuve de format uniquement. Les photographies historiques
    # ne contiennent ni ce texte ni un résultat de lecture MAC.
    seg, bus, df = bdf.split(":")
    dev, fn = df.split(".")
    rid = int(seg + bus, 16) * 256 + int(dev, 16) * 8 + int(fn, 16)
    texte = f"MAC {profil} RID {rid:08x} | DMA IRQ refuses | PHY non remis\nSIMULATION".encode()
    essai = bytearray(brut + relire.HEADER.pack(17, 1, 1, len(texte), rid) + texte)
    struct.pack_into("<I", essai, 8, len(essai))
    r = relire.decoder(bytes(essai))["enregistrements"][-1]
    exiger(r["bdf"] == bdf and r["activation_autorisee"] is False, "Extension optique")
    return dict(source=ref["sha256"], pages=pages, controleur=bdf, bar0_bas=f"{m[16]:08x}",
                retraits=bilan["retraits"], racine=g["base"], consommateurs=len(voisins),
                bme=actifs, stockage=stockage, obstacle=obstacle,
                tlv17_simule="refus", droit_physique=False)


if __name__ == "__main__":
    refs = json.loads((PRE / "unites.json").read_bytes())
    exiger([x["source"] for x in refs] == [5722, 5725], "Paire R05")
    print(json.dumps([analyser(Path(sys.argv[1]), r) for r in refs], indent=2))
