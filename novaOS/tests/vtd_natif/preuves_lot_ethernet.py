# SPDX-License-Identifier: MIT
"""Archiver et relire le lot Ethernet intégré, hors VM. Aucun accès matériel."""
import argparse
import json
from pathlib import Path
from zipfile import Path as ZipPath, ZipFile

from archives import FICHIERS, membre, trace_publique
from archives_multi import chaine, verifier_banque
from multidomaines import verifier as verifier_domaines
from qualifier import exiger, verifier

PROFILS = ("icmp", "udp4", "msix", "multi-icmp", "multi-faute", "dmafaute",
           "irqinattendue", "piloteperdu", "sata", "nvme", "xhci")


ACTUELS = ("suite", *PROFILS)

def creer(sortie, racine):
    with ZipFile(sortie, "x") as archive:
        membre(archive, "ovmf.json", (racine / "retrait.json").read_bytes())
        for profil in (("prolonge",) if (racine/"prolonge").is_dir() else ())+ACTUELS:
            dossier = racine / profil.replace("-", "")
            if profil in ("suite","prolonge") and (dossier/"livraison.pcap").exists():
                membre(archive,profil+"/livraison.pcap",(dossier/"livraison.pcap").read_bytes())
            for nom in FICHIERS:
                data = (dossier / nom).read_bytes()
                if nom == "qemu.log":
                    data = trace_publique(data)
                membre(archive, f"{profil}/{nom}", data)
        for arch in ("aarch64", "x86_64"):
            for nom, source in (
                ("pilotes", racine / "pilotes" / arch / "validation.txt"),
                ("dmar", racine / "collectes" / arch / "resultat.txt"),
                ("services", racine / "services" / (arch + ".log")),
            ):
                membre(archive, f"hotes/{arch}-{nom}.txt", source.read_bytes())
            if (racine / "prolonge").is_dir():
                # Conserver uniquement les résultats portables de la suite TCP.
                lignes = (racine / "tcp" / f"tests-{arch}.log").read_text().splitlines()
                tests = [s for s in lignes if s.startswith(("test ", "running "))]
                membre(archive, f"hotes/{arch}-tcp.txt", ("\n".join(tests) + "\n").encode())
        membre(archive, "hotes/oracles.txt", (racine / "oracles.log").read_bytes())


def relire(sortie):
    with ZipFile(sortie) as archive:
        exiger(archive.testzip() is None, "CRC des preuves")
        recu = json.loads(archive.read("ovmf.json"))
        ouvertures = chaine(recu)
        profils = ACTUELS if "suite/controle.json" in archive.namelist() else PROFILS
        if "prolonge/controle.json" in archive.namelist(): profils=("prolonge",)+profils
        exiger(set(ouvertures) == {s.replace("-", "") for s in profils}, "Campagne OVMF")
        noyaux = set()
        for profil in profils:
            base = ZipPath(archive, profil + "/")
            d = json.loads((base / "controle.json").read_bytes())
            exiger(d["profil"] == ("suite" if profil=="prolonge" else profil), "Substitution de scénario")
            if profil in ("suite","prolonge"):
                exiger(("graine" in d["ovmf"].get("liaison",{}))==(profil=="prolonge"),"Profil de charge")
            noyaux.add(d["noyau"])
            verifier_banque(profil.replace("-", ""), d["ovmf"], recu, ouvertures)
            if profil.startswith("multi-"):
                verifier_domaines(base)
                print(profil, len(d["ovmf"]["pair"]), "trames")
            else:
                # Les deux charges partagent le même argument noyau « suite ».
                print(json.dumps(dict(verifier(base), profil=profil), sort_keys=True))
        exiger(len(noyaux) == 1, "Noyaux différents")
        print("SHA-256 ELF actif", noyaux.pop())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--depuis", type=Path)
    args = cli.parse_args()
    if args.depuis:
        creer(args.archive, args.depuis)
    relire(args.archive)
