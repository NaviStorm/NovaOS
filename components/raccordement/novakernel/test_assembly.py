#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline integration boundary tests. All mutations are confined to disposable fixtures."""
import argparse
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc

NAME = "novaOS/kernel/src/main.rs"
RECEIPT = "components/.novacoreutils.json"


def partial(source, revision, omitted, repo):
    """No remotes, refs, alternates or shared writable objects."""
    sp.check_call(["git", "init", "-q", "--template=", repo], env=nc.ENV)
    objects = set(nc.git(source, "rev-list", "--objects", "--no-object-names", revision).splitlines())
    objects.remove(omitted.encode())
    pack = sp.check_output(["git", "-C", source, "pack-objects", "--stdout", "--window=0",
                            "--no-reuse-delta"], input=b"\n".join(sorted(objects)) + b"\n", env=nc.ENV)
    sp.check_output(["git", "-C", repo, "index-pack", "--stdin"], input=pack, env=nc.ENV)


def exercise(args, base):
    package = nc.kernel.pin()
    sdk = nc.sdk.pin()
    oid = package["files"][NAME]["blob"]
    content = nc.git(args.kernel, "cat-file", "blob", oid)
    tmp = base / "kernel"
    marker = base / "compiler"
    results = []
    for name in ("cargo", "rustc", "rustup"):
        tool = base / name
        tool.write_text('#!/bin/sh\nprintf "%s %s\\n" "$CARGO_NET_OFFLINE" "$*" >> "$MARKER"\nexit 91\n')
        tool.chmod(0o700)
    env = dict(nc.ENV, LC_ALL="C", TMPDIR=str(base), NOVAOS_TMPDIR=str(base), MARKER=str(marker),
               MAKEFLAGS="", MAKEFILES="", PYTHONDONTWRITEBYTECODE="1", COREUTILS_REPO=str(args.utils),
               NOVAFS_REPO=str(args.fs), NOVASDK_REPO=str(args.sdk), NOVAKERNEL_REPO=str(args.kernel),
               PATH=str(base) + os.pathsep + os.environ["PATH"])
    py = sys.executable

    def case(name, cmd, error=None, invoked=False, **variables):
        marker.unlink(missing_ok=True)
        result = sp.run(cmd, cwd=variables.pop("workdir", ROOT), env=dict(env, **variables), stdout=sp.PIPE, stderr=sp.STDOUT)
        output = result.stdout.decode(errors="replace")
        ok = (result.returncode != 0 and error in output) if error else result.returncode == 0
        if not ok or marker.exists() != invoked or (invoked and not marker.read_text().startswith("true ")):
            raise RuntimeError(f"{name}: status {result.returncode}, invoked {marker.exists()}\n{output[-1400:]}")
        results.append(dict(case=name, invoked=invoked, status=result.returncode, expected=error))

    def make(name, error=None, **variables):
        out = base / name
        case(name, ["make", "-j8", "-C", "novaOS", "assemble"], error, ASSEMBLY=str(out), **variables)
        if error and os.path.lexists(out / RECEIPT):
            raise RuntimeError("published a failed receipt")
        return out

    make("no-argument", "NOVAKERNEL_REPO", NOVAKERNEL_REPO="")
    make("absent", "missing", NOVAKERNEL_REPO=str(base / "missing"))
    make("wrong-repository", package["commit"], NOVAKERNEL_REPO=str(args.sdk))
    partial(args.kernel, package["commit"], oid, tmp)
    make("missing-object", oid, NOVAKERNEL_REPO=str(tmp))
    loose = tmp / ".git/objects" / oid[:2] / oid[2:]
    loose.parent.mkdir(exist_ok=True)
    with loose.open("xb") as stream:
        stream.write(zlib.compress(b"blob 3\0bad"))
    make("altered-object", "content " + NAME, NOVAKERNEL_REPO=str(tmp))
    loose.unlink()
    restored = sp.check_output(["git", "-C", tmp, "hash-object", "-w", "--stdin"], input=content, env=nc.ENV)
    nc.require(restored.decode().strip() == oid, "wrong restored object")
    dirty = tmp / NAME
    dirty.parent.mkdir(parents=True)
    dirty.write_bytes(b"dirty checkout")
    bad_sdk = base / "partial-sdk"
    absent = sdk["files"]["novaOS/user/gate.rs"]["blob"]
    partial(args.sdk, sdk["commit"], absent, bad_sdk)
    make("missing-sdk-object", absent, NOVASDK_REPO=str(bad_sdk))
    out = make("valid-objects", NOVAKERNEL_REPO=str(tmp))
    path = out / NAME
    nc.require(path.read_bytes() == content, "checkout leak")
    receipt = out / RECEIPT
    original = receipt.read_bytes()
    case("occupied", ["make", "-j8", "-C", "novaOS", "assemble"], "already exists", ASSEMBLY=str(out))
    nc.require(receipt.read_bytes() == original, "overwritten receipt")

    # The delivery is a valid descendant but has extra tooling. It is not the projection.
    for name, changes, reason in (
        ("wrong-tree", dict(tree="0" * 40), "wrong commit or tree"),
        ("wrong-projection", dict(projection=package["commit"], projection_tree=package["tree"]),
         "unexpected projection paths"),
        ("wrong-inventory", dict(inventory_sha256="0" * 64), "inventory"),
        ("wrong-manifest", dict(manifest_sha256="0" * 64), "manifest"),
    ):
        try:
            nc.kernel.export(tmp, base / name, dict(package, **changes), nc.git)
        except ValueError as exc:
            nc.require(reason in str(exc), str(exc))
            results.append(dict(case=name, rejected=reason))
        else:
            raise RuntimeError(name)

    gate = [py, "-B", out / "components/novacoreutils.py"]
    parallel = ["make", "-j8", "-C", out / "novaOS", "kernel"]
    direct = [*gate, "run", "--", "rustc", "--version"]
    case("valid-parallel", parallel, "Error", True)
    case("valid-direct", direct, "returned non-zero", True)
    case("raw-checkout", [py, "-B", ROOT / "components/novacoreutils.py", "run", "--", "cargo"],
         "No prepared sources")
    receipt.write_text(json.dumps(dict(json.loads(original), novaKernel={})))
    case("receipt", parallel, "NovaKernel provenance")
    receipt.write_bytes(original)
    path.write_bytes(content + b"\n")
    case("altered", parallel, "content " + NAME)
    path.write_bytes(content)
    path.chmod(0o755)
    case("mode", parallel, "mode " + NAME)
    path.chmod(0o644)
    saved = base / "saved"
    path.rename(saved)
    case("missing", parallel, "main.rs")
    path.symlink_to(saved)
    case("symlink", parallel, "linked path")
    path.unlink()
    path.hardlink_to(saved)
    case("hardlink", direct, "type " + NAME)
    path.unlink()
    saved.rename(path)
    extra = path.with_name("unexpected.rs")
    extra.touch()
    case("extra", parallel, "extra path")
    extra.unlink()
    extra.mkdir()
    case("empty-directory", direct, "extra directory")
    extra.rmdir()
    shared = out / nc.kernel.SHARED
    old = shared.read_bytes()
    shared.write_bytes(b"")
    case("shared-5I", direct, "content " + nc.kernel.SHARED)
    case("5W-before-toolchain", [*gate, "run", "--", "sh", "novaOS/boot/diagnostic-5w/construire.sh"],
         "content " + nc.kernel.SHARED)
    case("5U-before-toolchain", [*gate, "run", "--", "sh", "novaOS/boot/diagnostic-5u/qualifier.sh"],
         "content " + nc.kernel.SHARED)
    case("5W-direct", ["sh", "novaOS/boot/diagnostic-5w/construire.sh"],
         "content " + nc.kernel.SHARED, workdir=out)
    shared.write_bytes(old)
    notice = out / "novaOS/licenses/Spleen.txt"
    old = notice.read_bytes()
    notice.write_bytes(b"")
    case("notice", parallel, "content novaOS/licenses/Spleen.txt")
    notice.write_bytes(old)
    case("restored", [*gate, "check"])
    cut = base / "cut"
    case("optional-cut", [py, "-B", ROOT / "components/novacoreutils.py", "assemble", args.utils, cut,
                          "--novafs-repo", args.fs, "--novasdk-repo", args.sdk,
                          "--novakernel-repo", tmp, "--with-cut"])
    nc.verify(cut / "components", cut=True)
    (cut / "components/cut/unexpected").touch()
    case("altered-cut", [py, "-B", cut / "components/novacoreutils.py", "check"], "Source mismatch")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for argument in ("utils", "fs", "sdk", "kernel", "scratch"):
        cli.add_argument(argument, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        exercise(args, Path(root))
