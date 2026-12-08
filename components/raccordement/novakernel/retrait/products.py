#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare cold builds made at the same path and verify the link to 04B evidence."""
import argparse
import json
from pathlib import Path
import sys

from navigation import BASE, HERE, ROOT, check

sys.path.insert(0, str(HERE.parent))
import compare as prior
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc


def measure(before, after, original):
    nc.verify(after / "components")
    lock = nc.kernel.pin()
    receipt = Path("components/.novacoreutils.json")
    old = json.loads((before / receipt).read_bytes())
    new = json.loads((after / receipt).read_bytes())
    revision = new["novaOS"]
    check(old["novaOS"] == BASE and dict(new, novaOS=BASE) == old, "component pins")
    check(nc.git(ROOT, "merge-base", "--is-ancestor", BASE, revision) == b"", "ancestry")
    tracked = set(nc.git(ROOT, "ls-tree", "-rz", "--name-only", revision).decode().split("\0"))
    check(not any(nc.kernel.owned(n) for n in tracked), "residual Kernel copy")
    a, b = prior.sources(before), prior.sources(after)
    for n, row in (lock["files"] | lock["notices"]).items():
        check(a[n] == b[n] == [row["mode"], row["sha256"]], n)
    changed = {n for n in a.keys() | b.keys() if a.get(n) != b.get(n)}
    allowed = {"components/.novacoreutils.sha256", "components/novacoreutils.py",
               "components/test_novacoreutils.py", "novaOS/boot/diagnostic-5e/construire.sh",
               "novaOS/boot/diagnostic-5e/regression.sh"}
    for n in changed:
        check(n in allowed or n.endswith(".md") or n.startswith("components/raccordement/novakernel/retrait/"), n)
    check(a.keys() <= b.keys(), "missing assembled paths")
    control = json.loads((HERE.parent / "comparison.json").read_bytes())
    result = prior.compare(before, after, original)
    result["extra"] = prior.extra(before, after, original)
    result["readers"] = {}
    check(result["features"] == control["features"] and result["inputs"] == control["inputs"], "profile")
    differences = []
    total = 0
    for target, row in result["targets"].items():
        ref = control["targets"][target]
        check(row["inputs"] == ref["inputs"] and not changed.intersection(row["inputs"]), target)
        check(row["sha256"].keys() == ref["sha256"].keys(), target)
        differences += [target + "/" + n for n, h in row["sha256"].items() if ref["sha256"][n] != h]
        total += len(row["sha256"])
    check(result["extra"].keys() == control["extra"].keys(), "5U/5W inventory")
    for n, row in result["extra"].items():
        check(row["inputs"] == control["extra"][n]["inputs"] and not changed.intersection(row["inputs"]), n)
        if row["sha256"] != control["extra"][n]["sha256"]:
            differences.append(n)
        total += 1
    for n, h in control["readers"].items():
        check((before / n).read_bytes() == (after / n).read_bytes(), n)
        actual = prior.digest(after / n)
        result["readers"][n] = actual
        if actual != h:
            differences.append(n)
        total += 1
    check(total == 118, "product count")
    result.update(base=BASE, revision=revision, receipt=new, identical_pair_paths=total,
                  changed_assembly_paths=sorted(changed), source_counts=[len(a), len(b)],
                  differences_vs_published_04B=sorted(differences))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "original"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    print(json.dumps(measure(**vars(args)), sort_keys=True, indent=2))
