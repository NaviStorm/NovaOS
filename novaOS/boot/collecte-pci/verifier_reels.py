"""Contrôle hors ligne des preuves Q35 de correction des descripteurs réels."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from relire import assembler, decoder, exiger


def verifier(archive):
    with ZipFile(archive) as z:
        exiger(z.testzip() is None, "Archive endommagée")
        def lire(nom):
            return json.loads(z.read(nom))
        for campagne in ("initial", "menu"):
            fin = lire(campagne + "/retrait.json")
            exiger(fin["copie_supprimee"] and fin["verrou_libere"] and fin["controles"] and
                   all(v["bases_verifiees"] for v in fin["controles"]), "Magasin ou verrou")
        ancien = z.read("menu/mmio-final-quad-longue/jalons.txt").splitlines()
        exiger(b"NVQR 22/32" in ancien and b"NVQR 23/32" not in ancien and
               any(b"refus=R05" in l for l in ancien), "Contre-exemple R05")
        chemin = "menu/mmio-final-quad-corrige/"
        pages = z.read("optique/pages.txt").decode("ascii").splitlines()
        brut = assembler(pages)
        exiger(len(set(pages)) == 32 and brut == z.read(chemin + "remise-pci.bin")
               and not decoder(brut)["budget_epuise"], "Pixels et remise PCI")
        long = lire(chemin + "resultat.json")
        exiger(long["cpu_hlt"] == [True]*4 and
               all(f"NVQR {i}/32".encode() in z.read(chemin+"jalons.txt").splitlines()
                   for i in range(1,33)), "Séquence ou arrêt incomplet")
        court = lire("menu/mmio-final-discontinu-corrige/resultat.json")
        exiger(court["apic"] == [0,1,2,4,5,6] and all(court["cpu_hlt"])
               and b"NVQR " not in z.read("menu/mmio-final-discontinu-corrige/jalons.txt"), "Mode par défaut")
        efi = lire("menu/mmio-final-efi-inactif-corrige/resultat.json")
        exiger(efi["halt"] and efi["surveillance_set_variable"]["appels"] == 0 and
               efi["sata"]["efi"] == efi["sata"]["arret"] and
               long["image"] == court["image"] == efi["image"], "Intégrité de la campagne")
        print(efi["image"], len(brut), hashlib.sha256(brut).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    verifier(cli.parse_args().archive)
