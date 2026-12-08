#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare two cold builds moved aside after using the very same absolute path."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import novacoreutils as nc


def read(path):
    return json.loads(path.read_bytes())


def same(a, b, label):
    if a != b:
        raise ValueError(f"Mismatch: {label}")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(old, new, first, second, *, integrated=False):
    lock = nc.sdk.pin()
    nc.verify(new / "components")
    before = read(old / "components/.novacoreutils.json")
    after = read(new / "components/.novacoreutils.json")
    if integrated:
        same(before["novaOS"], "ee372d682aa18fe2322f0659c8d142e2ecc3adb9", "03B baseline")
        nc.verify(old / "components")
        same(before["novaSDK"], after["novaSDK"], "SDK provenance")
    else:
        same(before["novaOS"], lock["source"], "baseline")
    for name in ("coreutils", "novaFS"):
        same(before[name], after[name], name)
    for name, spec in lock["files"].items():
        same(sha(old / name), spec["sha256"], name)
        same((old / name).read_bytes(), (new / name).read_bytes(), name)
        same((old / name).stat().st_mode & 0o111 != 0, spec["mode"] == "100755", name)
    a, b = [read(p / "result.json") for p in (first, second)]
    for record in (a, b):
        record.pop("seconds")
        record["host_tests"] = sorted(line.split(" finished in ")[0] for line in record["host_tests"])
        if not any("3 passed; 0 failed" in line for line in record["host_tests"]):
            raise ValueError("host tests")
    same(a, b, "SDK reports")
    same(set(a["targets"]), {"aarch64-unknown-none-softfloat", "x86_64-unknown-none"}, "targets")
    reference = read(old / "components/raccordement/novafs/retrait/evidence.json")["comparison"]["targets"]
    products = {}
    libraries = {}
    historical = {}
    for isa, items in a["targets"].items():
        arch = isa.split("-")[0]
        same(len(items), 32, isa)
        for name, expected in items.items():
            left, right = first / arch / name, second / arch / name
            same(left.read_bytes(), right.read_bytes(), name)
            same(sha(right), expected, name)
        roots = [p / "novaOS/target" / isa / "release" for p in (old, new)]
        left, right = [root / "libnova_system.rlib" for root in roots]
        same(left.read_bytes(), right.read_bytes(), isa + " workspace library")
        libraries[isa] = sha(right)
        dirs = []
        for root in roots:
            catalog, = (root / "build").glob("novaos-*/out/cli_catalog.rs")
            dirs.append(catalog.parent)
        result = {}
        for name in reference[isa]["identical"]:
            left, right = [p / name for p in (roots if name == "novaos" else dirs)]
            same(left.read_bytes(), right.read_bytes(), name)
            result[name] = sha(right)
        same(len(result), 42, isa)
        products[isa] = result
        historical[isa] = sorted(n for n, h in result.items() if h != reference[isa]["identical"][n])
    return dict(baseline=before, connected=after, sdk=a, products=products, workspace_libraries=libraries,
                differences_from_fixed_02C_path=historical)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--integrated", action="store_true", help="Compare against integrated lot 03B")
    for name in ("old", "new", "first", "second"):
        cli.add_argument(name, type=Path)
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2, sort_keys=True))
