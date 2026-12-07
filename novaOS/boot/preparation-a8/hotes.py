"""Rejoue le courtier natif et ses entrées VT-d Q35 archivées sur Darwin ARM64 et Rosetta."""

import argparse
import hashlib
import json
import subprocess
import sys
import tarfile
import struct
import zipfile
from pathlib import Path

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "tests/ethernet_pci"))
from contexte_temp import repertoire


def captures_irq(out):
    archive = NOVA / "docs/validation/nsh-novafs-6f1/qualification-6f1.zip"
    if (
        hashlib.sha256(archive.read_bytes()).hexdigest()
        != "f0907bf1a3959c12a89215a9a6b3493eb2b1884c83a02084d780e8268ee192c4"
    ):
        raise ValueError("Origine des captures IRQ")
    destination = out / "interruptions.bin"
    with zipfile.ZipFile(archive) as z, destination.open("xb") as f:
        for ordre in ("disk", "hid"):
            campagnes = json.loads(z.read(f"q35-irq-{ordre}-first-4096.json"))
            (cas,) = (
                c
                for c in campagnes
                if c.get("reboot") is False and c["case"] == ordre + "-first"
            )
            for etat in (
                cas["pre"],
                cas["mounted"],
                cas["independent"]["peer"],
                cas["end"],
            ):
                regs = etat["registers"]
                if etat["irte"] != etat["nonzero_qwords"][8]:
                    raise ValueError("Deux vues historiques des IRTE différentes")
                # La banque possédée du profil 6F.1 réserve sa page 8 à l'IRTA.
                f.write(
                    struct.pack(
                        "<IQQBB",
                        regs["0x1c"],
                        regs["0xb8"],
                        etat["root"] + 8 * 4096,
                        etat["hid_rid"],
                        etat["disk_rid"],
                    )
                )
                page = bytearray(256)
                for index, valeur in etat["irte"].items():
                    struct.pack_into("<Q", page, 8 * int(index), valeur)
                f.write(page)
    return destination


def controler(out):
    archive = NOVA / "docs/validation/diagnostic-uefi-5k/observations.tar.gz"
    if (
        hashlib.sha256(archive.read_bytes()).hexdigest()
        != "d165acb2131360e4bf2bc683bd0b41f791c44f15db49b627b4451e1ef980b785"
    ):
        raise ValueError("Origine des captures VT-d")
    with tarfile.open(archive) as tf:

        def lire(n):
            return tf.extractfile("nominal/" + n).read()

        row = json.loads(lire("resultat.json"))
        (r,) = json.loads(lire("registres.json"))["avant"]["unites"].values()
        data = lire("avant.bin")
    dump = out / "tables.bin"
    dump.write_bytes(data)
    irq = captures_irq(out)
    ctx = row["domaines"]
    liens = ",".join(f"{rid}:{d['did']}" for rid, d in ctx.items())
    feuilles = ",".join(
        f"{d['did']}:{m['iova']}:{m['cadre']}:{m['droits']}"
        for d in ctx.values()
        for m in d["mappings"]
    )
    rust = subprocess.check_output(
        ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
    ).strip()
    for arch, flag in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        results = []
        for role, src, options, args in (
            ("interruptions", Path(__file__).with_name("relecture_irq.rs"), [], [irq]),
            (
                "remise",
                Path(__file__).with_name("remise_tests.rs"),
                ["--test"],
                ["--test-threads=1"],
            ),
            (
                "domaine",
                NOVA / "kernel/src/hardware/physical_dma.rs",
                ["--test"],
                ["--test-threads=1"],
            ),
            (
                "capture",
                Path(__file__).with_name("relecture_vtd.rs"),
                [],
                [
                    dump,
                    r["rtaddr"],
                    r["ver"],
                    r["cap"],
                    r["gsts"],
                    len(data),
                    liens,
                    feuilles,
                ],
            ),
        ):
            exe = out / (arch + "-" + role)
            subprocess.run(
                [
                    rust,
                    "--edition=2024",
                    "--target",
                    arch + "-apple-darwin",
                    "-C",
                    "overflow-checks=yes",
                    *options,
                    src,
                    "-o",
                    exe,
                ],
                check=True,
            )
            result = subprocess.check_output(
                ["/usr/bin/arch", flag, exe, *map(str, args)], text=True
            )
            results.append(result.strip())
        (out / (arch + ".txt")).write_text("\n".join(results) + "\n")
    subprocess.run(
        [sys.executable, "-B", NOVA / "tests/ethernet_pci/vtd_collectes/qualifier.py",
         out / "rejeu-public"],
        check=True,
    )
    print("Deux architectures hôtes, relecture des trois domaines Q35 et des deux fixtures matérielles")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    controler(repertoire(p.parse_args().sortie, neuf=True))
