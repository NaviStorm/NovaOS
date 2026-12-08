#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reconcile the published inputs with the build and the independent empty-blob fixture."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare as c

HERE = Path(__file__).resolve().parent
BUILT = "56cc1a5f4c15550b52aa7d042703c7827fd6c498"


def tree(repo, rev):
    rows = {}
    for entry in c.nc.git(repo, "ls-tree", "-rz", rev).decode().split("\0")[:-1]:
        info, path = entry.split("\t", 1)
        rows[path] = info
    return rows


def verify(args):
    git = c.nc.git
    tip = git(c.ROOT, "rev-parse", "HEAD").decode().strip()
    git(c.ROOT, "merge-base", "--is-ancestor", c.BASE, BUILT)
    git(c.ROOT, "merge-base", "--is-ancestor", BUILT, tip)
    expected = c.read(HERE / "evidence/comparison.json")
    c.check(expected["revision"] == BUILT and c.compare(args) == expected, "technical build")
    origin = c.read(args.origin)
    lock = c.nc.net.pin()
    c.check(origin["revision"] == tip and origin["stderr_bytes"] == 0 and
            sorted(origin["omitted"]) == sorted(r["blob"] for r in lock["files"].values()), "fixture")
    _, _, final, report = c.setup(args.reference, args.final, args.net)
    c.check(report["revision"] == tip and report["receipt"] == origin["receipt_sha256"], "final provenance")
    before, built, after = [tree(c.ROOT, rev) for rev in (c.BASE, BUILT, tip)]
    foundation = tree(args.net, c.NET)
    c.check(before.keys() <= after.keys(), "unexpected withdrawal")
    for path in lock["files"] | lock["notices"]:
        c.check(before[path] == built[path] == after[path] == foundation[path], path)
        p = c.ROOT / path
        c.check(p.is_file() and not p.is_symlink() and not (p.stat().st_mode & 0o111)
                and p.read_bytes() == c.blob(c.ROOT, tip, path), path)
    for path in report["locks"]:
        if path != "components/novanet.lock.json":
            c.check(before[path] == after[path], path)
    for path in after:
        if before.get(path) != after[path]:
            c.check(path in c.TECH | c.GUIDES or path.startswith(c.PREFIX), path)
    # Restrict post-build changes to proof files and guides. In particular
    # recipes.py is production code even though it lives beside the evidence.
    allowed = c.GUIDES | {p for p in after if p.startswith(c.PREFIX) and p not in c.TECH}
    c.check(built.keys() <= after.keys(), "post-build deletion")
    c.check(all(built.get(p) == after[p] for p in after if p not in allowed), "post-build input")
    changes = c.delta(c.sources(args.assembly), final)
    c.check(changes.keys() <= allowed | {c.SUM}, "changed assembly inputs")
    receipts = []
    for folder, rev in ((args.assembly, BUILT), (args.final, tip)):
        receipt = c.read(folder / c.RECEIPT)
        c.check(receipt.pop("novaOS") == receipt["novaNet"].pop("novaOS") == rev, "receipt revision")
        receipts.append(receipt)
    c.check(receipts[0] == receipts[1], "provider receipts")
    manifest = c.PREFIX + "SHA256SUMS"
    wanted = allowed.union(c.TECH, report["locks"]) - {manifest}
    rows = c.blob(c.ROOT, tip, manifest).decode().splitlines()
    c.check(len(rows) == len(wanted), "manifest size")
    for line in rows:
        digest, path = line.split("  ", 1)
        c.check(path in wanted and digest == c.sha(c.ROOT / path) == c.sha(args.final / path)
                == c.digest(c.blob(c.ROOT, tip, path)), path)
        wanted.remove(path)
    c.check(not wanted, "incomplete manifest")
    return dict(revision=tip, tree=git(c.ROOT, "rev-parse", tip + "^{tree}").decode().strip(),
                built=BUILT, manifest=c.sha(c.ROOT / manifest), entries=len(rows),
                assembly=report["after"], receipt=report["receipt"], post_build=changes)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "assembly", "net", "shell", "readers", "final", "origin"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    print(json.dumps(verify(cli.parse_args()), indent=2, sort_keys=True))
