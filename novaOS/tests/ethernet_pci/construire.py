"""Construit les acteurs Ring 3, leurs paquets de laboratoire et l'image commune en fichier ordinaire."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

NOVA = Path(__file__).resolve().parents[2]
SRC = NOVA / "user/ethernet-pci"
sys.path[:0] = [
    str(NOVA / x)
    for x in ("user/novaauth/service", "user/gestionnaire-4d", "boot/diagnostic-5o")
]
from paquet_lab import build
from preparer import signature
from image5o import creer, lecteur, verifier


def empreinte(b):
    return hashlib.sha256(b).hexdigest()


def compile(out, octets, *, identification=False, paquets_seuls=False):
    build_root = (NOVA.parent.parent / "OS-build").resolve(strict=True)
    if build_root not in out.parents or shutil.disk_usage(build_root).free < (32 << 30):
        raise ValueError("Répertoire neuf sous OS-build et réserve disque requis")
    out.mkdir(parents=True, exist_ok=False)
    rustc = subprocess.check_output(
        ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
    ).strip()
    env = {
        **os.environ,
        "RUSTC": rustc,
        "TMPDIR": str(out),
        "NOVA_PAQUETS_ETHERNET": str(out),
    }
    opts = [
        "--remap-path-prefix",
        f"{NOVA.parent}=/nova",
        "--remap-path-prefix",
        f"{out}=/build",
    ]
    rust = [
        rustc,
        "--edition=2024",
        "--target=x86_64-unknown-none",
        "-Cpanic=abort",
        "-Copt-level=s",
        "-Coverflow-checks=yes",
        "-Crelocation-model=static",
        "-Ccodegen-units=1",
        "-Cno-redzone=yes",
        *opts,
    ]

    def run(args):
        subprocess.run(args, cwd=NOVA.parent, env=env, check=True)

    libs = []
    for name, src in (
        ("ethernet_v1", NOVA / "tests/ethernet_v1/lib.rs"),
        ("ethernet_pci", SRC / "lib.rs"),
    ):
        dest = out / f"lib{name}.rlib"
        run([*rust, "--crate-name", name, "--crate-type=rlib", src, *libs, "-o", dest])
        libs.extend(["--extern", f"{name}={dest}"])
    hashes = {}
    with (SRC / "profils.csv").open() as f:
        profiles = list(csv.DictReader(f))
    for nom in ("alx", "e1000e"):
        matches = "".join(
            '[[match]]\nbus="pci"\n'
            + f'vendor=0x{r["vendor"]}\ndevice=0x{r["device"]}\nrevision=0x{r["revision"]}\n'
            + "class_base=2\nsubclass=0\n"
            for r in profiles
            if r["famille"] == nom
        )
        elf = out / f"{nom}.elf"
        run(
            [
                *rust,
                *(["--cfg", "identification_passive"] if identification else []),
                "--crate-name",
                nom,
                "--cfg",
                "famille_" + nom,
                "-Cstrip=symbols",
                "-Clink-arg=-zmax-page-size=4096",
                f"-Clink-arg=-T{NOVA}/user/gestionnaire-4d/acteur.ld",
                "-L",
                str(out),
                *libs,
                SRC / "acteur.rs",
                "-o",
                elf,
            ]
        )
        ident = hashlib.sha256(("org.novaos.lab." + nom).encode()).digest()[:16]
        h, pay = build(ident, 1, "x86_64", [("pilote", elf)])
        pkg = struct.pack("<I", len(h)) + h + signature(2, b"", bytes(h)) + pay
        man = (SRC / "pilote.toml.in").read_text()
        for key, val in dict(
            NOM=nom,
            ID=ident.hex(),
            ELF=empreinte(pay),
            PKG=empreinte(pkg),
            MATCHES=matches,
        ).items():
            man = man.replace(f"@{key}@", val)
        for ext, data in (
            ("pkg01", pkg),
            ("toml", man.encode()),
            ("sig", signature(1, b"NovaOS/driver-package/v1", man.encode())),
        ):
            (out / f"{nom}.{ext}").write_bytes(data)
        hashes[nom] = dict(elf=empreinte(pay), paquet=empreinte(pkg))
    if paquets_seuls:
        return hashes
    env["RUSTFLAGS"] = " ".join(
        opts
        + [
            "--remap-path-prefix",
            f"{Path.home()}/.cargo=/cargo",
            "--remap-path-prefix",
            f"{Path.home()}/.rustup=/rustup",
            "-C",
            "link-arg=/timestamp:0",
            "-C",
            "link-arg=/debug:none",
        ]
    )
    run(
        [
            "rustup",
            "run",
            "stable",
            "cargo",
            "build",
            "--offline",
            "--locked",
            "--release",
            "--target",
            "x86_64-unknown-uefi",
            "--features",
            "efi,ethernet-pci",
            "--target-dir",
            out / "cargo",
            "--manifest-path",
            NOVA / "boot/diagnostic-5w/Cargo.toml",
        ]
    )
    pe = (out / "cargo/x86_64-unknown-uefi/release/standard.efi").read_bytes()
    disk = out / "novaos-ethernet-x86_64.img"
    creer(disk, octets, pe)
    with lecteur(disk) as f:
        verifier(f, octets, pe)
        f.seek(0)
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    result = dict(octets=octets, sha256=sha, efi=empreinte(pe), pilotes=hashes)
    (out / "image.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    p.add_argument("--octets", type=int, default=68 << 20)
    a = p.parse_args()
    compile(a.sortie.resolve(), a.octets)
