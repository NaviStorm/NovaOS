"""Relecture sans VM ni magasin UEFI des preuves de la régression physique."""

import argparse
import hashlib
import json
import tarfile
from pathlib import Path

from pixels_regression import comparer
from support_a8 import require


def relire(archive, police):
    with tarfile.open(archive, "r:gz") as t:

        def brut(nom):
            return t.extractfile(nom).read()

        def objet(nom):
            return json.loads(brut(nom))

        ancien = objet("q35/ancien-irq0/resultat.json")
        prefixe = brut("contre-exemples/avant-retablissement-irq0.log")
        require(
            b"PROC pid=1 " in prefixe
            and b"A8 VT-d " in prefixe
            and b"A8 PCI " not in prefixe,
            "Fenêtre du blocage",
        )
        for p in ancien["avant_retablissement"]:
            require(
                p["journal"] == hashlib.sha256(prefixe).hexdigest()
                and p["progres"] == [2, 1, 1, 0, 0]
                and any(
                    "RIP=ffffffff8001e7cd" in s and "HLT=1" in s for s in p["cpu0"]
                ),
                "BSP historique en attente",
            )
        require(
            ancien["imr_initial"] == ancien["imr_terminal"] == 254
            and ancien["imr_au_gestionnaire"] == 255,
            "Rétablissement IRQ0",
        )
        pixels = 0
        for cas, n in (
            ("ancien-irq0", 8),
            ("nouveau-irq0", 8),
            ("mono", 1),
            ("duo", 2),
            ("quad", 4),
            ("discontinu", 6),
            ("actif", 8),
            ("efi-actif", 1),
            ("efi-inactif", 1),
        ):
            dossier = "q35/" + cas + "/"
            essai = objet(dossier + "resultat.json")
            controle = objet(dossier + "controle.json")["banque"]
            require(
                controle["avant"]["bases"] == controle["apres"]["bases"],
                "Bases UEFI de " + cas,
            )
            image = comparer(brut(dossier + "ecran.ppm"), essai["journal"], police)
            require(
                image == objet(dossier + "pixels.json"),
                "Relecture des pixels de " + cas,
            )
            if cas == "ancien-irq0":
                require(image["divergents"] > 0, "Contre-exemple vidéo")
                continue
            require(
                image["divergents"] == 0
                and "A8 VT-d : unite candidate partagee avec le stockage"
                in essai["journal"],
                "Rapport PCI ou vidéo de " + cas,
            )
            pixels += image["pixels"]
            if cas.startswith("efi-"):
                snapshots = essai["sata"]
                require(
                    all(
                        snapshots[k] == snapshots["efi"]
                        for k in ("exit_boot_services", "noyau", "pilote", "arret")
                    ),
                    "Delta SATA",
                )
                require(
                    essai["gestionnaire"]["cpl"] == essai["pilote"]["cpl"] == 3
                    and essai["halt"]
                    and essai["pages_noyau"]["wp"]
                    and essai["pages_noyau"]["nxe"]
                    and essai["surveillance_set_variable"]["appels"] == 0,
                    "Parcours EFI",
                )
                require(
                    any(f["classe_revision"] >> 24 == 1 for f in essai["pci"].values()),
                    "Contrôleur de stockage indépendant",
                )
            else:
                require(
                    essai["cpl"] == 3
                    and len(essai["cpu_hlt"]) == n
                    and all(essai["cpu_hlt"])
                    and essai["progression_au_gestionnaire"][1:3] == [(1 << n) - 1] * 2
                    and essai["calibrage"][3:5] == [5, 0]
                    and essai["calibrage"][15] >= 2
                    and essai["sata_entree_tache"] == essai["sata_arret"],
                    "SMP de " + cas,
                )
                if cas == "nouveau-irq0":
                    require(
                        essai["imr_au_gestionnaire"] == essai["imr_terminal"] == 255,
                        "IRQ0 masquée",
                    )
            require(
                all(
                    len(brut(dossier + n + ".pcap")) == 24 for n in ("intel", "inconnu")
                ),
                "Trame Ethernet",
            )
        for n in (1, 2, 4, 8):
            dossier = f"armvirt/arm-smp-{n}/"
            j = objet(dossier + "resultat.json")
            c = objet(dossier + "controle.json")
            require(
                j["rendezvous"] == (1 << n) - 1
                and len(j["lignes"]) == n
                and all(int(row[2]) >= 4 for row in j["lignes"])
                and c["avant"]["bases"]
                == c["apres"]["bases"]
                == dict.fromkeys(("PK", "KEK", "db", "dbx"), "absente"),
                f"SMP ou magasin ArmVirt {n}",
            )
        for profil in (
            "q35-actif",
            "q35-inactif",
            "q35-actif-intermediaire",
            "armvirt",
            "armvirt-gic-incompatible",
        ):
            j = objet("retrait/" + profil + ".json")
            require(
                j.get("supprime") or j.get("copie_supprimee"), "Retrait de " + profil
            )
        return pixels


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("police", type=Path)
    args = p.parse_args()
    print(
        f"{relire(args.archive, args.police)} pixels concordants sur les huit essais corrigés"
    )
