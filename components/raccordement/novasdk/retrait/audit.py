#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the exact withdrawal set, recoverability and the imported tree."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import novacoreutils as nc

BASE = "ee372d682aa18fe2322f0659c8d142e2ecc3adb9"
ROOT = nc.HERE.parent


def entries(repo, revision):
    result = {}
    for entry in nc.git(repo, "ls-tree", "-rz", revision).split(b"\0"):
        if entry:
            spec, path = entry.split(b"\t", 1)
            result[path.decode()] = spec.decode()
    return result


def audit(restored, assembly, before):
    kit = nc.sdk.pin()
    rows = json.loads((HERE / "files.json").read_bytes())
    nc.require(rows.keys() == kit["files"].keys(), "Incomplete decision register")
    original = entries(ROOT, BASE)
    saved = entries(restored, kit["commit"])
    current = entries(ROOT, "HEAD")
    if assembly:
        nc.verify(assembly / "components")
        receipt = json.loads((assembly / "components/.novacoreutils.json").read_bytes())
        nc.require(receipt["novaOS"] == nc.git(ROOT, "rev-parse", "HEAD").decode().strip(), "Wrong export")
    count = 0
    for name, row in rows.items():
        spec = kit["files"][name]
        entry = f"{spec['mode']} blob {spec['blob']}"
        nc.require(original[name] == saved[name] == entry and row["source"] == spec, name)
        data = nc.git(restored, "cat-file", "blob", spec["blob"])
        nc.require(hashlib.sha256(data).hexdigest() == spec["sha256"], name)
        nc.require(row["decision"] in ("remove", "keep"), name)
        remove = row["decision"] == "remove"
        count += remove
        local = ROOT / name
        if remove and not before:
            nc.require(name not in current and not local.exists() and not local.is_symlink(), name)
        else:
            nc.require(current[name].split()[:2] == entry.split()[:2], name)
            nc.require(stat.S_ISREG(local.lstat().st_mode), name)
            nc.require(bool(local.stat().st_mode & 0o111) == (spec["mode"] == "100755"), name)
            if before or not name.endswith(".md"):
                nc.require(current[name] == entry and local.read_bytes() == data, name)
        if assembly:
            nc.require((assembly / name).read_bytes() == data, name)
    print(f"Verified {len(rows)} restored inputs, {count} withdrawals, {len(rows)-count} retained")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("restored", type=Path, help="Repository restored from the independent SDK backup")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--before", action="store_true")
    mode.add_argument("--assembly", type=Path)
    args = cli.parse_args()
    audit(args.restored, args.assembly, args.before)
