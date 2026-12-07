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


def verifier_passif(dossier):
    q = json.loads((dossier / "qualification.json").read_bytes())
    for nom, cas in q["cas"].items():
        if nom != "ancien_fragment":
            exiger(any(s in ("A8 ECAM natif 9 fonctions | ponts 0 MSI 2 MSI-X 3",
                             "A8 ECAM natif 9 fonctions | ponts 0 MSI 2 MSI-X 3 | slots simples 6")
                       for s in cas["serie"])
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


def verifier(dossier):
    verifier_passif(dossier)
    chemin = dossier / "ethernet.zip"
    relire(chemin)
    with ZipFile(chemin) as z:
        frames = trames(z.read("suite/ethernet.pcap"))
        o=json.loads(z.read("suite/controle.json"))["ovmf"]
    if "liaison" in o:
        from liaison_pci import PEER, verifier_echange as relire_asynchrone
        # Vérifier chaque altération contre le journal de liaison. Vérifier
        # aussi une substitution cohérente sur les deux témoins par le codec.
        reponses=[i for i,f in enumerate(frames) if f[6:12]==PEER]
        for i in reponses:
            faux=frames.copy()
            faux[i]=faux[i][:-1]+bytes([faux[i][-1]^1])
            try:
                relire_asynchrone(faux,o)
            except ValueError:
                continue
            raise ValueError(f"Réponse altérée acceptée {i}")
        faux=o["pair"].copy()
        j=next(i for i,h in enumerate(faux) if bytes.fromhex(h)[6:12]==PEER)
        faux[j]=faux[j][:-2]+f"{int(faux[j][-2:],16)^1:02x}"
        try:
            relire_asynchrone(list(map(bytes.fromhex,faux)),dict(o,pair=faux))
        except ValueError:
            print(len(reponses),"réponses altérées refusées et substitution croisée refusée")
            return
        raise ValueError("Substitution sur les deux témoins acceptée")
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
