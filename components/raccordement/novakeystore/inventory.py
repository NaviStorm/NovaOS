#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Inventory static references at the public baseline. No historical campaign is run."""
import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess as sp
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc

if not __debug__:
    raise SystemExit("Assertions required")
BASE = "23a80e9e43ec57871b0205628e01f20d03eb3257"
PUBLIC = "https://github.com/NaviStorm/NovaOS/blob/" + BASE + "/"
API = nc.keystore.API
DOCS = nc.keystore.FILES


def grep(repo, rev, pattern):
    p = sp.run(["git", "-C", repo, "grep", "-Ilz", "-E", pattern, rev, "--"],
               env=nc.ENV, capture_output=True)
    assert p.returncode in (0, 1) and not p.stderr
    return sorted(item.decode().split(":", 1)[1] for item in p.stdout.split(b"\0")[:-1])


def read(repo, rev, path):
    return nc.git(repo, "cat-file", "blob", rev + ":" + path)


def notes(repo, rev, owner):
    items = {}
    for path in grep(repo, rev, "novakeystore/contrat"):
        raw = read(repo, rev, path)
        refs = []
        for number, line in enumerate(raw.decode().splitlines(), 1):
            if path.endswith(".md"):
                for link in re.findall(r"\]\(([^)]*novakeystore/contrat[^)]*)\)", line):
                    local, _, anchor = link.partition("#")
                    prefix = "novaFS/" if owner == "NovaFS" else ""
                    dest = posixpath.normpath(posixpath.join(prefix + posixpath.dirname(path), local))
                    assert dest in DOCS and not anchor
                    nc.projection.match(dest, nc.keystore.pin()["files"][dest], read(ROOT, BASE, dest))
                    refs.append(dict(line=number, link=link, assembled=dest, public=PUBLIC + dest))
        kind = "historical-record"
        if refs:
            kind = "navigation"
        elif path.startswith(API + "reference/"):
            kind = "generated-text"
        elif path.endswith(".csv"):
            kind = "registry" if path == API + "registre.csv" else "historical-catalogue"
        items[path] = dict(sha256=hashlib.sha256(raw).hexdigest(), kind=kind, links=refs,
                           occurrences=raw.count(b"novakeystore/contrat"))
        if owner == "NovaOS":
            items[path]["context"] = PUBLIC + path
    return items


def inventory(repos):
    primary = notes(ROOT, BASE, "NovaOS")
    # Positive SHA matches are evidence leads. A missing match gives no permission to edit.
    by_hash = {row["sha256"]: path for path, row in primary.items()}
    for path, row in primary.items():
        row["sha_mentions"] = []
    for path in grep(ROOT, BASE, "|".join(sorted(by_hash))):
        data = read(ROOT, BASE, path)
        for key, subject in by_hash.items():
            if key.encode() in data:
                primary[subject]["sha_mentions"].append(path)
    suppliers = {}
    for name in ("CoreUtils", "FS", "SDK", "Kernel", "Drivers", "Shell", "Net", "Auth"):
        lock = json.loads(read(ROOT, BASE, "components/nova" + name.lower() + ".lock.json"))
        rev = lock["trees"]["coreutils"]["commit"] if name == "CoreUtils" else lock["commit"]
        repo = repos / ("Nova" + name)
        suppliers[name] = dict(commit=rev, references=notes(repo, rev, "Nova" + name))
        if name == "CoreUtils":
            cut = lock["trees"]["cut"]["commit"]
            suppliers["CUT"] = dict(commit=cut, references=notes(repo, cut, "NovaCoreUtils"))
    calls = grep(ROOT, BASE, r"registre\.csv|controle_api_publiques|registre_api_publiques|"
                 r"catalogue_api_externes|cycles_catalogue|check_sdk_registry|novakeystore")
    scripts = [p for p in calls if p.endswith((".py", ".sh")) or Path(p).name == "Makefile"]
    decisions = {}
    for path, row in nc.keystore.pin()["files"].items():
        nc.projection.match(path, row, read(ROOT, BASE, path))
        readers = ["novaOS/tests/registre_api_publiques.py"]
        if path.endswith(".fr.md"):
            readers.append("novaOS/scripts/controle_api_publiques.py (registre.csv evidence)")
        decisions[path] = dict(**row, public=PUBLIC + path, direct=readers,
                               checked="components/check_sdk_registry.py", action="retain in 09B",
                               review="09C only after restoration, navigation and suspended-reader review",
                               navigation=[p for p, item in primary.items()
                                           if any(x["assembled"] == path for x in item["links"])])
    return dict(base=BASE, provider=nc.keystore.pin()["commit"], decisions=decisions,
                integrator=primary, suppliers=suppliers, static_script_leads=scripts,
                historical_catalogue=nc.keystore.ANCHOR,
                limits="Literal paths and digest hits are leads. Preserve prior evidence at its own commit.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repos", type=Path)
    print(json.dumps(inventory(cli.parse_args().repos.resolve(strict=True)), indent=2, sort_keys=True))
