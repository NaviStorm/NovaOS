#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the published records and qualification scope against an assembled candidate."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys

from compare import BASE, SHELL, check, read, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREFIX = HERE.relative_to(ROOT).as_posix() + "/"
BUILT = "18cbe6530a08a746096eed3d34dbcb39ce42512d"
GUARDED = "154cb7b39a393b66988cd84520d65c7f1323ab09"
POST = {"components/raccordement/README.md", "components/raccordement/README.en.md"}


def verify(root, shell, revision):
    check(root.absolute() == root.resolve(strict=True), "linked assembly")
    sys.path.insert(0, str(root / "components"))
    import novacoreutils as nc

    def git(*args):
        return nc.git(ROOT, *args)

    def changes(start, end):
        git("merge-base", "--is-ancestor", start, end)
        return set(git("diff", "--name-only", "-z", start, end).decode().split("\0")[:-1])

    check(re.fullmatch("[0-9a-f]{40}", revision), "supply the full candidate SHA")
    nc.verify(root / "components")
    receipt = read(root / "components/.novacoreutils.json")
    check(receipt["novaOS"] == revision and receipt["novaShell"]["commit"] == SHELL, "receipt")
    manifest = HERE / "SHA256SUMS"
    check(git("show", revision + ":" + PREFIX + manifest.name) == manifest.read_bytes(), "manifest")
    names = set()
    for line in manifest.read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        check(name not in names and root / name == (root / name).resolve(strict=True), name)
        names.add(name)
        check(sha(ROOT / name) == sha(root / name) == digest, name)
        check(hashlib.sha256(git("show", revision + ":" + name)).hexdigest() == digest, name)
    check(changes(BASE, revision) == names | {PREFIX + manifest.name}, "manifest coverage")
    check(changes(BUILT, GUARDED) == {PREFIX + "test_assembly.py", PREFIX + "readers.py",
                                    "components/check_sdk_registry.py"}, "guard delta")
    later = changes(GUARDED, revision)
    check(later <= POST | {n for n in later if n.startswith(PREFIX)}, "unexpected post-test change")
    check(not later.intersection({PREFIX + n for n in ("test_assembly.py", "test_export.py", "readers.py",
                                                        "prove_origin.py")}), "tested tool changed")
    lock = nc.shell.pin()
    for name, info in (lock["files"] | lock["notices"]).items():
        raw = nc.git(shell, "show", SHELL + ":" + name)
        check(hashlib.sha256(raw).hexdigest() == info["sha256"] == sha(root / name), name)
        check(git("show", BASE + ":" + name) == git("show", revision + ":" + name) == raw, name)
        spec = (info["mode"] + " blob " + info["blob"]).encode()
        for repo, rev in ((ROOT, BASE), (ROOT, revision), (shell, SHELL)):
            check(nc.git(repo, "ls-tree", rev, "--", name).split(b"\t")[0] == spec, name)
    proof = HERE / "evidence"
    comp = read(proof / "comparison.json")
    check(comp["revision"] == BUILT, "build provenance")
    previous = json.loads(nc.git(shell, "show", SHELL + ":migration/evidence/comparison.json"))
    for isa, row in comp["targets"].items():
        old = previous["targets"][isa]
        check(row["products"] == old["products"] and row["nova_cli_rlib"] == old["nova_cli_rlib"]
              and row["vi_memoire_compile_only"] == old["vi_memoire_darwin"]
              and row["inputs"] == old["dependencies"], isa)
        for name, (_, digest) in old["direct_and_transitive"].items():
            check(sha(root / name) == digest, name)
    for row in read(proof / "network.json").values():
        for name, digest in row["inputs"].items():
            check(sha(root / name) == digest, name)
    for label, rev in (("origin", BUILT), ("origin-final", GUARDED)):
        result = read(proof / (label + ".json"))
        check(result["revision"] == rev and result["stderr_bytes"] == 0 and
              result["omitted"] == sorted(x["blob"] for x in lock["files"].values()), label)
    print(json.dumps(dict(commit=revision, tree=git("rev-parse", revision + "^{tree}").decode().strip(),
                          manifest=sha(manifest), verified=len(names), preserved=len(lock["files"]) + 1,
                          matches=sum(x["matches"] for x in comp["targets"].values())), sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assembly", type=Path)
    cli.add_argument("shell", type=Path)
    cli.add_argument("revision")
    args = cli.parse_args()
    verify(args.assembly.absolute(), args.shell, args.revision)
