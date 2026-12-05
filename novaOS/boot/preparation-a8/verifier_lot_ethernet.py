# SPDX-License-Identifier: MIT
"""Relire toutes les topologies passives du lot PCI, sans lancer de VM."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

from verifier_photo import assembler, comparer, decoder, verifier


def exiger(valeur, message):
    if not valeur:
        raise ValueError(message)


def relire(dossier, police):
    verifier(dossier, police)
    q = json.loads((dossier / "qualification.json").read_bytes())
    # Ordre des démarrages, y compris le contrôle historique intercalé.
    cpu = {"standard": 4, "qr": 2, "mono": 1, "six": 6, "huit": 8,
           "ancien_fragment": 4, "standard_fragment": 4, "qr_fragment": 4}
    if "standard_haut" in q["cas"]:
        cpu.update(standard_haut=4,qr_haut=2)
        for nom, cas in q["cas"].items():
            if nom == "ancien_fragment":
                continue
            exiger(any("titulaire reservation coeur DXE" in ligne for ligne in cas["serie"])
                   and any("PI ECAM compatible" in ligne for ligne in cas["serie"]),
                   "Réservation ECAM du coeur DXE non identifiée")
        for nom in ("standard_haut","qr_haut"):
            f=q["cas"][nom]["frontiere"]
            exiger(f["physique"]==1<<32 and f["va"]-f["offset"]==1<<32 and f["ram"][2]==0,
                   "HHDM haut absent")
    if "qr_brut" in q["cas"]:
        cpu["qr_brut"]=2
    exiger(set(q["cas"]) == set(q["banques"]) == set(cpu), "Inventaire des démarrages")
    precedent = q["original"]
    bases = q["banques"]["standard"]["avant"]["bases"]
    with ZipFile(dossier / "traces.zip") as archive:
        exiger(archive.testzip() is None, "CRC des traces")
        for cas, n in cpu.items():
            b = q["banques"][cas]
            exiger(b["avant"]["fichier"] == precedent and
                   b["avant"]["bases"] == b["apres"]["bases"] == bases, f"{cas} : OVMF")
            precedent = b["apres"]["fichier"]
            r = q["cas"][cas]
            exiger(set(r["avant"]) == {"media1", "interne", "temoin_nvme"}
                   and r["avant"] == r["terminal"] and all(not v["wr_bytes"]
                   for v in r["terminal"].values()), f"{cas} : supports")
            if cas.endswith("fragment"):
                exiger(r["fixture"]["coupure"] == 4224 and r["fixture"]["type"] == 6, "Fragmentation")
            if cas == "ancien_fragment":
                exiger(r["image"] == "f34db95b5f12cfc2575754a67d04a03c6bdf2c0786aec31b0d91667cd78a4025"
                       and any("Occupied" in s for s in r["panique"])
                       and any("refus=R02" in s for s in r["panique"]), "Témoin R02 historique")
                continue
            ids = ([0, 2, 4, 6] if cas.endswith("fragment") else
                   [0, 1, 2, 4, 5, 6] if cas == "six" else list(range(n)))
            exiger(r["image"] == q["image"] and r["apics"] == ids and r["cpu"] == n
                   and r["lapic"] == ["SMP LAPIC " + ("x2APIC" if cas == "huit" else "xAPIC")],
                   f"{cas} : topologie")
            exiger(set(r["empreintes"].values()) == {hashlib.sha256(bytes(4 << 20)).hexdigest()}
                   and all(len(archive.read(f"{cas}/{carte}.pcap")) == 24 for carte in ("intel", "inconnu")),
                   f"{cas} : témoins bloc et réseau")
            trace = archive.read(cas + ".log")
            exiger(hashlib.sha256(trace).hexdigest() == r["trace_sha256"], f"{cas} : trace")
            if cas != "standard":
                exiger(0 < r["debut_trace"] <= len(trace) and not trace[r["debut_trace"]:].strip(),
                       f"{cas} : activité après entrée noyau")
            image = dossier / (cas + ".png")
            ppm = subprocess.check_output(["magick", image, "-depth", "8", "ppm:-"])
            pixels = comparer(ppm, r["serie"], police)
            exiger(pixels == r["pixels"] and not pixels["divergents"] and
                   "A8 Pilotes actifs 0 | DMA non attribue" in r["serie"] and
                   "A8 VERDICT PASSIF OK | arret local | A8 ferme" in r["serie"], f"{cas} : verdict")
        for suffixe in (["_fragment", "_haut"] if "qr_haut" in cpu else ["_fragment"])+(["_brut"] if "qr_brut" in cpu else []):
            lignes = archive.read("pages-qr"+suffixe+".txt").decode().splitlines()
            raw = assembler(lignes)
            exiger(q["optique"+suffixe] == dict(pages=len(lignes), octets=len(raw),
                   sha256=hashlib.sha256(raw).hexdigest()) and not decoder(raw)["budget_epuise"], "QR "+suffixe)
    arm = q["arm"]
    originaux = arm["retrait"]["originaux"]
    exiger(arm["retrait"]["copie_supprimee"] and arm["prevol"]["gic"] == 2 and
           arm["prevol"]["iso"] == originaux[2], "Prévol et retrait ArmVirt")
    precedent = originaux[1]
    for n in (1, 2, 4, 8):
        s, b = arm["smp"][str(n)], arm["magasins"][str(n)]
        exiger(s["cpu"] == n and len(s["lignes"]) == n and s["rendezvous"] == (1 << n) - 1
               and s["code_lecture_seule"] and s["sha256"] == originaux and b["avant"]["fichier"] == precedent
               and b["avant"]["bases"] == b["apres"]["bases"], f"ArmVirt {n} CPU")
        precedent = b["apres"]["fichier"]
    print(f"{len(cpu)-1} terminaux passifs, témoin R02 et quatre rendez-vous ArmVirt vérifiés.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dossier", type=Path)
    cli.add_argument("police", type=Path)
    args = cli.parse_args()
    relire(args.dossier, args.police)
