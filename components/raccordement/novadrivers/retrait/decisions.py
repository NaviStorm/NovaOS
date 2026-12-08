#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Replay object and reader checks. Independent media inspection is recorded separately."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess

from navigation import BASE, HERE, ROOT, blob, check, git, href

ROUTES = {
    "source-or-recipe": "same path in checked assembly, including shared modules and test inputs",
    "signed-package-or-public-vector": "original bytes, public keys and historical payload checked in vectors.json",
    "review-attributes-with-package": "identical Git archive and effective attributes in export.json",
    "documentation-and-relative-links": "provider original and historical context in index.md",
}


def recipe(name, row):
    lines = blob(name).decode().splitlines()
    hints = {str(i): lines[i-1].strip() for i in row["git_lines"]}
    if row["route"] == "checked-assembly":
        route = "checked assembly, use run for direct tools"
    elif name.endswith("/identifiants.py"):
        route = "assembly plus the separate pinned Linux Git input"
    elif hints:
        route = "historical Git context, retain the original campaign revision and patches"
    elif name.endswith("/generer.py"):
        route = "historical generator only, never overwrite a supplied vector"
    elif name.endswith("/catalogue-pilotes/qualifier.py"):
        route = "assembly via run with private target, historical measurements stay pinned"
    elif name.endswith(("/politique_ovmf.py", "/secure_boot.py", "/test_politique_ovmf.py")):
        route = "firmware policy helper, retain calling campaign and paths"
    elif name.endswith("/ethernet_pci/construire.py"):
        route = "historical bench requires sibling OS-build and its own space checks"
    elif "/vtd_natif/" in name:
        route = "model sources in assembly, run from that tree, original evidence stays pinned"
    else:
        route = "campaign helper, use its original revision, layout and profile for replay"
    return dict(access=route, git_hints=hints, inspect_at_05B=href(name))


def listing(repo, revision):
    raw = subprocess.check_output(["git", "--no-replace-objects", "-C", repo,
                                   "ls-tree", "-rz", revision])
    return {path: meta.split() for meta, path in
            (row.split("\t", 1) for row in raw.decode().split("\0") if row)}


def decisions(repo):
    lock = json.loads(blob("components/novadrivers.lock.json"))
    original = json.loads(blob("components/raccordement/novadrivers/consumers.json"))
    files = lock["files"]
    check(files.keys() == original["files"].keys(), "05B paths")
    old, provider, projection = (listing(ROOT, BASE), listing(repo, lock["commit"]),
                                 listing(repo, lock["projection"]))
    recipes = {n: dict(location="assembly import" if n in files else "integrator",
                       **recipe(n, r)) for n, r in original["recipes"].items()}
    check(len(recipes) == 62 and sum(bool(r["git_hints"]) for r in recipes.values()) == 28, "recipes")
    result = {}
    for n, r in files.items():
        prev = original["files"][n]
        check(old[n] == provider[n] == projection[n] == [r["mode"], "blob", r["blob"]], n)
        raw = blob(n)
        restored = subprocess.check_output(["git", "--no-replace-objects", "-C", repo,
                                            "cat-file", "blob", r["blob"]])
        check(restored == raw and hashlib.sha256(raw).hexdigest() == r["sha256"]
              and len(raw) == r["bytes"] and all(prev[k] == v for k, v in r.items()), n)
        group = prev["next_review"]
        result[n] = dict(**r, decision="remove", reason=ROUTES[group], group=group,
                         restore="05A restored release, same path and Git blob", historical=href(n),
                         recipe=recipes.get(n), **{k: prev[k] for k in (
                             "direct_candidates", "indirect_candidates", "observed_05A", "links")})
    kept = {}
    for n, row in original["keep_outside_import"].items():
        check(n not in result and old[n] == [row["mode"], "blob", row["blob"]]
              and (ROOT / n).read_bytes() == blob(n)
              and hashlib.sha256(blob(n)).hexdigest() == row["sha256"], n)
        kept[n] = dict(decision="keep", **row)
    counts = Counter(r["group"] for r in result.values())
    check(counts == original["counts"] and len(kept) == 4, "scope")
    return dict(base=BASE, driver_commit=lock["commit"], projection=lock["projection"],
                source_matrix=href("components/raccordement/novadrivers/consumers.json"),
                counts=counts, remove=result, keep=kept, blocked=[], recipes=recipes)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("drivers", type=Path)
    print(json.dumps(decisions(cli.parse_args().drivers), sort_keys=True, indent=2))
