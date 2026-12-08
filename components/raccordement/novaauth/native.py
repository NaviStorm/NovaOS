#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise the three independent Cargo roots and their catalogue consumer via run."""
import argparse
import json
import os
from pathlib import Path
import subprocess as sp
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rebuild import AUTH, CATS, check, digest


def main(root, arch):
    check(root.is_absolute() and root.resolve(strict=True) == root, "physical path")
    gate = [sys.executable, "-B", root / "components/novacoreutils.py"]
    sp.run([*gate, "check"], cwd=root, check=True, stdout=sp.DEVNULL)
    os.umask(0o077)
    work = root / "novaOS/build/auth08"
    tmp = work / "tmp" / arch / "native"
    check(tmp.resolve() == tmp, "output")
    tmp.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k in
           ("HOME", "PATH", "USER", "LOGNAME", "LANG", "CARGO_HOME", "RUSTUP_HOME")}
    env.update(TMPDIR=str(tmp) + "/", NOVAOS_TMPDIR=str(tmp), PYTHONDONTWRITEBYTECODE="1",
               CARGO_NET_OFFLINE="true", CARGO_INCREMENTAL="0", CARGO_BUILD_JOBS="6",
               RUSTUP_TOOLCHAIN="stable", RUSTUP_AUTO_INSTALL="0", LC_ALL="C", TZ="UTC")
    rustc, rustdoc, cargo = [sp.check_output(["rustup", "which", t], text=True, env=env).strip()
                             for t in ("rustc", "rustdoc", "cargo")]
    env.update(RUSTC=rustc, RUSTDOC=rustdoc)
    triple = arch + "-unknown-none" + ("-softfloat" if arch == "aarch64" else "")
    flags = ('-C relocation-model=static --cfg sha2_backend="soft" --cfg sha2_force_soft '
             '--cfg chacha20_backend="soft" --cfg poly1305_backend="soft" '
             '--cfg curve25519_dalek_backend="serial"')
    if arch == "x86_64":
        flags += " -C no-redzone=yes"
    legacy = " --cfg chacha20_force_soft --cfg poly1305_force_soft --cfg aes_force_soft --cfg polyval_force_soft"
    records = {}
    for label, path, extra in (("registry-lib", AUTH + "/Cargo.toml", ["--features", "recuperation-lab"]),
                               ("session-lib", AUTH + "/service/Cargo.toml", []),
                               ("recovery-lib", AUTH + "/recuperation/Cargo.toml", []),
                               ("catalogue-lib", CATS, [])):
        env["RUSTFLAGS"] = flags + (legacy if label == "recovery-lib" else "")
        cmd = [cargo, "build", "--release", "--offline", "--locked", "--message-format=json",
               "--target", triple, "--target-dir", str(work / "target"), "--manifest-path", str(root / path),
               "--lib", *extra]
        # run starts at the assembly root. Match the baseline Cargo configuration lookup.
        lines = sp.check_output([*gate, "run", "--", "/bin/sh", "-ec", 'cd novaOS && exec "$@"', "cargo",
                                 *cmd], cwd=root, env=env, text=True)
        products = {}
        for line in lines.splitlines():
            if line.startswith('{"reason":'):
                event = json.loads(line)
                if event["reason"] == "compiler-artifact" and event["package_id"].startswith("path+"):
                    for p in map(Path, event["filenames"]):
                        if p.suffix not in (".d", ".rmeta") and p.is_file():
                            products[p.relative_to(root).as_posix()] = digest(p)
        check(products, label)
        records[label] = dict(products=products, rustflags=env["RUSTFLAGS"],
                              command=[x.replace(str(root), "$ROOT").replace(str(Path.home()), "$HOME") for x in cmd])
    sp.run([*gate, "check"], cwd=root, check=True, stdout=sp.DEVNULL)
    print(json.dumps(records, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("arch", choices=("aarch64", "x86_64"))
    args = cli.parse_args()
    main(args.root, args.arch)
