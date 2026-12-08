#!/usr/bin/env python3
# SPDX-License-Identifier: MIT

# Adapted from the NovaOS 04B tests (MIT).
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

NAME = "novaOS/user/device_inventory.rs"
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
    package = nc.drivers.pin()
    sdk = nc.sdk.pin()
    oid = package["files"][NAME]["blob"]
    content = nc.git(args.drivers, "cat-file", "blob", oid)
    tmp = base / "drivers"
    marker = base / "compiler"
    results = []
    for name in ("cargo", "rustc", "rustup"):
        tool = base / name
        tool.write_text('#!/bin/sh\nprintf "%s %s\\n" "$CARGO_NET_OFFLINE" "$*" >> "$MARKER"\nexit 91\n')
        tool.chmod(0o700)
    env = dict(nc.ENV, LC_ALL="C", TMPDIR=str(base), NOVAOS_TMPDIR=str(base), MARKER=str(marker),
               MAKEFLAGS="", MAKEFILES="", PYTHONDONTWRITEBYTECODE="1", COREUTILS_REPO=str(args.utils),
               NOVAFS_REPO=str(args.fs), NOVASDK_REPO=str(args.sdk), NOVAKERNEL_REPO=str(args.kernel), NOVADRIVERS_REPO=str(args.drivers),
               PATH=str(base) + os.pathsep + os.environ["PATH"])
    py = sys.executable

    def case(name, cmd, error=None, invoked=False, **variables):
        marker.unlink(missing_ok=True)
        result = sp.run(cmd, cwd=variables.pop("workdir", ROOT), env=dict(env, **variables), stdout=sp.PIPE, stderr=sp.STDOUT)
        output = result.stdout.decode(errors="replace")
        ok = (result.returncode != 0 and error in output) if error else result.returncode == 0
        if error == "sentinel exit":
            ok = result.returncode == 91
        if not ok or marker.exists() != invoked or (invoked and not marker.read_text().startswith("true ")):
            raise RuntimeError(f"{name}: status {result.returncode}, invoked {marker.exists()}\n{output[-1400:]}")
        results.append(dict(case=name, invoked=invoked, status=result.returncode, expected=error))

    def make(name, error=None, **variables):
        out = base / name
        case(name, ["make", "-j8", "-C", "novaOS", "assemble"], error, ASSEMBLY=str(out), **variables)
        if error and os.path.lexists(out / RECEIPT):
            raise RuntimeError("published a failed receipt")
        return out

    # The control lives in the reviewed 05B tree. Never materialise it in ROOT.
    historical = "9ac2510853d98149863b2eb6079dd919a4e34ca8:" + NAME
    nc.require(nc.git(ROOT, "cat-file", "blob", historical) == content, "05B control mismatch")
    make("no-argument", "NOVADRIVERS_REPO", NOVADRIVERS_REPO="")
    make("absent", "missing", NOVADRIVERS_REPO=str(base / "missing"))
    make("wrong-repository", package["commit"], NOVADRIVERS_REPO=str(args.sdk))
    partial(args.drivers, package["commit"], oid, tmp)
    make("missing-object", oid, NOVADRIVERS_REPO=str(tmp))
    loose = tmp / ".git/objects" / oid[:2] / oid[2:]
    loose.parent.mkdir(exist_ok=True)
    with loose.open("xb") as stream:
        stream.write(zlib.compress(b"blob 3\0bad"))
    make("altered-object", "content " + NAME, NOVADRIVERS_REPO=str(tmp))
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
    out = make("valid-objects", NOVADRIVERS_REPO=str(tmp))
    path = out / NAME
    nc.require(path.read_bytes() == content, "checkout leak")
    receipt = out / RECEIPT
    original = receipt.read_bytes()
    case("occupied", ["make", "-j8", "-C", "novaOS", "assemble"], "already exists", ASSEMBLY=str(out))
    nc.require(receipt.read_bytes() == original, "overwritten receipt")

    # The delivery is a valid descendant but has extra tooling. It is not the projection.
    for name, changes, reason in (
        ("wrong-commit", dict(commit=package["projection"]), "wrong commit or tree"),
        ("wrong-tree", dict(tree="0" * 40), "wrong commit or tree"),
        ("wrong-projection", dict(projection=package["commit"], projection_tree=package["tree"]),
         "unexpected projection paths"),
        ("wrong-inventory", dict(inventory_sha256="0" * 64), "inventory"),
        ("wrong-manifest", dict(manifest_sha256="0" * 64), "manifest"),
    ):
        try:
            nc.drivers.export(tmp, base / name, dict(package, **changes), nc.git)
        except ValueError as exc:
            nc.require(reason in str(exc), str(exc))
            results.append(dict(case=name, rejected=reason))
        else:
            raise RuntimeError(name)

    # Independent negative controls for each existing ownership boundary.
    for provider, name in (("SDK", "novaOS/user/gate.rs"), ("Kernel", nc.kernel.SHARED),
                           ("CoreUtils", "components/coreutils/cat.rs"), ("FS", "novaFS/Cargo.toml")):
        try:
            nc.drivers.distinct(dict(package, files={name: {}}), sdk, nc.kernel.pin())
        except ValueError as exc:
            nc.require("overlapping import" in str(exc), str(exc))
            results.append(dict(case="overlap-" + provider, rejected=name))
        else:
            raise RuntimeError("overlap " + provider)

    gate = [py, "-B", out / "components/novacoreutils.py"]
    parallel = ["make", "-j8", "-C", out / "novaOS", "kernel", "materiel-modeles-test"]
    direct = [*gate, "run", "--"]
    registry = [py, "-B", out / "components/check_sdk_registry.py", ROOT]
    efi = ["sh", "novaOS/boot/diagnostic-5w/construire.sh"]
    case("valid-parallel", parallel, "Error", True)
    case("valid-direct", [*direct, "cargo", "--version"], "returned non-zero", True)
    case("valid-5W", efi, "sentinel exit", True, workdir=out, CARGO_NET_OFFLINE="true")
    case("raw-checkout", [py, "-B", ROOT / "components/novacoreutils.py", "run", "--", "cargo"],
         "No prepared sources")
    checksum = receipt.with_suffix(".sha256")
    saved = checksum.read_bytes()
    receipt.unlink()
    case("missing-receipt", parallel, "No prepared sources")
    good = json.loads(original)
    for name, data, error in (
        ("wrong-receipt", json.dumps(dict(good, novaDrivers={})).encode(), "NovaDrivers provenance"),
        ("missing-provider", json.dumps({k: v for k, v in good.items() if k != "novaDrivers"}).encode(),
         "receipt fields"),
        ("duplicate", b'{"novaDrivers":{},' + original[1:], "duplicate key"),
    ):
        receipt.write_bytes(data)
        checksum.write_bytes(nc.receipt_digest(data))
        case(name, parallel, error)
    receipt.write_bytes(original)
    case("wrong-checksum", parallel, "receipt digest")
    checksum.write_bytes(saved)
    path.write_bytes(b"bad")
    error = "content " + NAME
    case("altered", parallel, error)
    case("registry", registry, error)
    case("5W", efi, error, workdir=out)
    for name, manifest in (("catalogue", "libs/catalogue-pilotes"), ("manager", "libs/gestionnaire-pilotes"),
                           ("4D", "user/gestionnaire-4d"), ("E2400", "tests/killer_e2400")):
        case(name, [*direct, "cargo", "build", "--locked", "--offline", "--manifest-path",
                    "novaOS/" + manifest + "/Cargo.toml"], error)
    case("model", [*direct, "rustc", "--test", "novaOS/tests/ethernet_pci/modele.rs"], error)
    case("package", [*direct, py, "-B", "novaOS/tests/killer_e2400/construire.py",
                     base / "build", base / "package"], error)
    path.write_bytes(content)
    path.chmod(0o755)
    case("mode", parallel, "mode " + NAME)
    path.chmod(0o644)
    upper = path.with_name(path.name.upper())
    path.rename(upper)
    case("changed-case", parallel, "non-canonical path spelling" if path.exists() else path.name)
    upper.rename(path)
    case("canonical-ancestors", [*gate, "check"])
    copy = base / "saved"
    path.rename(copy)
    case("missing", parallel, path.name)
    path.symlink_to(copy)
    case("symlink", parallel, "linked path")
    path.unlink()
    os.link(copy, path)
    case("hardlink", parallel, "type " + NAME)
    path.unlink()
    copy.rename(path)
    for kind, directory, error in (("private", "user/virtio_net", "extra path"),
                                   ("mixed", "user/input", "NovaDrivers provenance")):
        extra = out / "novaOS" / directory / "extra.rs"
        extra.touch()
        case("extra-" + kind, parallel, error)
        extra.unlink()
    link = base / "linked-components"
    link.symlink_to(out / "components", target_is_directory=True)
    case("linked-entry", [py, "-B", link / "novacoreutils.py", "run", "--", "cargo"],
         "Linked assembly entry point")
    notice = out / "novaOS/LICENSE"
    old = notice.read_bytes()
    notice.write_bytes(b"")
    case("notice", parallel, "novaOS/LICENSE")
    notice.write_bytes(old)
    case("restored", [*gate, "check"])
    cut = base / "cut"
    case("optional-cut", [py, "-B", ROOT / "components/novacoreutils.py", "assemble", args.utils, cut,
                          "--novafs-repo", args.fs, "--novasdk-repo", args.sdk,
                          "--novakernel-repo", args.kernel, "--novadrivers-repo", tmp, "--with-cut"])
    nc.verify(cut / "components", cut=True)
    (cut / "components/cut/unexpected").touch()
    case("altered-cut", [py, "-B", cut / "components/novacoreutils.py", "check"], "Source mismatch")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for argument in ("utils", "fs", "sdk", "kernel", "drivers", "scratch"):
        cli.add_argument(argument, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        exercise(args, Path(root))
