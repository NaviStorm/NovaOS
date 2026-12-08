#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Relate the pinned files to depfiles and separately labelled static leads."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import novacoreutils as nc

BASE = "f1b0373a5811287064add8238c3b1483e42e60bd"
PATTERN = re.compile(r"(?:\bkernel[/\"']|diagnostic-5[uw]|topologie5i|novaos[-_]vtd[-_]multi)")
CURRENT = {"novaOS/Makefile", "components/check_sdk_registry.py", "components/novacoreutils.py",
           "components/novakernel_source.py", "novaOS/tests/abi_registre.py",
           "novaOS/boot/diagnostic-5w/construire.sh", "novaOS/tests/materiel_modeles.py"}


def classify(name, text):
    if name in CURRENT:
        return "current"
    if name.endswith((".md", ".txt")):
        return "documentation"
    if name.startswith(("novaOS/docs/validation/", "distribution/")):
        return "historical-evidence"
    if re.search(r"\bgit\b.{0,64}\b(?:archive|ls-files|show|rev-parse|worktree)\b", text):
        return "review-git-context"
    return "profile-or-tool-review"


def tree(repo, rev):
    return {path.decode(): spec.decode().split() for spec, path in
            (entry.split(b"\t", 1) for entry in nc.git(repo, "ls-tree", "-rz", rev).split(b"\0") if entry)}


def audit(root, kernel, comparison):
    nc.verify(root / "components")
    lock = nc.kernel.pin()
    files = lock["files"]
    sdk = nc.sdk.pin()["files"]
    report = json.loads(comparison.read_bytes())
    receipt = json.loads((root / "components/.novacoreutils.json").read_bytes())
    nc.require(receipt == report["receipt"], "comparison revision")
    current = tree(nc.HERE.parent, receipt["novaOS"])
    baseline = tree(nc.HERE.parent, BASE)
    projected = tree(kernel, lock["projection"])
    delivered = tree(kernel, lock["commit"])
    targets = report["targets"] | report["extra"]
    rows = {}
    for name, row in files.items():
        spec = [row["mode"], "blob", row["blob"]]
        nc.require(all(t[name] == spec for t in (current, baseline, projected, delivered)), name)
        rows[name] = dict(**row, decision="retain-04B", restoration="base + projection + delivery",
                          depfiles=sorted(k for k, v in targets.items() if name in v["inputs"]),
                          selector_index=name.endswith((".rs", ".S", ".s")), mentions=[])
    leads = {}
    for directory, dirs, names in os.walk(root):
        d = Path(directory)
        dirs[:] = [n for n in dirs if (d / n).relative_to(root).as_posix()
                   not in ("novaOS/target", "novaOS/build")]
        for filename in names:
            p = d / filename
            name = p.relative_to(root).as_posix()
            if name in files or (p.suffix not in (".rs", ".S", ".s", ".py", ".sh", ".toml", ".c",
                                                 ".h", ".md", ".txt", ".ld") and filename != "Makefile"):
                continue
            text = p.read_text(errors="replace")
            hits = [(i, s) for i, s in enumerate(text.splitlines(), 1) if PATTERN.search(s)]
            if not hits and name not in CURRENT:
                continue
            leads[name] = dict(category=classify(name, text), lines=[i for i, _ in hits],
                               origin="SDK" if name in sdk else "NovaOS" if name in current else "other-import")
            if hits:
                for target, row in rows.items():
                    short = target.removeprefix("novaOS/")
                    if short.startswith("boot/"):
                        short = short.removeprefix("boot/")
                    if short in text:
                        row["mentions"].append(name)
    for row in rows.values():
        row["mentions"].sort()
    return dict(base=BASE, revision=receipt["novaOS"], files=rows, leads=leads,
                notices_checked_only=lock["notices"], delivery=lock["commit"], projection=lock["projection"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "kernel", "comparison"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    print(json.dumps(audit(args.assembly, args.kernel, args.comparison), indent=2, sort_keys=True))
