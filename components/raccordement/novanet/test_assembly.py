#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Use real integration entries. Substitute only the downstream compiler launchers."""
import argparse
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc

NAME = "novaOS/user/ethernet/config_app.rs"
PEER = "novaOS/tests/ethernet_v1/cycle_vie.py"
GATE = "components/novacoreutils.py"
RECIPES = "components/raccordement/novanet/recipes.py"
CHECK = nc.require


def exercise(args, temp):
    out, marker = temp / "assembled", temp / "called"
    lock = nc.net.pin()
    oid = lock["files"][NAME]["blob"]
    original = nc.git(args.net, "cat-file", "blob", oid)
    CHECK(nc.git(ROOT, "show", "18148241348f8cff5bb464efe467b39a5eb64349:" + NAME) == original, "07B historical control")
    results = []
    for name in ("cargo", "rustc", "rustup", "clang", "clang++"):
        stub = temp / name
        stub.write_text('#!/bin/sh\nprintf "%s %s\\n" "$CARGO_NET_OFFLINE" "$(basename "$0") $*" >> "$MARKER"\nexit 91\n')
        stub.chmod(0o700)
    env = dict(nc.ENV, PATH=str(temp) + os.pathsep + os.environ["PATH"], MARKER=str(marker),
               LC_ALL="C", TMPDIR=str(temp), NOVAOS_TMPDIR=str(temp), MAKEFLAGS="", MAKEFILES="",
               PYTHONDONTWRITEBYTECODE="1", CARGO_NET_OFFLINE="false")
    py = [sys.executable, "-B"]
    make = ["make", "-j8", "-C", "novaOS"]
    run = py + [GATE, "run", "--"]
    entries = {
        "kernel": make + ["kernel"],
        "parallel": make + ["kernel", "net-profile", "NET_PROFILE=q35", "net-host"],
        "arm": make + ["net-profile", "NET_PROFILE=arm", "ARCH=aarch64"],
        "q35": make + ["net-profile", "NET_PROFILE=q35"],
        "pci": make + ["net-profile", "NET_PROFILE=pci"],
        "host-arm": make + ["net-host", "ARCH=aarch64"],
        "host-x86": make + ["net-host", "ARCH=x86_64"],
        "profile-direct": py + [RECIPES, "profile", "arm"],
        "host-direct": py + [RECIPES, "host", "x86_64"],
        "cargo": run + ["cargo", "build", "--locked", "--offline"],
        "rustc": run + ["rustc", "--version"],
        "sdk-shell-readers": py + ["components/raccordement/novashell/readers.py", out],
        "registry": py + ["components/check_sdk_registry.py", ROOT],
    }

    def invoke(label, cmd, reason=None, expect_tool=False, cwd=out):
        marker.unlink(missing_ok=True)
        p = sp.run(cmd, cwd=cwd, env=env, stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
        calls = marker.read_text().splitlines() if marker.exists() else []
        CHECK(bool(calls) == expect_tool, label + " tool gate " + p.stdout[-500:])
        if expect_tool:
            CHECK(p.returncode and all(c.startswith("true ") for c in calls), label)
        elif reason:
            CHECK(p.returncode and any(s in p.stdout for s in reason), label + " " + p.stdout[-550:])
        else:
            CHECK(not p.returncode, label + " " + p.stdout[-550:])
        results.append(dict(case=label, expected="sentinel" if expect_tool else ("reject" if reason else "accept"),
                            invoked=bool(calls)))

    def assemble(label, repo, dest, *reason):
        settings = ["COREUTILS_REPO=" + str(args.utils), "ASSEMBLY=" + str(dest), "NOVANET_REPO=" + str(repo)]
        settings += ["NOVA" + key.upper() + "_REPO=" + str(getattr(args, key))
                     for key in ("fs", "sdk", "kernel", "drivers", "shell")]
        invoke(label, make + ["assemble"] + settings, reason, cwd=ROOT)
        if reason and dest != out:
            CHECK(not (dest / "components/.novacoreutils.json").exists(), "early receipt")

    # A disposable loose store has no remote, alternates, pack delta or working
    # dependency on the supplier. Corruption always stays in this temporary store.
    repo = temp / "provider"
    nc.git(temp, "init", "-q", "--template=", repo)
    assemble("absent", temp / "absent", temp / "a", "No such file")
    assemble("empty", repo, temp / "b", "not a valid object", "Not a valid object", "bad object", "bad file")
    objects = nc.git(args.net, "rev-list", "--objects", "--no-object-names", lock["commit"]).decode().splitlines()
    raw = sp.check_output(["git", "-C", args.net, "cat-file", "--batch"], env=nc.ENV,
                          input=("\n".join(objects) + "\n").encode())
    stream = io.BytesIO(raw)

    def loose(key):
        return repo / ".git/objects" / key[:2] / key[2:]

    for key in objects:
        actual, kind, size = stream.readline().split()
        data = stream.read(int(size))
        CHECK(actual.decode() == key and stream.read(1) == b"\n", key)
        obj = kind + b" " + size + b"\0" + data
        CHECK(hashlib.sha1(obj).hexdigest() == key, key)
        path = loose(key)
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(zlib.compress(obj))
    CHECK(not stream.read() and not (repo / ".git/objects/info/alternates").exists(), "isolated store")
    path = loose(oid)
    saved = path.read_bytes()
    path.unlink()
    assemble("missing provider blob", repo, temp / "c", oid, "bad file")
    path.write_bytes(zlib.compress(b"blob 3\0bad"))
    assemble("corrupt provider blob", repo, temp / "d", "content " + NAME, "hash mismatch", "corrupt")
    path.write_bytes(saved)
    for key in ("commit", "tree", "projection", "projection_tree"):
        path = loose(lock[key])
        saved = path.read_bytes()
        header, data = zlib.decompress(saved).split(b"\0", 1)
        if header.startswith(b"commit "):
            data += b"\n"
        else:
            CHECK(b"novaOS\0" in data, key)
            data = data.replace(b"novaOS\0", b"novaOX\0", 1)
        path.write_bytes(zlib.compress(header.split()[0] + b" " + str(len(data)).encode() + b"\0" + data))
        assemble("forged " + key, repo, temp / key, "wrong commit or tree", "tree integrity",
                 "hash mismatch", "corrupt", "bad object")
        path.write_bytes(saved)
    (repo / NAME).parent.mkdir(parents=True)
    (repo / NAME).write_bytes(b"dirty provider checkout")
    assemble("objects only", repo, out)
    CHECK((out / NAME).read_bytes() == original, "checkout leak")
    assemble("occupied", repo, out, "Destination already exists")

    def refuse(label, *reason):
        invoke(label, entries["kernel"], reason)

    receipt = out / "components/.novacoreutils.json"
    checksum = receipt.with_suffix(".sha256")
    raw = receipt.read_bytes()
    good = json.loads(raw)
    CHECK(len(good["novaNet"]["mixed"]) == 128, "mixed inventory")
    for key in ("novaOS", "commit", "tree", "projection", "projection_tree", "files", "mixed"):
        bad = copy.deepcopy(good)
        if key == "novaOS":
            bad[key] = "1" * 40
        elif key == "mixed":
            bad["novaNet"][key][PEER]["owner"] = "NovaNet"
        else:
            bad["novaNet"][key] = True if key == "files" else "0" * 40
        receipt.write_text(json.dumps(bad))
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        refuse("rehashed wrong " + key, "wrong NovaNet provenance")
    for name, value in (("duplicate", raw.replace(b'"novaNet": {', b'"novaNet": {"tree": "extra",', 1)),
                        ("extra field", json.dumps(dict(good, extra=True)).encode()),
                        ("missing provider", json.dumps({k: v for k, v in good.items() if k != "novaNet"}).encode())):
        receipt.write_bytes(value)
        checksum.write_bytes(nc.receipt_digest(value))
        refuse(name, "duplicate key" if name == "duplicate" else "receipt fields")
    receipt.write_bytes(raw)
    refuse("stale checksum", "receipt digest")
    checksum.write_bytes(nc.receipt_digest(raw))
    receipt.unlink()
    refuse("no receipt", "No prepared sources")
    receipt.write_bytes(raw)
    alias = temp / "linked"
    alias.symlink_to(out)
    invoke("linked root", py + [alias / GATE, "check"], ["Linked assembly entry point"])
    invoke("linked recipe", py + [alias / RECIPES, "profile", "arm"], ["linked recipe entry"])
    alias.unlink()
    # Caller-controlled paths must not bypass preflight outside the assembly.
    invoke("unassembled Make", make + ["kernel", "net-profile", "NET_PROFILE=q35", "net-host"],
           ["No prepared sources"], cwd=ROOT)
    for name in (NAME, PEER, "novaOS/tests/ethernet_v1/phase2b/acteur.rs",
                 "novaOS/user/ethernet/tcp_app.rs", "novaOS/user/ethernet/adaptateur.rs",
                 "novaOS/tests/ethernet_v1/vecteurs.bin", "novaOS/LICENSE", "components/shell/netctl_command.rs"):
        p = out / name
        before = p.read_bytes()
        mode = p.stat().st_mode & 0o777
        p.write_bytes(before + b"!")
        if name == NAME:
            for entry, cmd in entries.items():
                invoke("before " + entry, cmd, ["content " + name])
        else:
            refuse("content " + name, "wrong NovaNet provenance", name, "source mismatch", "content")
        p.write_bytes(before)
        if name not in (NAME, PEER):
            continue
        p.chmod(mode ^ 0o111)
        refuse("mode " + name, "mode", "wrong NovaNet provenance")
        p.chmod(mode)
        spare = temp / "held"
        p.rename(spare)
        refuse("absent " + name, "mixed paths", "wrong NovaDrivers")
        p.symlink_to(spare)
        refuse("symlink " + name, "linked", "type", "unexpected", "link ")
        p.unlink()
        p.hardlink_to(spare)
        refuse("hardlink " + name, "type")
        p.unlink()
        spare.rename(p.with_name(p.name.upper()))
        refuse("case " + name, "mixed paths", "NovaDrivers", "wrong NovaDrivers")
        p.with_name(p.name.upper()).rename(p)
        extra = p.with_name("unexpected")
        extra.write_bytes(b"")
        refuse("extra " + name, "mixed paths", "wrong NovaDrivers")
        extra.unlink()
        extra.mkdir()
        refuse("extra directory " + name, "mixed paths", "wrong NovaDrivers")
        extra.rmdir()
    for other in (NAME, NAME.upper(), NAME + "/alias", "novaOS/user"):
        kit = nc.sdk.pin()
        kit["files"][other] = {}
        try:
            nc.net.owners(lock, kit, nc.kernel.pin(), nc.drivers.pin(), nc.shell.pin())
        except ValueError as exc:
            reason = "mixed path spelling" if other == NAME.upper() else "overlap"
            CHECK(reason in str(exc), other)
            results.append(dict(case="ownership " + other, expected="reject unit", invoked=False))
        else:
            raise ValueError(other)
    # Exercise each launcher with valid inputs as well. Rustup stops before
    # output. Separate empty profile directories are removed between controls.
    for entry, cmd in entries.items():
        if entry == "registry":
            continue  # The real registry is exercised separately, including C/C++.
        invoke("valid " + entry, cmd, expect_tool=True)
        for folder in ("net-proof", "net-host"):
            p = out / "novaOS/build" / folder
            if p.exists():
                shutil.rmtree(p)
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("utils", "fs", "sdk", "kernel", "drivers", "shell", "net", "scratch"):
        cli.add_argument("--" + key, type=lambda s: Path(s).resolve(strict=True), required=True)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        print(json.dumps(exercise(args, Path(root)), indent=2, sort_keys=True))
