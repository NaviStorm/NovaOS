"""Relecture QMP indépendante du relevé PCI passif, sur la copie inactive 5M."""

import argparse
from pathlib import Path
import re
import regression
from sonde import _register, devices
from support_a8 import require


def observer(q, debut, lignes):
    (ecam,) = debut["ecam"]
    (eth,) = [
        p
        for p in devices(q.call("query-pci"))
        if (p["id"]["vendor"], p["id"]["device"]) == (0x8086, 0x10D3)
    ]
    base = eth["bus"] << 20 | eth["slot"] << 15 | eth["function"] << 12

    def lire(off, taille):
        return _register(q, ecam, base + off, taille)

    commande = lire(4, 2)
    bar = lire(16, 4)
    pos = lire(0x34, 1) if lire(6, 2) & 16 else 0
    vus, caps = set(), {}
    while pos:
        require(
            pos not in vus and 0x40 <= pos <= 0xFC and pos % 4 == 0, "Liste PCI du pair"
        )
        vus.add(pos)
        ident = lire(pos, 1)
        if ident in (5, 17):
            require(ident not in caps, "Capacité dupliquée")
            caps[ident] = lire(pos + 2, 2)
        pos = lire(pos + 1, 1)
    (nic_ligne,) = [i for i, l in enumerate(lignes) if "8086:10d3 e1000e 82574L" in l]
    attendu = (
        f"A8 PCI BME {(commande>>2)&1} BAR0 attr {0x80 | (bar & 15):02x} | "
        f"MSI {int(5 in caps)}/{caps.get(5,0)&1} MSI-X {int(17 in caps)}/{caps.get(17,0)>>15}"
    )
    require(
        lignes[nic_ligne + 1] == attendu,
        "Le relevé EFI diffère de la configuration PCI émulée",
    )
    ((base_unite, registres),) = debut["unites"].items()
    require(
        "A8 DMAR declarations : DRHD 1 | RMRR 0 | autres 0" in lignes, "Comptage DMAR"
    )
    prefixe = f"A8 DRHD {int(base_unite,16):x} "
    (ligne,) = [l for l in lignes if l.startswith(prefixe)]
    if "registres non etablis" not in ligne:
        require(
            ligne
            == prefixe
            + f"v{registres['ver']:x} TES {registres['gsts']>>31} IRES {(registres['gsts']>>25)&1}"
            and f"A8 CAP {registres['cap']:016x} ECAP {registres['ecap']:016x}"
            in lignes,
            "Registres VT-d différents",
        )
    rid = eth["bus"] << 8 | eth["slot"] << 3 | eth["function"]
    require(
        f"A8 RID {rid:04x} DRHD {int(base_unite,16):x} RMRR 0 USB partage 1" in lignes,
        "Association de l'Ethernet et de l'USB au remappeur",
    )
    return dict(
        pci=attendu,
        capacites=caps,
        bar0=bar,
        commande=commande,
        drhd=base_unite,
        registres_qmp=registres,
        observation_noyau=ligne,
        barres_qmp=eth["regions"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("racine", type=Path)
    p.add_argument("action", choices=("preparer", "mesurer", "retirer"))
    p.add_argument("empreinte")
    p.add_argument(
        "cas",
        nargs="?",
        choices=("mono", "duo", "quad", "discontinu", "nouveau-irq0", "efi-inactif"),
    )
    p.add_argument("--essai", help="Nom unique du résultat sur la même banque")
    a = p.parse_args()
    root = a.racine.resolve(strict=True)
    require(
        re.fullmatch(r"[a-f0-9]{64}", a.empreinte)
        and regression.verifier(root / "final.img", root / "final/stage")
        == a.empreinte,
        "Candidat exact",
    )
    if a.action == "preparer":
        regression.preparer(root, "inactif", image_inactive=a.empreinte)
    elif a.action == "mesurer" and a.cas:
        regression.mesurer(
            root,
            a.cas,
            a.essai or a.cas,
            image_inactive=a.empreinte,
            observation=observer,
        )
    elif a.action == "retirer" and a.cas:
        regression.retirer(root, "inactif", a.essai or a.cas)
    else:
        p.error("préciser le cas d'essai")
