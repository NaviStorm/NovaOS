"""Qualifier le même moteur Rust natif sous Darwin ARM64 et x86_64 Rosetta."""

import argparse
import os
from pathlib import Path
from contexte_temp import repertoire
import subprocess
from construire import NOVA, SRC


def compiler(out, media):
    rustc = subprocess.check_output(
        ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
    ).strip()
    for arch in ("aarch64", "x86_64"):
        target = arch + "-apple-darwin"
        dest = out / arch
        dest.mkdir(parents=True, exist_ok=False)
        rust = [
            rustc,
            "--edition=2024",
            "--target",
            target,
            "-Coverflow-checks=yes",
            "-O",
        ]
        libs = []
        for name, src in (
            ("ethernet_v1", NOVA / "tests/ethernet_v1/lib.rs"),
            ("ethernet_pci", SRC / "lib.rs"),
        ):
            lib = dest / f"lib{name}.rlib"
            subprocess.run(
                [
                    *rust,
                    "--crate-name",
                    name,
                    "--crate-type=rlib",
                    *libs,
                    src,
                    "-o",
                    lib,
                ],
                check=True,
            )
            libs.extend(["--extern", f"{name}={lib}"])
        exe = dest / "validation"
        subprocess.run(
            [
                *rust,
                "-L",
                dest,
                *libs,
                "--test",
                Path(__file__).with_name("validation.rs"),
                "-o",
                exe,
            ],
            check=True,
        )
        cmd = [
            "/usr/bin/arch",
            "-arm64" if arch == "aarch64" else "-x86_64",
            exe,
            "--test-threads=1",
        ]
        res = subprocess.run(cmd, text=True, capture_output=True)
        (dest / "validation.txt").write_text(res.stdout + res.stderr)
        print(target, res.stdout, flush=True)
        res.check_returncode()

        if media is not None:
            runner = "CARGO_TARGET_" + target.upper().replace("-", "_") + "_RUNNER"
            env = {
                **os.environ,
                "RUSTC": rustc,
                "NOVA_PAQUETS_ETHERNET": str(media),
                runner: "/usr/bin/arch " + cmd[1],
            }
            args = [
                "rustup",
                "run",
                "stable",
                "cargo",
                "test",
                "--offline",
                "--locked",
                "--release",
                "--features",
                "ethernet-pci",
                "--target",
                target,
                "--target-dir",
                out / "catalogue",
                "--manifest-path",
                NOVA / "boot/diagnostic-5w/Cargo.toml",
            ]
            res = subprocess.run(args, env=env, stdout=subprocess.PIPE, text=True)
            (dest / "catalogue.txt").write_text(res.stdout)
            res.check_returncode()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    p.add_argument(
        "--media", type=Path, help="Paquets construits pour le catalogue EFI"
    )
    a = p.parse_args()
    compiler(
        repertoire(a.sortie, neuf=True),
        a.media.resolve(strict=True) if a.media else None,
    )
