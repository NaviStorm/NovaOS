# SPDX-License-Identifier: MIT
"""Préparer les preuves publiques à partir des deux campagnes privées terminées."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests/vtd_natif"))
from archives import membre
from preuves_lot_ethernet import creer, relire
from verifier_lot_ethernet import relire as verifier_ecrans


def lire(path):
    return json.loads(path.read_bytes())


def empreintes(stage):
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(stage.iterdir()) if p.is_file()}


def archiver(q, banc, dossier, police, *, passif_seul=False):
    run, = q.glob("photo-*")
    resultat = lire(run / "qualification.json")
    resultat["campagne_ethernet"] = "non_executee" if passif_seul else "jointe"
    resultat["stage"] = empreintes(q / "diagnostic/stage")
    resultat["reconstruction"] = empreintes(q / "reproduction/stage")
    if len(resultat["stage"]) != 4 or resultat["stage"] != resultat["reconstruction"]:
        raise ValueError("Composants différents")
    arm = q / "arm"
    cpu = (1, 2, 4, 8)
    resultat["arm"] = {
        "prevol": lire(arm / "gic-prevol.json"),
        "retrait": lire(arm / "arm-retrait.json"),
        "smp": {n: lire(arm / f"arm-smp-{n}/resultat.json") for n in cpu},
        "magasins": {n: lire(arm / f"arm-{n}-controle.json") for n in cpu},
    }
    dossier.mkdir(parents=True, exist_ok=True)
    acteurs = lire(banc / "acteurs/resultat.json")
    pilotes = {nom: sha256((q / "diagnostic/paquets" / (nom + ".elf")).read_bytes()).hexdigest()
               for nom in ("alx", "e1000e")}
    if acteurs["pilotes"] != pilotes or not acteurs["retrait"]:
        raise ValueError("Identité des pilotes ou retrait de la copie 5M")
    with (dossier / "acteurs.json").open("x") as f:
        json.dump(acteurs, f, indent=2, sort_keys=True)
        f.write("\n")
    with ZipFile(dossier / "traces.zip", "x") as z:
        optiques = [("qr", "optique"), ("qr_fragment", "optique_fragment")]
        if "qr_haut" in resultat["cas"]:
            optiques.append(("qr_haut", "optique_haut"))
        if "qr_brut" in resultat["cas"]:
            optiques.append(("qr_brut", "optique_brut"))
        for cas, cle in optiques:
            brut = (q / (cas + ".bin")).read_bytes()
            pages = q / f"pages-{cas}.txt"
            membre(z, pages.name, pages.read_bytes())
            resultat[cle] = dict(pages=len(pages.read_bytes().splitlines()),
                                  octets=len(brut), sha256=sha256(brut).hexdigest())
        for cas in resultat["cas"]:
            if cas == "ancien_fragment":
                continue
            src = run / cas
            membre(z, cas + ".log", (src / "transactions.log").read_bytes())
            for carte in ("intel", "inconnu"):
                nom = f"{carte}.pcap"
                membre(z, cas + "/" + nom, (src / nom).read_bytes())
            subprocess.run(["magick", src / "photo.ppm", "-strip", dossier / (cas + ".png")], check=True)
        for journal in sorted((q / "hotes").glob("*.log")):
            if "-build" not in journal.name:
                membre(z, "hotes/" + journal.name, journal.read_bytes())
        for journal in sorted((banc / "tcp").glob("*.log")):
            if journal.name.startswith(("tests-", "sdk-", "rpc-")):
                # Résultats portables, sans chemins absolus de compilation.
                lignes = [s for s in journal.read_text().splitlines()
                          if s.startswith(("test ", "running "))]
                if lignes:
                    membre(z, "tcp/" + journal.name, ("\n".join(lignes)+"\n").encode())
    with (dossier / "qualification.json").open("x") as f:
        json.dump(resultat, f, indent=2, sort_keys=True)
        f.write("\n")
    verifier_ecrans(dossier, police)
    sortie = dossier / "ethernet.zip"
    if passif_seul:
        if sortie.exists():
            raise ValueError("Capture active résiduelle")
        return
    creer(sortie, banc)
    relire(sortie)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for nom in ("passif", "actif", "destination", "police"):
        p.add_argument(nom, type=Path)
    p.add_argument("--passif-seul", action="store_true", help="Signaler explicitement la campagne active manquante")
    a = p.parse_args()
    archiver(a.passif, a.actif, a.destination, a.police, passif_seul=a.passif_seul)
