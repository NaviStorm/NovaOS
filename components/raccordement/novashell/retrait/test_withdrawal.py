#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise all forty missing-input refusals in a new private export. Never run payloads."""
import argparse
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from audit import ROOT, LOCK, require, tree

GATE = Path("components/novacoreutils.py")


def test(args, scratch):
    files = json.loads((ROOT / LOCK).read_bytes())["files"]
    require(len(files) == 40 and not files.keys() & tree(args.revision).keys(), "withdrawal")
    out = scratch / "system"
    env = dict(os.environ, GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
               CARGO_NET_OFFLINE="true", PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(scratch))
    cmd = [sys.executable, "-B", ROOT / GATE, "assemble", args.utils, out, "--revision", args.revision,
           "--novafs-repo", args.fs, "--novasdk-repo", args.sdk, "--novakernel-repo", args.kernel,
           "--novadrivers-repo", args.drivers, "--novashell-repo", args.shell]
    sp.run(cmd, cwd=ROOT, env=env, stdout=sp.DEVNULL, check=True)
    marker = scratch / "invoked"
    for tool in ("cargo", "rustc", "rustup"):
        sentinel = scratch / tool
        sentinel.write_text('#!/bin/sh\nprintf "%s\\n" "$CARGO_NET_OFFLINE" >> "$MARKER"\nexit 91\n')
        sentinel.chmod(0o700)
    env.update(PATH=str(scratch) + os.pathsep + env["PATH"], MARKER=str(marker), LC_ALL="C")
    gate = [sys.executable, "-B", out / GATE]
    parallel = ["make", "-j8", "-C", "novaOS", "kernel", "vi-memoire-test"]
    commands = {
        "make": parallel,
        "network_readers": [sys.executable, "-IB", out / "components/raccordement/novashell/readers.py", out],
        "nsh": [*gate, "run", "--", "cargo", "build", "--manifest-path", "components/Cargo.toml", "--bin", "nsh"],
        "vi": [*gate, "run", "--", "cargo", "build", "--manifest-path", "components/Cargo.toml", "--bin", "vi"],
        "vi_memoire": [*gate, "run", "--", "rustc", "--test", "novaOS/tests/vi_memoire.rs"],
    }
    for key, command in commands.items():
        marker.unlink(missing_ok=True)
        result = sp.run(command, cwd=out, env=env, capture_output=True)
        require(result.returncode and marker.exists() and set(marker.read_text().splitlines()) == {"true"}, key)
    marker.unlink()
    sys.path.insert(0, str(out / "components"))
    import novacoreutils as nc
    require(nc.HERE == out / "components", "isolated checks")
    receipt = json.loads((nc.HERE / ".novacoreutils.json").read_bytes())
    rejected = {}
    for name in sorted(files):
        path = out / name
        saved = scratch / "one"
        require(path.resolve(strict=True) == path and path.is_file() and not saved.exists(), name)
        path.rename(saved)
        try:
            result = sp.run(parallel, cwd=out, env=env, capture_output=True)
            reason = result.stdout + result.stderr
            require(result.returncode and not marker.exists(), name)
            if name == "novaOS/tests/vi_memoire.rs":
                # Removing this neighbour changes the earlier Drivers gate as well.
                require(b"Missing or wrong NovaDrivers provenance" in reason, name)
                drivers = nc.drivers.checked_receipt(out, nc.drivers.pin())
                old = receipt["novaDrivers"]
                require({k for k in old.keys() | drivers.keys() if old.get(k) != drivers.get(k)}
                        == {"neighbours_sha256"}, "unexpected Drivers delta")
                first = "NovaDrivers neighbours"
            else:
                require(path.name.encode() in reason, (name, reason[-350:]))
                first = "NovaShell"
            try:
                nc.shell.checked_receipt(out, nc.shell.pin())
            except FileNotFoundError as error:
                require(Path(error.filename) == path, name)
            else:
                raise ValueError("provider accepted missing " + name)
            rejected[name] = dict(exit=result.returncode, first=first, provider_missing=True)
        finally:
            saved.rename(path)
    sp.run([*gate, "check"], cwd=out, env=env, check=True)
    return dict(revision=args.revision, positive_stubs=sorted(commands), missing_refused_before_tool=rejected,
                recovered=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("revision")
    for key in ("utils", "fs", "sdk", "kernel", "drivers", "shell", "scratch"):
        cli.add_argument(key, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        print(json.dumps(test(args, Path(root)), indent=2, sort_keys=True))
