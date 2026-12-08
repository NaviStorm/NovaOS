#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline 06B fault injection. Mutate only disposable objects and exports."""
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

NAME = "components/shell/netctl_command.rs"
RECEIPT = "components/.novacoreutils.json"
BASE = "0a13fe404f891e7ddf6b88e80aa0db30d312ec5e"


def missing(repo, revision, oid, path):
    nc.git(path.parent, "init", "-q", "--template=", path)
    names = set(nc.git(repo, "rev-list", "--objects", "--no-object-names", revision).splitlines())
    names.remove(oid.encode())
    pack = sp.check_output(["git", "-C", repo, "pack-objects", "--stdout", "--window=0", "--no-reuse-delta"],
                           env=nc.ENV, input=b"\n".join(sorted(names)) + b"\n")
    sp.check_output(["git", "-C", path, "index-pack", "--stdin"], env=nc.ENV, input=pack)


def test(args, tmp):
    lock = nc.shell.pin()
    oid = lock["files"][NAME]["blob"]
    original = nc.git(args.shell, "cat-file", "blob", oid)
    nc.require(nc.git(ROOT, "show", BASE + ":" + NAME) == original, "historical control")
    results = []
    mark = tmp / "invoked"
    for tool in ("cargo", "rustc", "rustup"):
        p = tmp / tool
        p.write_text('#!/bin/sh\nprintf "%s %s\\n" "$CARGO_NET_OFFLINE" "$*" >> "$MARK"\nexit 91\n')
        p.chmod(0o700)
    env = dict(nc.ENV, LC_ALL="C", TMPDIR=str(tmp), MARK=str(mark), PATH=str(tmp) + os.pathsep + os.environ["PATH"],
               COREUTILS_REPO=str(args.utils), NOVAFS_REPO=str(args.fs), NOVASDK_REPO=str(args.sdk),
               NOVAKERNEL_REPO=str(args.kernel), NOVADRIVERS_REPO=str(args.drivers), NOVASHELL_REPO=str(args.shell))
    py = sys.executable

    def case(name, cmd, reason=None, invoked=False, **variables):
        mark.unlink(missing_ok=True)
        proc = sp.run(cmd, cwd=ROOT, env=dict(env, **variables), capture_output=True)
        text = (proc.stdout + proc.stderr).decode(errors="replace")
        ok = proc.returncode == 0 if reason is None else proc.returncode != 0 and reason in text
        if not ok or mark.exists() != invoked or (invoked and not all(
                line.startswith("true ") for line in mark.read_text().splitlines())):
            raise RuntimeError(f"{name} status {proc.returncode}, invoked {mark.exists()}\n{text[-1100:]}")
        results.append(dict(case=name, expected=reason or "accept", invoked=invoked, status=proc.returncode))

    def reject(name, reason, operation):
        try:
            operation()
        except ValueError as exc:
            nc.require(reason in str(exc), str(exc))
            results.append(dict(case=name, rejected=reason))
        else:
            raise RuntimeError("unexpected acceptance " + name)

    def assemble(name, reason=None, **variables):
        dest = tmp / name
        case(name, ["make", "-j8", "-C", "novaOS", "assemble"], reason, ASSEMBLY=str(dest), **variables)
        if reason:
            nc.require(not os.path.lexists(dest / RECEIPT), "failed receipt")
        return dest

    assemble("no-argument", "NOVASHELL_REPO", NOVASHELL_REPO="")
    assemble("absent", "missing", NOVASHELL_REPO=str(tmp / "missing"))
    assemble("wrong-repository", lock["commit"], NOVASHELL_REPO=str(args.sdk))
    partial = tmp / "partial"
    missing(args.shell, lock["commit"], oid, partial)
    assemble("absent-blob", oid, NOVASHELL_REPO=str(partial))
    loose = partial / ".git/objects" / oid[:2] / oid[2:]
    loose.parent.mkdir(exist_ok=True)
    with loose.open("xb") as stream:
        stream.write(zlib.compress(b"blob 3\0bad"))
    assemble("bad-blob", "content " + NAME, NOVASHELL_REPO=str(partial))
    loose.unlink()
    restored = sp.check_output(["git", "-C", partial, "hash-object", "-w", "--stdin"], input=original, env=nc.ENV)
    nc.require(restored.decode().strip() == oid, "blob recovery")
    dirty = partial / NAME
    dirty.parent.mkdir(parents=True)
    dirty.write_bytes(b"not the blob")
    out = assemble("valid-dirty-checkout", NOVASHELL_REPO=str(partial))
    path = out / NAME
    nc.require(path.read_bytes() == original, "checkout leak")
    receipt = out / RECEIPT
    checksum = receipt.with_suffix(".sha256")
    raw, saved = receipt.read_bytes(), checksum.read_bytes()
    good = json.loads(raw)
    case("occupied", ["make", "-j8", "-C", "novaOS", "assemble"], "already exists", ASSEMBLY=str(out))
    nc.require(receipt.read_bytes() == raw, "overwritten")
    alias = tmp / "linked"
    alias.symlink_to(out, target_is_directory=True)
    case("linked-output", ["make", "-j8", "-C", "novaOS", "assemble"], "Linked destination parent",
         ASSEMBLY=str(alias / "unused"))
    for name, changes, reason in (
        ("wrong-commit", {"commit": lock["projection"]}, "wrong commit or tree"),
        ("wrong-tree", {"tree": "0"*40}, "wrong commit or tree"),
        ("wrong-projection", dict(projection=lock["commit"], projection_tree=lock["tree"]), "unexpected projection"),
        ("wrong-inventory", dict(inventory_sha256="0"*64), "inventory"),
        ("wrong-manifest", dict(manifest_sha256="0"*64), "manifest"),
        ("missing-import", dict(files={n: v for n, v in lock["files"].items() if n != NAME}), "unexpected projection"),
        ("extra-import", dict(files=dict(lock["files"], extra={})), "unexpected projection"),
    ):
        reject(name, reason, lambda: nc.shell.export(partial, tmp / name, dict(lock, **changes), nc.git))
    for provider, other in (("SDK", "components/libraries/vi_wire.rs"), ("Kernel", nc.kernel.SHARED),
                            ("Drivers", "novaOS/user/device_inventory.rs"), ("FS", "novaFS/Cargo.toml"),
                            ("CoreUtils", "components/coreutils/cat.rs"), ("CUT", "components/CUT/sub.rs")):
        reject("overlap-" + provider, "overlapping import", lambda: nc.shell.distinct(
            dict(lock, files={other: {}}), nc.sdk.pin(), nc.kernel.pin(), nc.drivers.pin()))
    gate = [py, "-B", out / "components/novacoreutils.py"]
    direct = [*gate, "run", "--"]
    parallel = ["make", "-j8", "-C", out / "novaOS", "kernel", "vi-memoire-test"]
    case("checked", [*gate, "check"])
    case("parallel-positive", parallel, "Error", True)
    case("direct-positive", [*direct, "cargo", "--version"], "returned non-zero", True)
    case("linked-entry", [py, "-B", alias / "components/novacoreutils.py", "run", "--", "cargo"],
         "Linked assembly entry point")
    case("linked-registry", [py, "-B", alias / "components/check_sdk_registry.py", ROOT],
         "Linked registry entry point")
    case("linked-readers", [py, "-IB", Path(__file__).with_name("readers.py"), alias],
         "Linked reader assembly")
    receipt.unlink()
    case("missing-receipt", parallel, "No prepared sources")
    for name, data, reason in (
        ("duplicate", b'{"novaShell":{},' + raw[1:], "duplicate key"),
        ("schema", json.dumps(dict(good, unexpected=1)).encode(), "receipt fields"),
        ("five-only", json.dumps({k: v for k, v in good.items() if k != "novaShell"}).encode(), "receipt fields"),
        ("zero-base", json.dumps(dict(good, novaOS="0"*40)).encode(), "NovaOS revision"),
        ("wrong-provider", json.dumps(dict(good, novaShell={})).encode(), "NovaShell provenance"),
    ):
        receipt.write_bytes(data)
        checksum.write_bytes(nc.receipt_digest(data))
        case(name, parallel, reason)
    receipt.write_bytes(raw)
    case("bad-local-digest", parallel, "receipt digest")
    checksum.write_bytes(saved)
    path.write_bytes(b"altered")
    error = "content " + NAME
    case("parallel-before-tool", parallel, error)
    case("registry", [py, "-B", out / "components/check_sdk_registry.py", ROOT], error)
    case("both-network-readers", [py, "-IB", Path(__file__).with_name("readers.py"), out], error)
    for goal in ("nsh", "vi"):
        case(goal, [*direct, "cargo", "build", "--manifest-path", "components/Cargo.toml", "--bin", goal], error)
    case("rustc", [*direct, "rustc", "--test", "novaOS/tests/vi_memoire.rs"], error)
    path.write_bytes(original)
    path.chmod(0o755)
    case("mode", parallel, "mode " + NAME)
    path.chmod(0o644)
    copy = tmp / "copy"
    path.rename(copy)
    case("missing-file", parallel, path.name)
    path.symlink_to(copy)
    case("link", parallel, "linked path")
    path.unlink()
    path.hardlink_to(copy)
    case("hardlink", parallel, "type " + NAME)
    path.unlink()
    upper = path.with_name(path.name.upper())
    copy.rename(upper)
    case("case", parallel, "non-canonical path spelling" if path.exists() else path.name)
    upper.rename(path)
    for folder in ("shell", "vi"):
        extra = out / "components" / folder / "unexpected.rs"
        extra.touch()
        case("extra-" + folder, parallel, "extra path")
        extra.unlink()
    for name in ("components/LICENSE", "novaOS/tests/vi_memoire.rs", "components/vi/main.rs",
                 "components/libraries/vi_wire.rs", "components/libraries/terminal_key.rs",
                 "novaOS/user/ethernet/client.rs", "novaOS/user/ethernet/config_app.rs",
                 "novaOS/user/ethernet/tcp_app.rs", "novaOS/kernel/build.rs"):
        item = out / name
        data = item.read_bytes()
        item.write_bytes(data + b"X")
        reason = "NovaShell provenance" if name in nc.shell.MIXED else Path(name).name
        case("changed-" + name, parallel, reason)
        item.write_bytes(data)
    case("restored", [*gate, "check"])
    cut = tmp / "cut"
    case("six-plus-cut", [py, "-B", ROOT / "components/novacoreutils.py", "assemble", args.utils, cut,
                          "--novafs-repo", args.fs, "--novasdk-repo", args.sdk, "--novakernel-repo", args.kernel,
                          "--novadrivers-repo", args.drivers, "--novashell-repo", args.shell, "--with-cut"])
    nc.verify(cut / "components", cut=True)
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("utils", "fs", "sdk", "kernel", "drivers", "shell", "scratch"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        test(args, Path(root))
