#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check whether recorded 05A/B binary comparisons apply to two fresh source assemblies."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

from navigation import BASE, HERE, ROOT, blob, check, git, LIVE
from decisions import listing

sys.path.insert(0, str(HERE.parent))
import compare as previous

nc = previous.nc
MANIFEST = "b622d5ba526b554f607569c7a49c4914bf647791faa3eaac4ad0d11729d2f4b1"
REL = HERE.relative_to(ROOT).as_posix()
OLD = HERE.parent.relative_to(ROOT).as_posix()
CHECKS = {OLD + "/test_assembly.py", "components/test_novacoreutils.py"}
DOCS = LIVE | {"README.md", "novaOS/AGENTS.md", "components/raccordement/README.md",
               "components/raccordement/README.en.md"}
SUM = "components/.novacoreutils.sha256"


def digest(data):
    return sha256(data).hexdigest()


def summary(rows):
    return dict(count=len(rows), sha256=digest(json.dumps(rows, sort_keys=True).encode()))


def prior_manifest():
    data = blob(OLD + "/SHA256SUMS")
    check(digest(data) == MANIFEST, "05B manifest")
    seen = set()
    for line in data.decode().splitlines():
        value, name = line.split("  ", 1)
        check(name not in seen and digest(blob(name)) == value, name)
        seen.add(name)
    check(len(seen) == 36 and OLD + "/comparison.json" in seen, "05B coverage")


def scan(root, rev, tracked):
    nc.verify(root / "components")
    imports = {}
    for pin in (nc.sdk.pin(), nc.kernel.pin(), nc.drivers.pin()):
        for n, r in pin["files"].items():
            check(n not in imports, n)
            imports[n] = [r["mode"], "blob", r["blob"]]
    expected = tracked | imports
    actual = {}
    for p in root.rglob("*"):
        n = p.relative_to(root).as_posix()
        check(not p.is_symlink(), n)
        if p.is_dir():
            continue
        check(p.is_file(), n)
        raw = p.read_bytes()
        mode = "100755" if p.stat().st_mode & 0o111 else "100644"
        if n in expected:
            check(expected[n] == [mode, "blob", nc.projection.oid("blob", raw)], n)
        else:
            check(n in (SUM, previous.RECEIPT) or n.startswith(("components/coreutils/", "novaFS/")), n)
        if n != previous.RECEIPT:
            actual[n] = [mode, digest(raw)]
    check(not (expected.keys() - actual.keys()), "incomplete assembly")
    receipt = previous.read(root / previous.RECEIPT)
    check(receipt.pop("novaOS") == rev, "wrong revision")
    return actual, receipt


def compare(provider, before, after):
    prior_manifest()
    lock, old = previous.evidence(provider)
    a = old("comparison")
    b = json.loads(blob(OLD + "/comparison.json"))
    graph = old("consumers")
    provenance = old("provenance")
    rev = previous.read(after / previous.RECEIPT)["novaOS"]
    git("merge-base", "--is-ancestor", BASE, rev)
    base, candidate = listing(ROOT, BASE), listing(ROOT, rev)
    check(base.keys() - candidate.keys() == lock["files"].keys()
          and not candidate.keys() & lock["files"].keys(), "removal scope")
    check(not (candidate.keys() - base.keys()) - {n for n in candidate if n.startswith(REL + "/")},
          "additional integration paths")
    left, first = scan(before, BASE, base)
    right, last = scan(after, rev, candidate)
    recorded = json.loads(blob(OLD + "/receipt.json"))
    check(recorded.pop("novaOS") == previous.TECH and first == last == recorded, "supplier receipts")
    delta = {n for n in left.keys() | right.keys() if left.get(n) != right.get(n)}
    check({n for n in delta if not n.startswith(REL + "/")} == CHECKS | DOCS | {SUM}, "assembly delta")
    for n, row in (lock["files"] | lock["notices"] | graph["external"]).items():
        check(left[n] == right[n] and left[n][1] == row["sha256"], n)
    check(a["projection"] == lock["projection"] and b["delivery"] == lock["commit"]
          and b["manifest"] == lock["manifest_sha256"] and b["before"] == a["inputs"]
          and b["ordinary"] == a["ordinary"]["targets"] and b["witnesses"] == a["witness"]
          and b["actors"] == old("manager") and b["reused_05A"]["host"] == a["host_test_binaries"]
          and b["reused_05A"]["previous_model_runs"] == a["models"]
          and b["extra_5W"] == a["efi"]["sha256"]
          and b["direct"]["package_elf"] == provenance["payload"], "evidence lineage")
    for n, value in a["ordinary"]["inputs"].items():
        check(left[n][1] == value, n)
    for tool, field, flag in (("rustc", "compiler", "-Vv"), ("cargo", "cargo", "-V")):
        version = subprocess.check_output(["rustup", "run", "stable", tool, flag], text=True)
        check(version == a["models"][field], tool)
    cache = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")) / "registry/cache"
    for name, row in provenance["crates"].items():
        check(any(digest(p.read_bytes()) == row["sha256"] for p in cache.glob("*/" + name + ".crate")), name)
    check(len(provenance["crates"]) == b["crates"] == 70, "cache")
    results = {}
    for target, ordinary in b["ordinary"].items():
        arch = target.split("-")[0]
        actors = b["actors"][target]["products"]
        witnesses = b["witnesses"][target]
        models = a["models"]["targets"][arch]["sha256"]
        host = {n: h for n, h in a["host_test_binaries"].items() if n.startswith(arch + "/")}
        check(models == b["direct"]["models"][arch], arch)
        paths = set(ordinary["inputs"]) | set(a["ordinary"]["inputs"]) | set(graph["external"])
        if arch == "x86_64":
            paths.update(a["efi"]["inputs"])
        for product in [*actors.values(), *witnesses.values()]:
            paths.update(product["inputs"])
        for name, inputs in graph["cargo_project_inputs"].items():
            if name.startswith(arch + "/"):
                paths.update(inputs)
        sources, generated = {}, {}
        for n in sorted(paths):
            if n.startswith("novaOS/target/" + target + "/release/build/"):
                generated[n] = ordinary["sha256"][Path(n).name]
                continue
            keys = [n] if n in left else [k for k in left if k.startswith(n + "/")]
            check(keys and (n in left or set(keys) == {k for k in right if k.startswith(n + "/")}), n)
            for k in keys:
                check(left[k] == right[k], k)
                sources[k] = left[k]
        totals = dict(ordinary=len(ordinary["sha256"]), witnesses=len(witnesses), actors=len(actors))
        check(b["targets"][arch] == dict(kernel=ordinary["sha256"]["novaos"], paired=totals,
              rebuilt_against_05A=len(models), reused_host=len(host)), target)
        results[arch] = dict(inputs=summary(sources), generated_from_05B=generated,
                             paired=totals, kernel=ordinary["sha256"]["novaos"],
                             models_05B=len(models), host_05A=len(host))
    comparable = {k: v for k, v in left.items() if k not in delta}
    return dict(base=BASE, revision=rev, manifest_05B=MANIFEST, manifest_05A=lock["manifest_sha256"],
                receipt_05C=digest((after / previous.RECEIPT).read_bytes()),
                unchanged=summary(comparable), changed=sorted(delta), architectures=results,
                crates=b["crates"], mixed=len(graph["external"]), extra_5W=b["extra_5W"],
                evidence="Historical product hashes only. No binary rebuilt in 05C.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("provider", "before", "after"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2, sort_keys=True))
