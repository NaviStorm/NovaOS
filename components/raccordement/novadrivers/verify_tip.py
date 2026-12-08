#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that the report revision only adds documentation and evidence to the tested tree."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import TECH, HERE, check, digest, nc, read

ROOT = HERE.parents[2]
REPORT = HERE.relative_to(ROOT).as_posix() + "/"
DOCS = {"README.md", "novaOS/AGENTS.md", "components/raccordement/README.md",
        "components/raccordement/README.en.md"}


def listing(repo, revision):
    return {n: spec.split() for spec, n in (row.split("\t", 1) for row in
            nc.git(repo, "ls-tree", "-rz", revision).decode().split("\0") if row)}


def verify(root):
    nc.verify(root / "components")
    name = "components/.novacoreutils.json"
    old = read(HERE / "receipt.json")
    new = read(root / name)
    revision = new.pop("novaOS")
    check(old.pop("novaOS") == TECH and old == new, "different suppliers or mixed directories")
    nc.git(ROOT, "merge-base", "--is-ancestor", TECH, revision)
    a, b = listing(ROOT, TECH), listing(ROOT, revision)
    changed = {n for n in a.keys() | b.keys() if a.get(n) != b.get(n)}
    check(DOCS <= changed and all(n in b and (n in DOCS or n.startswith(REPORT)) for n in changed),
          "unexpected final delta")
    imported = {}
    for pin in (nc.sdk.pin(), nc.kernel.pin(), nc.drivers.pin()):
        for n, row in pin["files"].items():
            check(n not in imported, n)
            imported[n] = [row["mode"], "blob", row["blob"]]
    expected = b | imported
    for n, (mode, kind, oid) in expected.items():
        p = root / n
        check(kind == "blob" and p.resolve(strict=True) == p and p.is_file(), n)
        check(nc.projection.oid("blob", p.read_bytes()) == oid and
              bool(p.stat().st_mode & 0o111) == (mode == "100755"), n)
    extra = {p.relative_to(root).as_posix() for p in root.rglob("*") if not p.is_dir()} - expected.keys()
    check(all(n in (name, "components/.novacoreutils.sha256") or
              n.startswith(("components/coreutils/", "novaFS/")) for n in extra), "unexpected extra")
    manifest = root / REPORT / "SHA256SUMS"
    seen = set()
    for line in manifest.read_text().splitlines():
        value, path = line.split("  ", 1)
        check(path in b and path not in seen and digest((root / path).read_bytes()) == value, path)
        seen.add(path)
    check(changed - {REPORT + "SHA256SUMS"} <= seen, "incomplete manifest")
    print(revision, nc.git(ROOT, "rev-parse", revision + "^{tree}").decode().strip(),
          len(changed), "documentation/evidence changes,", len(expected), "Git paths,",
          len(seen), "manifest entries", digest(manifest.read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("fresh_assembly", type=Path)
    verify(cli.parse_args().fresh_assembly.resolve(strict=True))
