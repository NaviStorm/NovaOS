#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Checked build entry points. No guest launch or device activation."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

# Make calls ../components from novaOS. Normalize ".." lexically but still
# reject links, including a linked directory traversed before "..".
ENTRY = Path(os.path.abspath(__file__))
if ENTRY != Path(__file__).resolve(strict=True) or ENTRY != ENTRY.resolve(strict=True):
    raise SystemExit("linked recipe entry")
ROOT = ENTRY.parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc

OS = ROOT / "novaOS"
PROFILES = {
    "arm": ("aarch64-unknown-none-softfloat", "net-arm-lab,net-auto-lab"),
    "q35": ("x86_64-unknown-none", "net-q35-lab,net-auto-lab"),
    "pci": ("x86_64-unknown-none", "vtd-natif-q35"),
}


def prepare(folder, name):
    nc.require(ROOT.resolve(strict=True) == ROOT and nc.HERE == ROOT / "components", "assembly root")
    nc.verify(nc.HERE)
    out = OS / "build" / folder / name
    nc.require(out.resolve() == out and not os.path.lexists(out), "use a fresh local build directory")
    nc.require(shutil.disk_usage(ROOT).free >= 40 << 30, "disk reserve and build margin")
    out.mkdir(parents=True)
    env = dict(nc.ENV, RUSTUP_TOOLCHAIN="stable", RUSTUP_AUTO_INSTALL="0",
               CARGO_NET_OFFLINE="true", CARGO_INCREMENTAL="0", PYTHONDONTWRITEBYTECODE="1")
    env["RUSTC"] = sp.check_output(["rustup", "which", "--toolchain", "stable", "rustc"],
                                   env=env, text=True).strip()
    return out, env


def profile(name):
    target, features = PROFILES[name]
    out, env = prepare("net-proof", name)
    env["CARGO_TARGET_DIR"] = str(out)
    for key in ("NOVAOS_ETH3_CASE", "NOVAOS_TCP_ENTROPY", "NOVAOS_ETH3B_DETAIL"):
        env.pop(key, None)
    if name != "pci":
        env["NOVAOS_ETH3_CASE"] = "auto-shell"
    if name == "arm":
        env["NOVAOS_TCP_ENTROPY"] = "qemu-max-rndr"
    sp.run(["rustup", "run", "stable", "cargo", "build", "--release", "--locked", "--offline",
            "--features", features, "--target", target], cwd=OS, env=env, check=True)


def host(arch):
    out, env = prepare("net-host", arch)
    src = OS / "tests/ethernet_v1"
    nc.require(not sys.flags.optimize and not env.get("PYTHONOPTIMIZE"), "enable corpus assertions")
    sp.run([sys.executable, "-B", "vecteurs.py"], cwd=src, env=env, check=True)
    for name in ("lib", "ipv4", "socle", "udp_tests", "tcp_tests", "config_tests", "auto_tests"):
        cfg = ["--cfg", "ethernet_config", "--cfg", "ethernet_auto"] if name == "auto_tests" else []
        sp.run([env["RUSTC"], "--edition=2024", "-Copt-level=2", "--target", arch + "-apple-darwin",
                "--test", *cfg, src / (name + ".rs"), "-o", out / name], cwd=src, env=env, check=True)
        sp.run([out / name, "--test-threads=1"], cwd=src, env=env, check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("profile").add_argument("name", choices=PROFILES)
    sub.add_parser("host").add_argument("name", choices=("aarch64", "x86_64"))
    args = cli.parse_args()
    try:
        (profile if args.action == "profile" else host)(args.name)
    except (OSError, KeyError, TypeError, ValueError, sp.CalledProcessError) as error:
        cli.error(str(error))
