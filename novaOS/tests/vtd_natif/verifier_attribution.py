# SPDX-License-Identifier: MIT
"""Contrôles additionnels du lot natif, sans démarrer de VM."""
import argparse
import json
from pathlib import Path
import re
from zipfile import ZipFile

from preuves_lot_ethernet import relire
from qualifier import exiger, trames
from suite_ip import verifier_echange


def verifier(dossier):
    q = json.loads((dossier / "qualification.json").read_bytes())
    for nom, cas in q["cas"].items():
        if nom != "ancien_fragment":
            exiger("A8 ECAM natif 9 fonctions | ponts 0 MSI 2 MSI-X 3" in cas["serie"]
                   and "A8 Premier obstacle | decodeur VT-d independant absent" in cas["serie"],
                   "Inventaire ECAM ou refus Q35")
    a = json.loads((dossier / "acteurs.json").read_bytes())
    exiger(a["avant"]["fichier"] == q["original"] and a["retrait"] and
           a["avant"]["bases"] == a["apres"]["bases"] == q["banques"]["standard"]["avant"]["bases"],
           "Continuité 5M du modèle")
    for instant in ("avant", "apres"):
        exiger(all({"certdb":"04000000", "VendorKeysNv":"01"}.get(k)==v
                   for k,v in a[instant]["exceptions"].items()), "Variables de confiance")
    journal = "\n".join(a["journal"])
    succes = re.findall(r"valide profil=([123]) boite=(true|false) trames=288 restitution_CPU=OK", journal)
    refus = re.findall(r"refus profil=\d faute=(\d+) racines_fermees=6 derives_inutilisables=6 restitution_CPU=OK", journal)
    exiger(sorted(succes)==[(p,b) for p in "123" for b in ("false","true")]
           and sorted(map(int, refus))==list(range(1,9)), "Résultats des acteurs")
    chemin = dossier / "ethernet.zip"
    relire(chemin)
    with ZipFile(chemin) as z:
        frames = trames(z.read("suite/ethernet.pcap"))
    # Corrompre séparément chaque réponse, en conservant longueur et ordre.
    for i in range(1,len(frames),2):
        faux = frames.copy()
        faux[i] = faux[i][:-1] + bytes([faux[i][-1]^1])
        try:
            verifier_echange(faux)
        except ValueError:
            continue
        raise ValueError(f"Réponse altérée acceptée au tour {i//2}")
    print("ECAM, refus Q35, modèle Ring 3 et rejet de chaque réponse modifiée vérifiés.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dossier", type=Path)
    verifier(p.parse_args().dossier)
