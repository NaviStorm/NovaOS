#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Relate the compiled candidate to a fresh assembly of the report tip."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from navigation import HERE, ROOT, check, git

sys.path.insert(0, str(HERE.parent))
import compare
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc


def verify(measured, final):
    comparison = json.loads((HERE / "comparison.json").read_bytes())
    tested = comparison["revision"]
    tip = git("rev-parse", "HEAD").decode().strip()
    git("merge-base", "--is-ancestor", tested, tip)
    for folder in (measured, final):
        nc.verify(folder / "components")
    name = "components/.novacoreutils.json"
    old = json.loads((measured / name).read_bytes())
    new = json.loads((final / name).read_bytes())
    check(old == comparison["receipt"] and new == dict(old, novaOS=tip), "receipt")
    paths = set(git("ls-tree", "-rz", "--name-only", tip).decode().split("\0"))
    check(not any(nc.kernel.owned(n) for n in paths), "historical copy present")
    changed = set(git("diff", "--name-only", tested, tip).decode().splitlines())
    check(all(n.startswith("components/raccordement/novakernel/retrait/") for n in changed), "scope")
    a, b = compare.sources(measured), compare.sources(final)
    delta = {n for n in a.keys() | b.keys() if a.get(n) != b.get(n)}
    check(delta == changed | {"components/.novacoreutils.sha256"}, "assembly delta")
    for n in changed:
        check((final / n).read_bytes() == git("show", tip + ":" + n), n)
    for group in (comparison["targets"] | comparison["extra"]).values():
        check(delta.isdisjoint(group["inputs"]), "changed compiler input")
    for line in (HERE / "SHA256SUMS").read_text().splitlines():
        digest, n = line.split("  ", 1)
        check(hashlib.sha256(git("show", tip + ":" + n)).hexdigest() == digest, n)
        check(hashlib.sha256((final / n).read_bytes()).hexdigest() == digest, n)
    print(json.dumps(dict(tested=tested, tip=tip, tree=git("rev-parse", "HEAD^{tree}").decode().strip(),
                          changed=sorted(delta), paths=len(b)), indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("measured", "final"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    verify(**vars(cli.parse_args()))
