#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Black-box checks at the assembly boundary, using disposable Git object stores."""
import argparse
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc


def test(utils, fs, sdk, scratch):
    lock = nc.sdk.pin()
    rev = lock["commit"]
    missing = lock["files"]["novaOS/user/gate.rs"]["blob"]
    with tempfile.TemporaryDirectory(dir=scratch) as dest:
        base = Path(dest)
        env = dict(nc.ENV, TMPDIR=dest, CARGO_NET_OFFLINE="true", PYTHONDONTWRITEBYTECODE="1",
                   MAKEFLAGS="", MAKEFILES="", COREUTILS_REPO=str(utils), NOVAFS_REPO=str(fs))
        env.pop("NOVASDK_REPO", None)
        def run(*cmd, data=None, fail=None):
            p = sp.run(cmd, input=data, capture_output=True, env=env, cwd=ROOT)
            if fail is None:
                if p.returncode:
                    sys.stderr.buffer.write(p.stdout + p.stderr)
                p.check_returncode()
            elif p.returncode == 0 or fail not in p.stdout + p.stderr:
                raise RuntimeError((cmd, p.stdout, p.stderr))
            return p.stdout

        def make(name, repo=None, fail=None):
            out = base / name
            args = [] if repo is None else ["NOVASDK_REPO=" + str(repo)]
            run("make", "-j8", "-C", "novaOS", "assemble", "ASSEMBLY=" + str(out), *args, fail=fail)
            if fail and (out / "components/.novacoreutils.json").exists():
                raise RuntimeError("receipt after failure")
            return out

        make("no-argument", fail=b"NOVASDK_REPO")
        make("no-repository", base / "missing", b"missing")
        objects = set(nc.git(sdk, "rev-list", "--objects", "--no-object-names", rev).splitlines())
        objects.remove(missing.encode())
        bare = base / "sdk.git"
        run("git", "init", "-q", "--bare", bare)
        # Pack only named objects. No refs, alternates, network, or mutable checkout.
        pack = sp.check_output(["git", "-C", sdk, "pack-objects", "--stdout", "--no-reuse-delta"],
                               input=b"\n".join(sorted(objects)) + b"\n", env=env)
        run("git", "-C", bare, "index-pack", "--stdin", data=pack)
        make("missing-blob", bare, missing.encode())
        data = nc.git(sdk, "cat-file", "blob", missing)
        if run("git", "-C", bare, "hash-object", "-w", "--stdin", data=data).decode().strip() != missing:
            raise RuntimeError("wrong restored blob")
        out = make("valid", bare)
        nc.verify(out / "components")
        # Exercise the actual registry scan with an index that includes imported
        # paths. The ordinary checkout index no longer covers the SDK.
        registry = out / "components/check_sdk_registry.py"
        py = sys.executable
        run(py, "-B", ROOT / "components/check_sdk_registry.py", ROOT, fail=b"No prepared sources")
        run(py, "-B", registry, bare, fail=b"error:")
        # Select the qualified registry compiler independently of the Python
        # and build tools used by make. Never silently retry with another compiler.
        saved = env["PATH"]
        env["PATH"] = env.get("NOVA_REGISTRY_PATH", saved)
        try:
            scan = run(py, "-B", registry, ROOT)
        finally:
            env["PATH"] = saved
        if b"SDK paths" not in scan:
            raise RuntimeError("SDK missing from selector scan")
        receipt = out / "components/.novacoreutils.json"
        previous = receipt.read_bytes()
        run("make", "-j8", "-C", "novaOS", "assemble", "ASSEMBLY=" + str(out),
            "NOVASDK_REPO=" + str(bare), fail=b"already exists")
        if receipt.read_bytes() != previous:
            raise RuntimeError("overwritten receipt")
        cut = base / "cut"
        run(sys.executable, "-B", "components/novacoreutils.py", "assemble", utils, cut,
            "--novafs-repo", fs, "--novasdk-repo", bare, "--with-cut")
        nc.verify(cut / "components", cut=True)
        print("PASS missing argument, repository, individual blob, no failed receipt, "
              "bare repository without refs, occupied destination, optional CUT export")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("utils", "fs", "sdk", "scratch"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    test(**vars(cli.parse_args()))
