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

NAME = "novaOS/user/novaauth/src/paquet_elf.rs"
PEER = "novaOS/user/novaauth/lab/guest.rs"
GATE = "components/novacoreutils.py"
RECIPES = "components/raccordement/novanet/recipes.py"
CHECK = nc.require


def exercise(args, temp):
    out, marker = temp / "assembled", temp / "called"
    lock = nc.auth.pin()
    oid = lock["files"][NAME]["blob"]
    original = nc.git(args.auth, "cat-file", "blob", oid)
    CHECK(nc.git(ROOT, "show", "af302a9b0b63df88b9b808914c21ad4ffd4691de:" + NAME) == original, "08B historical control")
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
    # Only the downstream tools are sentinels. Python itself must still run the gates.
    sentinel = temp / "python-probe"
    shutil.copyfile(temp / "cargo", sentinel)
    sentinel.chmod(0o700)
    auth = nc.auth.ROOT
    entries = {
        "kernel": make + ["kernel"],
        "parallel": make + ["kernel", "instances-modele-test", "net-profile", "NET_PROFILE=q35"],
        "transport": run + ["rustc", "--test", auth + "transport_qemu/adaptateur.rs"],
        "package": run + [sentinel, "-B", auth + "service/paquet_lab.py"],
        "authority": run + [sentinel, "-B", "-m", "unittest"],
        "registry": py + ["components/check_sdk_registry.py", ROOT],
    }
    for label, manifest, flags in (
        ("identity", auth, ["--lib", "--features", "recuperation-lab"]),
        ("sessions", auth + "service/", ["--lib"]),
        ("recovery", auth + "recuperation/", ["--lib"]),
        ("5E", auth, ["--features", "distribution-lab", "--test", "distribution"]),
        ("catalogue", "novaOS/libs/catalogue-pilotes/", ["--lib", "--target", "x86_64-unknown-uefi"]),
        ("E2400", "novaOS/tests/killer_e2400/", ["--test", "catalogue"]),
        ("storage", "novaOS/user/novafs/", ["--release"]),
    ):
        entries[label] = run + ["cargo", "test" if "--test" in flags else "build", "--locked", "--offline",
                                "--target-dir", "novaOS/build/auth-test", "--manifest-path", manifest + "Cargo.toml", *flags]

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
                            invoked=bool(calls), reason=list(reason or [])))

    def assemble(label, repo, dest, *reason):
        settings = ["COREUTILS_REPO=" + str(args.utils), "ASSEMBLY=" + str(dest), "NOVAAUTH_REPO=" + str(repo)]
        settings += ["NOVA" + key.upper() + "_REPO=" + str(getattr(args, key))
                     for key in ("fs", "sdk", "kernel", "drivers", "shell", "net")]
        invoke(label, make + ["assemble"] + settings, reason, cwd=ROOT)
        if reason and dest != out:
            CHECK(not (dest / "components/.novacoreutils.json").exists(), "early receipt")

    # A disposable loose store has no remote, alternates, pack delta or working
    # dependency on the supplier. Corruption always stays in this temporary store.
    repo = temp / "provider"
    nc.git(temp, "init", "-q", "--template=", repo)
    assemble("absent", temp / "absent", temp / "a", "No such file")
    assemble("empty", repo, temp / "b", "not a valid object", "Not a valid object", "bad object", "bad file")
    objects = nc.git(args.auth, "rev-list", "--objects", "--no-object-names", lock["commit"]).decode().splitlines()
    raw = sp.check_output(["git", "-C", args.auth, "cat-file", "--batch"], env=nc.ENV,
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
    CHECK(len(good["novaAuth"]["mixed"]) == 193, "mixed inventory")
    for key in ("novaOS", "commit", "tree", "projection", "projection_tree", "files", "mixed"):
        bad = copy.deepcopy(good)
        if key == "novaOS":
            bad[key] = "1" * 40
        elif key == "mixed":
            bad["novaAuth"][key][PEER]["owner"] = "NovaAuth"
        else:
            bad["novaAuth"][key] = True if key == "files" else "0" * 40
        receipt.write_text(json.dumps(bad))
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        refuse("rehashed wrong " + key, "wrong NovaAuth provenance", "wrong NovaNet provenance")
    for key in ("commit", "trees"):
        bad = copy.deepcopy(good)
        if key == "commit":
            bad["novaAuth"]["history"][key] += "00"
        else:
            bad["novaAuth"]["history"][key]["."] += "00"
        receipt.write_text(json.dumps(bad))
        checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
        refuse("forged proof " + key, "revision proof", "tree proof")
    for name, value in (("duplicate", raw.replace(b'"novaAuth": {', b'"novaAuth": {"tree": "extra",', 1)),
                        ("extra field", json.dumps(dict(good, extra=True)).encode()),
                        ("missing provider", json.dumps({k: v for k, v in good.items() if k != "novaAuth"}).encode())):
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
    for name in (NAME, PEER, auth + "tests/distribution.rs", auth + "recuperation/tests/rfc9180.json",
                 auth + "service/Cargo.lock", auth + "recuperation/Cargo.toml",
                 auth + "service/paquet_lab.py", auth + "autorite_qemu/detenteur.py",
                 "novaOS/LICENSE", "components/shell/netctl_command.rs"):
        p = out / name
        before = p.read_bytes()
        mode = p.stat().st_mode & 0o777
        p.write_bytes(before + b"!")
        if name == NAME:
            for entry, cmd in entries.items():
                invoke("before " + entry, cmd, ["content " + name])
        else:
            refuse("content " + name, "wrong NovaAuth provenance", name, "source mismatch", "content", "integrator object")
        p.write_bytes(before)
        if name not in (NAME, PEER):
            continue
        p.chmod(mode ^ 0o111)
        refuse("mode " + name, "mode", "wrong NovaAuth provenance")
        p.chmod(mode)
        spare = temp / "held"
        p.rename(spare)
        refuse("absent " + name, "mixed paths", "wrong NovaAuth", "linked directory")
        p.symlink_to(spare)
        refuse("symlink " + name, "linked", "type", "unexpected", "link ")
        p.unlink()
        p.hardlink_to(spare)
        refuse("hardlink " + name, "type")
        p.unlink()
        spare.rename(p.with_name(p.name.upper()))
        refuse("case " + name, "mixed paths", "NovaAuth", "wrong NovaAuth", "linked directory")
        p.with_name(p.name.upper()).rename(p)
        extra = p.with_name("unexpected")
        extra.write_bytes(b"")
        refuse("extra " + name, "mixed paths", "wrong NovaAuth", "linked directory")
        extra.unlink()
        extra.mkdir()
        refuse("extra directory " + name, "mixed paths", "wrong NovaAuth", "linked directory")
        extra.rmdir()
    for other in (NAME, NAME.upper(), NAME + "/alias", "novaOS/user", PEER):
        kit = nc.sdk.pin()
        kit["files"][other] = {}
        try:
            nc.auth.distinct(lock, kit)
        except ValueError as exc:
            CHECK("overlap" in str(exc), other)
            results.append(dict(case="ownership " + other, expected="reject unit", invoked=False))
        else:
            raise ValueError(other)
    # Even a locally recomputed receipt cannot substitute a neighbour for
    # the Git object at the recorded NovaOS revision in the registry.
    p = out / PEER
    original_peer = p.read_bytes()
    p.write_bytes(original_peer + b"!")
    bad = copy.deepcopy(good)
    bad["novaAuth"]["mixed"][PEER].update(bytes=p.stat().st_size,
        blob=nc.projection.oid("blob", p.read_bytes()), sha256=nc.projection.digest(p.read_bytes()))
    receipt.write_text(json.dumps(bad))
    checksum.write_bytes(nc.receipt_digest(receipt.read_bytes()))
    refuse("forged neighbour before Make", "integrator object")
    invoke("neighbour against Git", entries["registry"], ["integrator object"])
    p.write_bytes(original_peer)
    receipt.write_bytes(raw)
    checksum.write_bytes(nc.receipt_digest(raw))
    path = out / "components/novaauth.lock.json"
    old = path.read_bytes()
    path.write_bytes(b'{"commit":"duplicate",' + old[1:])
    refuse("duplicate lock", "duplicate key")
    path.write_bytes(old)
    for name in (NAME, PEER):
        p = out / name
        p.chmod(0o600)
        refuse("non-executable mode " + name, "mode")
        p.chmod(0o644)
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
    for key in ("utils", "fs", "sdk", "kernel", "drivers", "shell", "net", "auth", "scratch"):
        cli.add_argument("--" + key, type=lambda s: Path(s).resolve(strict=True), required=True)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        print(json.dumps(exercise(args, Path(root)), indent=2, sort_keys=True))
