"""Observation indépendante d'un démarrage de l'image commune sur Q35."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from contexte_temp import repertoire

NOVA = Path(__file__).resolve().parents[2]
BASE = NOVA / "boot/diagnostic-5w"
sys.path.insert(0, str(BASE))
spec = importlib.util.spec_from_file_location("banc_standard", BASE / "banc.py")
banc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(banc)


def lancer(media, out, deux_familles=False):
    info = json.loads((media / "image.json").read_text())
    img = media / "novaos-ethernet-x86_64.img"
    with img.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == info["sha256"]
    qemu = (
        Path(subprocess.check_output(["brew", "--prefix", "qemu"], text=True).strip())
        / "share/qemu"
    )
    args = (qemu / "edk2-x86_64-secure-code.fd", qemu / "edk2-i386-vars.fd", img, True)
    rapport = {}
    out = repertoire(out, neuf=True)
    with banc.qualification(
        NOVA.parent.parent / "OS-worktrees", rapport, action="Image Ethernet PCI"
    ):
        opts = {"autre_famille_ethernet": deux_familles}
        positions = banc.essai(out / "calibration", *args, **opts)
        row = banc.essai(out / "verification", *args, bornes_prevues=positions, **opts)
    lignes = row["journal"]
    for texte in (
        "Secure Boot inactif",
        "Ethernet 8086:10d3",
        "e1000e 82574L ELF verifie, laboratoire",
        "activation refusee",
        "Inventaire termine",
    ):
        if not any(texte in s for s in lignes):
            raise ValueError(f"Témoin absent : {texte}")
    supplement = {}
    if deux_familles:
        cartes = [s for s in lignes if s.startswith("Ethernet ")]
        if len(cartes) != 2 or not any(
            re.fullmatch(
                r"Ethernet 8086:100e rev [0-9a-f]{2} \| profil inconnu \| activation refusee",
                s,
            )
            for s in cartes
        ):
            raise ValueError("Refus distinct du 82540EM non démontré")
        for essai in ("calibration", "verification"):
            pcap = (out / essai / "hors-famille.pcap").read_bytes()
            if (
                len(pcap) != 24
                or struct.unpack("<IHHIIII", pcap)[:3] != (0xA1B2C3D4, 2, 4)
                or struct.unpack_from("<I", pcap, 20)[0] != 1
            ):
                raise ValueError(
                    "Capture non vide ou invalide sur la carte hors famille"
                )
        supplement = {"cartes": cartes, "trames_hors_famille": 0}
    (out / "live.json").write_text(
        json.dumps(
            dict(
                image=info["sha256"],
                qemu=subprocess.check_output(
                    ["qemu-system-x86_64", "--version"], text=True
                ).splitlines()[0],
                trace=row["trace"],
                avant=row["entree"]["interne"],
                apres=row["fin"]["interne"],
                disque_intact=row["disque_intact"],
                arret=row["arret_cpu"],
                diagnostic=[
                    s for s in lignes if "Ethernet " in s or "Inventaire termine" in s
                ],
                **supplement,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("media", type=Path)
    p.add_argument("sortie", type=Path)
    p.add_argument("--deux-familles", action="store_true")
    a = p.parse_args()
    lancer(a.media.resolve(), a.sortie.resolve(), a.deux_familles)
