#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the exact committed candidate using an unused, freshly assembled tree."""
import argparse
import json
from pathlib import Path
import re

from navigation import BASE, HERE, ROOT, blob, check, git, scan
from decisions import listing, decisions
from products import compare, digest, REL
from verify_vectors import verify as vectors
from check_export import verify as attributes

TECH = "a863a01b669991e73988872da5eaa3acf41ba210"


def read(name):
    return json.loads((HERE / name).read_bytes())


def check_export_record(observed, expected_bytes):
    # Compare exactly what check_export.py publishes, including the final LF.
    encoded = (json.dumps(observed, indent=2, sort_keys=True) + "\n").encode()
    check(encoded == expected_bytes, "archive and attributes")


def verify(provider, before, after, scratch):
    rev = git("rev-parse", "HEAD").decode().strip()
    git("merge-base", "--is-ancestor", TECH, rev)
    base, tested, tip = [listing(ROOT, r) for r in (BASE, TECH, rev)]
    files = read("files.json")
    check(decisions(provider) == files, "decisions")
    check(base.keys() - tip.keys() == files["remove"].keys(), "withdrawals")
    check(not any((ROOT / n).exists() or (ROOT / n).is_symlink() for n in files["remove"]),
          "unexpected historical copy in checkout")
    for n in files["keep"]:
        check(base[n] == tip[n], n)
    final_delta = {n for n in tested.keys() | tip.keys() if tested.get(n) != tip.get(n)}
    check(all(n in tip and n.startswith(REL + "/") and
              Path(n).suffix in ("", ".py", ".txt", ".json", ".md") for n in final_delta),
          "post-test scope")
    name = REL + "/SHA256SUMS"
    manifest = blob(name, rev)
    seen = set()
    for line in manifest.decode().splitlines():
        value, path = line.split("  ", 1)
        check(path in tip and path not in seen and path != name, path)
        check(digest(blob(path, rev)) == value and digest((ROOT / path).read_bytes()) == value, path)
        seen.add(path)
    check({n for n in tip if tip[n] != base.get(n)} - {name} <= seen, "manifest coverage")
    links, index, edits = scan()
    check(links == read("links.json") and index == (HERE / "index.md").read_text(), "navigation")
    for n, text in edits.items():
        check(blob(n, rev) == text.encode(), n)
    for page in HERE.glob("*.md"):
        for target in re.findall(r"\]\(([^) ]+)\)", page.read_text()):
            if target.startswith(("https://", "#")):
                continue
            path = (page.parent / target.split("#")[0]).resolve(strict=True)
            check(path.relative_to(ROOT).as_posix() in tip, target)
    check(vectors(after) == read("vectors.json"), "signed examples")
    check_export_record(attributes(provider, after, scratch), (HERE / "export.json").read_bytes())
    actual, earlier = compare(provider, before, after), read("comparison.json")
    check(actual.pop("revision") == rev and earlier.pop("revision") == TECH, "receipts")
    actual.pop("receipt_05C")
    earlier.pop("receipt_05C")
    check(set(actual.pop("changed")) ^ set(earlier.pop("changed")) <= final_delta, "unexpected inputs")
    check(actual == earlier, "comparison")
    print(json.dumps(dict(commit=rev, tree=git("rev-parse", rev + "^{tree}").decode().strip(),
                          manifest=digest(manifest), verified=len(seen), removed=len(files["remove"]),
                          retained=len(files["keep"]), architectures=sorted(actual["architectures"])),
                     sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("provider", "before", "after", "scratch"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    verify(**vars(cli.parse_args()))
