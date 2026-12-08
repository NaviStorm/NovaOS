#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile through the current gate using 05A flags. No package writes or guest execution."""
import argparse
import json
import os
from pathlib import Path
import subprocess as sp
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import check, digest, evidence


def measure(repo, root, out):
    lock, old = evidence(repo)
    gate = [sys.executable, "-B", root / "components/novacoreutils.py", "run", "--"]
    env = dict(os.environ, RUSTUP_TOOLCHAIN="stable", CARGO_INCREMENTAL="0")
    for key in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER"):
        env.pop(key, None)

    def call(*args, **extra):
        sp.run([*gate, *args], cwd=root, env=dict(env, **extra), check=True, stdout=sys.stderr)

    check(out.resolve() == out and not out.is_relative_to(root), "use a fresh sibling")
    out.mkdir(mode=0o700)
    rustc = sp.check_output([*gate, "rustup", "which", "--toolchain", "stable", "rustc"],
                            cwd=root, env=env, text=True).strip()
    src = root / "novaOS"
    report = {}
    # Same pre-existing build options as NovaDrivers tools/models.py (MIT).
    for isa, target in (("aarch64", "aarch64-unknown-none-softfloat"), ("x86_64", "x86_64-unknown-none")):
        dest = out / isa
        dest.mkdir()
        flags = ('-C relocation-model=static --cfg sha2_backend="soft" --cfg sha2_force_soft '
                 '--cfg chacha20_backend="soft" --cfg poly1305_backend="soft" '
                 '--cfg curve25519_dalek_backend="serial"')
        if isa == "x86_64":
            flags += " -C no-redzone=yes"
        for label, crate in (("catalogue", "catalogue-pilotes"), ("manager", "gestionnaire-pilotes")):
            call("rustup", "run", "stable", "cargo", "build", "--lib", "--target", target,
                 "--locked", "--offline", "--release", "--manifest-path", src / "libs" / crate / "Cargo.toml",
                 RUSTC=rustc, CARGO_TARGET_DIR=str(dest / label), RUSTFLAGS=flags)
        compiler = [rustc, "--edition=2024", "-O", "-Coverflow-checks=yes", "--target", isa + "-apple-darwin"]
        libs = []
        for label, name in (("ethernet_v1", "tests/ethernet_v1/lib.rs"), ("ethernet_pci", "user/ethernet-pci/lib.rs")):
            lib = dest / ("lib" + label + ".rlib")
            call(*compiler, "--crate-name", label, "--crate-type=rlib", *libs, src / name, "-o", lib)
            libs.extend(["--extern", label + "=" + str(lib)])
        for label, name in (("pci", "tests/ethernet_pci/validation.rs"), ("nvme", "tests/nvme_diagnostic.rs"),
                            ("input", "tests/input_6d/host.rs"), ("virtio", "user/virtio_net/mod.rs")):
            args = ["-L", dest, *libs] if label == "pci" else []
            call(*compiler, "--crate-name", label, *args, "--test", src / name, "-o", dest / label)
        expected = old("comparison")["models"]["targets"][isa]["sha256"]
        report[isa] = {n: digest((dest / n).read_bytes()) for n in expected}
        check(report[isa] == expected, "model hashes " + isa + " " +
              str([n for n in expected if report[isa][n] != expected[n]]))
    # Invoke only the builder, never signer(). Keep the signed historical package untouched.
    call(sys.executable, "-IB", "-c",
         "import sys,pathlib; sys.path.insert(0,sys.argv[1]); import construire; "
         "construire.construire(pathlib.Path(sys.argv[2]))", src / "tests/killer_e2400", out / "payload")
    payload = digest((out / "payload/killer-e2400.elf").read_bytes())
    check(payload == old("provenance")["payload"], "E2400 payload")
    return dict(commit=lock["commit"], models=report, package_elf=payload)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("drivers", type=Path)
    cli.add_argument("assembly", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    print(json.dumps(measure(args.drivers.resolve(), args.assembly.resolve(strict=True),
                             args.output.absolute()), indent=2, sort_keys=True))
