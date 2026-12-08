#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare the assembled 09B and post-removal trees, including the failing catalogue."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess as sp
import sys
import unittest

if not __debug__:
    raise SystemExit("Assertions required")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import compare as prior

BASE = "86942c20123ca37da584fd06e4e4466c6173f367"
PREFIX = prior.PREFIX + "retrait/"
GUIDES = {"components/raccordement/README.md", "components/raccordement/README.en.md"}
DOCS = {"novaOS/docs/novakeystore/contrat." + lang + ".md" for lang in ("fr", "en")}
NOTICE = "novaOS/LICENSE"
git, sha, encode = prior.git, prior.sha, prior.encode


def revisions(old, new):
    records = []
    for root in (old, new):
        sp.run([sys.executable, "-B", "components/novacoreutils.py", "check"], cwd=root,
               env=prior.ENV, check=True, stdout=sp.DEVNULL)
        records.append(json.loads((root / prior.RECEIPT).read_bytes()))
    rev = records[1]["novaOS"]
    git("merge-base", "--is-ancestor", BASE, rev)
    for record, commit in zip(records, (BASE, rev)):
        assert record.pop("novaOS") == commit
        for key in ("novaNet", "novaAuth", "novaKeyStore"):
            assert record[key].pop("novaOS") == commit
        # The real verifier checked each tree proof against its own revision.
        for key in ("novaAuth", "novaKeyStore"):
            record[key].pop("history")
    assert records[0] == records[1] and len(records[0]) == 9
    providers = {k: v["commit"] for k, v in records[1].items()}
    mixed = records[1]["novaKeyStore"]["mixed"]
    assert {k for k, v in mixed.items() if v["owner"] == "NovaKeyStore"} == DOCS
    assert mixed[NOTICE]["owner"] == "NovaSDK"
    assert sum(v["owner"] == "NovaOS" for v in mixed.values()) == 4 and len(mixed) == 7
    return rev, providers, mixed


def compare(opt):
    rev, providers, mixed = revisions(opt.reference, opt.candidate)
    assert git("rev-parse", "HEAD").decode().strip() == rev
    diff = git("diff", "--no-renames", "--name-status", BASE, rev).decode().splitlines()
    removed = {line[2:] for line in diff if line.startswith("D\t")}
    assert removed == DOCS
    changes = {line[2:] for line in diff if line[:2] in ("A\t", "M\t")}
    assert len(diff) == len(changes) + 2
    assert all(n in GUIDES or n == prior.PREFIX + "prove.py" or n.startswith(PREFIX)
               for n in changes)
    assert not git("ls-tree", rev, "--", *sorted(DOCS))
    drops = git("log", "--format=%H", "--diff-filter=D", BASE + ".." + rev, "--", *sorted(DOCS)).split()
    assert len(drops) == 1
    drop = drops[0].decode()
    assert git("diff", "--name-status", drop + "^", drop).decode().splitlines() == [
        "D\t" + n for n in sorted(DOCS)]
    left, right = map(prior.inventory, (opt.reference, opt.candidate))
    delta = {n for n in left.keys() | right.keys() if left.get(n) != right.get(n)}
    assert delta == changes | prior.GENERATED, sorted(delta ^ (changes | prior.GENERATED))
    for n in changes:
        mode, kind, oid, path = git("ls-tree", rev, "--", n).decode().split()
        assert kind == "blob" and path == n and mode == "100644"
        assert right[n] == ["0o644", sha(git("cat-file", "blob", oid))]
    same = {n: row for n, row in left.items() if n not in delta}
    assert same == {n: row for n, row in right.items() if n not in delta}
    locks = {n: r[1] for n, r in same.items() if re.fullmatch(r"components/nova[a-z]+\.lock\.json", n)}
    assert len(locks) == 9
    for n, row in mixed.items():
        assert same[n] == ["0o644", row["sha256"]]
        source = BASE if n in DOCS else rev
        assert git("ls-tree", source, "--", n).decode().split()[:3] == ["100644", "blob", row["blob"]]
        assert git("show", source + ":" + n) == (opt.candidate / n).read_bytes()
    source = {n: row for n, row in same.items() if Path(n).suffix.lower() in
              (".rs", ".s", ".asm", ".c", ".h", ".cc", ".cpp", ".hpp", ".ld", ".toml", ".lock")}
    assert "novaOS/kernel/build.rs" in source and "novaOS/Makefile" in same
    baseline = json.loads(git("show", BASE + ":" + prior.PREFIX + "evidence/comparison.json"))
    assert sha(encode(source)) == baseline["source_sha256"]
    material = {n: row for n, row in same.items() if n.startswith(
        (prior.API, "novaOS/scripts/inventaire_externe/", "novaOS/docs/novakeystore/")) or n in {
            "novaOS/scripts/catalogue_api_externes.py", "novaOS/scripts/controle_api_publiques.py",
            "novaOS/tests/cycles_catalogue.py", "novaOS/tests/registre_api_publiques.py",
            "novaOS/tests/abi_registre.py", NOTICE}}
    assert sha(encode(material)) == baseline["catalogue_inputs_sha256"]
    (opt.private / "identical.json").write_bytes(encode(same))
    (opt.private / "catalogue-inputs.json").write_bytes(encode(material))
    return dict(base=BASE, revision=rev, removal=drop, removed=sorted(removed), changed=sorted(delta),
                identical=len(same), identical_sha256=sha(encode(same)), source_subset=len(source),
                source_sha256=sha(encode(source)), catalogue_inputs=len(material),
                catalogue_inputs_sha256=sha(encode(material)), providers=providers,
                unchanged_locks=locks, mixed=mixed, binary_results_reused=0)


def observe_reads(root):
    # Separate observation of the real bilingual test after verification. No interception.
    sys.path.insert(0, str(root / "novaOS/tests"))
    import registre_api_publiques as tests
    assert Path(tests.__file__).resolve() == root / "novaOS/tests/registre_api_publiques.py"
    paths = {str(root / n): n for n in DOCS}
    opened = set()

    def observe(event, args):
        if event == "open" and args[0] in paths and args[1] == "r":
            opened.add(paths[args[0]])

    sys.addaudithook(observe)
    suite = unittest.TestSuite([tests.Registre("test_contrat_novakeystore_dans_les_deux_langues")])
    result = unittest.TestResult()
    suite.run(result)
    assert result.testsRun == 1 and result.wasSuccessful() and not result.skipped, result.errors + result.failures
    assert opened == DOCS
    return sorted(opened)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("history", "reference", "candidate", "private"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    opt = cli.parse_args()
    prior.opt = opt
    opt.private.mkdir(mode=0o700)
    report = compare(opt)
    report.update(prior.operations())
    # Both revisions follow the nine-provider path in the 09B private-index helper.
    left = prior.catalogue(opt.reference, BASE, "base")
    right = prior.catalogue(opt.candidate, report["revision"], "candidate")
    assert left == right
    assert (opt.private / "base.normalized").read_bytes() == (opt.private / "candidate.normalized").read_bytes()
    report.update(catalogue=right, bilingual_reads=observe_reads(opt.candidate),
                  python=platform.python_version(), host=platform.machine(),
                  interpreter_sha256=sha(Path(sys.executable).read_bytes()),
                  git=git("--version").decode().strip(), make=sp.check_output(["make", "--version"]).decode().splitlines()[0])
    print(encode(report).decode(), end="")


if __name__ == "__main__":
    main()
