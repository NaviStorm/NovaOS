#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare two complete cold builds and optionally check the lot 01B build path."""
import argparse
import filecmp
import hashlib
import json
from pathlib import Path
import sys
import tomllib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import novacoreutils as nc
import novafs_source as fs


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def products(root, target, expected):
    release = root / "novaOS/target" / target / "release"
    candidates = list(release.glob("build/novaos-*/out/storage-service.bin"))
    nc.require(len(candidates) == 1, f"Use a fresh build for {target}")
    out = candidates[0].parent
    files = {p.name: p for p in out.iterdir() if p.is_file()}
    files["novaos"] = release / "novaos"
    nc.require(set(files) == set(expected), f"Unexpected product set for {target}")
    return files


def pair(before, after):
    nc.require(filecmp.cmp(before, after, shallow=False), f"Binary mismatch at {after}")
    digest = sha(after)
    nc.require(sha(before) == digest, f"Digest mismatch at {after}")
    return digest


def compare(before, after, historical):
    nc.require(before != after, "Two independent builds required")
    old = json.loads((HERE.parent / "evidence.json").read_text())["identical_sha256"]
    nc.verify(after / "components")
    fs.check(before / "novaFS", fs.pin(), built=True)
    for root in (before, after):
        calls = tomllib.loads((root / "novaOS/abi/syscalls.toml").read_text())["call"]
        nc.require(len(calls) == 48, "Unexpected ABI selector count")
    result = {"abi_selectors": 48, "targets": {}, "darwin": {}}
    for target, expected in old.items():
        a = products(before, target, expected)
        b = products(after, target, expected)
        hashes = {n: pair(a[n], b[n]) for n in a}
        row = {"identical": hashes, "different_from_lot01b_at_new_path": sorted(
            n for n in hashes if hashes[n] != expected[n])}
        if historical:
            nc.verify(historical / "components", cut=True)
            actual = {n: sha(p) for n, p in products(historical, target, expected).items()}
            row["lot01b_at_original_path"] = actual
            row["remaining_differences"] = sorted(n for n in actual if actual[n] != expected[n])
        result["targets"][target] = row
    for target in ("aarch64-apple-darwin", "x86_64-apple-darwin"):
        for name in ("novafs", "novafs-bench"):
            path = Path("novaFS/target") / target / "release" / name
            result["darwin"][target + "/" + name] = pair(before / path, after / path)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--historical", type=Path)
    args = parser.parse_args()
    report = compare(args.before.resolve(), args.after.resolve(), args.historical)
    print(json.dumps(report, indent=2, sort_keys=True))
    if any(row.get("remaining_differences") for row in report["targets"].values()):
        raise SystemExit("Lot 01B identity not established. See the reported differences.")
