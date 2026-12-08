#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read the committed 08B series. Validate its exact change set, evidence and retained sources."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import AREA, BASE, GATES, ROOT, TECH, VERSION, check, digest, nc


def sums(data):
    rows = [line.split("  ", 1) for line in data.decode().splitlines()]
    result = {name: h for h, name in rows}
    check(len(result) == len(rows), "duplicate manifest entry")
    return result


def entries(repo, revision, path):
    return {name: spec for spec, name in
            (row.split("\t", 1) for row in nc.git(repo, "ls-tree", "-rz", revision, "--", path)
             .decode().split("\0") if row)}


def verify(auth):
    def git(*args):
        return nc.git(ROOT, *args)

    tip = git("rev-parse", "HEAD").decode().strip()
    check(git("rev-list", "--parents", BASE + ".." + tip).decode().splitlines() ==
          [tip + " " + TECH, TECH + " " + BASE], "expected two linear commits")
    manifest = AREA + "SHA256SUMS"

    def blob(path):
        return git("show", tip + ":" + path)

    def changes(before, after):
        return set(git("diff", "--name-only", "-z", before, after).decode().split("\0")) - {""}

    gates = GATES - {"components/.novacoreutils.sha256"}
    check(changes(BASE, TECH) == gates and not gates.intersection(changes(TECH, tip)), "technical scope")
    guides = {"AGENTS.md", "novaOS/AGENTS.md", "components/raccordement/README.md",
              "components/raccordement/README.en.md"}
    rows = sums(blob(manifest))
    check(set(rows) | {manifest} == changes(BASE, tip) and manifest not in rows, "manifest scope")
    check(guides <= rows.keys() and all(p in gates | guides or p.startswith(AREA) for p in rows), "scope")
    check(not git("diff", "--diff-filter=D", "--name-only", BASE, tip), "unexpected deletion")
    for p, h in rows.items():
        check(digest(blob(p)) == h, p)

    def evidence(name):
        return json.loads(blob(AREA + "evidence/" + name + ".json"), object_pairs_hook=nc.projection.unique)

    lock = nc.auth.pin()
    check(lock["commit"] == VERSION and nc.auth.LOCK.read_bytes() == blob("components/novaauth.lock.json"), "lock")
    check(nc.git(auth, "rev-parse", VERSION + "^{tree}").decode().strip() == lock["tree"], "delivery")
    history = entries(ROOT, tip, nc.auth.ROOT)
    check(history == entries(ROOT, BASE, nc.auth.ROOT), "historical copies or neighbours changed")
    check(history.keys() == lock["files"].keys() | nc.auth.neighbours(lock), "mixed scope")
    original = entries(ROOT, tip, nc.auth.NOTICE)
    check(original == entries(ROOT, BASE, nc.auth.NOTICE), "notice")
    retained = history | original
    for p, row in (lock["files"] | lock["notices"]).items():
        check(retained[p] == row["mode"] + " blob " + row["blob"], p)
        check(blob(p) == nc.git(auth, "show", VERSION + ":" + p), p)
        nc.projection.match(p, row, blob(p))

    lock_hashes = evidence("checks")["locks"]
    check(len(lock_hashes) == 8, "eight locks")
    for name, h in lock_hashes.items():
        p = "components/" + name
        check(digest(blob(p)) == h, p)
        if name != "novaauth.lock.json":
            check(git("show", BASE + ":" + p) == blob(p), p)

    inventory = evidence("inventory")
    check(set(inventory["files"]) == lock["files"].keys() == evidence("suspended")["files"].keys()
          == evidence("historical-refs")["files"].keys(), "08C coverage")
    check(set(inventory["neighbours"]) == nc.auth.neighbours(lock), "neighbours")
    om = evidence("omission")
    check(om["revision"] == TECH and sorted(r["blob"] for r in lock["files"].values()) == om["omitted"],
          "omitted set")
    matrix = evidence("comparison")
    check(matrix["revision"] == TECH and set(matrix["owners"]) == retained.keys(), "measured tree")
    check(len(matrix["products"]) == 437 and sum(p["rebuilt"] for p in matrix["products"].values()) == 175,
          "products")
    return dict(commit=tip, tree=git("rev-parse", tip + "^{tree}").decode().strip(),
                manifest=digest(blob(manifest)), entries=len(rows), retained=len(retained))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("auth", type=Path)
    print(json.dumps(verify(cli.parse_args().auth), sort_keys=True))
