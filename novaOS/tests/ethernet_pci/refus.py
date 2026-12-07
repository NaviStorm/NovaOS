"""Refus des paquets signés altérés et du PE inconnu du magasin OVMF historique."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from contexte_temp import repertoire
from live import NOVA, banc

sys.path.insert(0, str(NOVA / "boot/diagnostic-5o"))
from image5o import creer

MAGASIN = NOVA / "docs/validation/diagnostic-uefi-5o/magasin-ovmf-test.fd.gz"
SOURCE = "0489d119f99ab2929228d82fdebccfe56e26b3ed700bf07b9bf65f479e6436b9"


def verifier(media, sortie):
    out = repertoire(sortie, neuf=True)
    data = MAGASIN.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE:
        raise ValueError("Magasin 5O différent de la référence")
    original = out / "variables-5o.fd"
    original.write_bytes(gzip.decompress(data))
    qemu = (
        Path(subprocess.check_output(["brew", "--prefix", "qemu"], text=True).strip())
        / "share/qemu"
    )
    fw = qemu / "edk2-x86_64-secure-code.fd"
    pe = (media / "cargo/x86_64-unknown-uefi/release/standard.efi").read_bytes()
    image = media / "novaos-ethernet-x86_64.img"
    info = json.loads((media / "image.json").read_text())
    if hashlib.sha256(pe).hexdigest() != info["efi"]:
        raise ValueError("PE différent du candidat")
    with image.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != info["sha256"]:
            raise ValueError("Image différente du candidat")
    result = {"efi": info["efi"], "image": info["sha256"], "magasin_5o_gz": SOURCE}
    with banc.qualification(
        NOVA.parent.parent / "OS-worktrees", result, action="Refus Ethernet PCI"
    ):
        result["refus_ovmf"] = banc.essai(
            out / "firmware", fw, original, image, True, refus_fw=True
        )
        for label, ext in (("alx", "sig"), ("e1000e", "pkg01")):
            needle = (media / f"{label}.{ext}").read_bytes()
            if pe.count(needle) != 1:
                raise ValueError("Élément embarqué non identifiable")
            modified = bytearray(pe)
            modified[pe.index(needle) + len(needle) - 1] ^= 1
            img = out / (label + ".img")
            creer(img, info["octets"], modified)
            params = fw, qemu / "edk2-i386-vars.fd", img, True
            pos = banc.essai(out / (label + "-calibration"), *params)
            row = banc.essai(out / label, *params, bornes_prevues=pos)
            log = row["journal"]
            if not any("REFUS 6" in s for s in log) or any(
                "Inventaire termine" in s or "ELF verifiees" in s for s in log
            ):
                raise ValueError("Refus cryptographique indémontré")
            result[label] = dict(
                element=ext,
                refus=6,
                disque_intact=row["disque_intact"],
                arret=row["arret_cpu"],
                trace=row["trace"],
                journal=log,
            )
    if MAGASIN.read_bytes() != data or original.read_bytes() != gzip.decompress(data):
        raise ValueError("Magasin historique modifié")
    (out / "refus.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("media", type=Path)
    p.add_argument("sortie", type=Path)
    a = p.parse_args()
    verifier(a.media.resolve(strict=True), a.sortie)
