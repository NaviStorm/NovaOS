#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bound the 06C delta before reusing 06B outputs. No guest or compiler invocation."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import sys
from audit import BASE, SHELL, PREFIX, ROOT, HERE, LOCK, blob, digest, git, require, tree

PREVIOUS = HERE.parent
MANIFEST = "726eb96d27018063c9acd590f3467fab78b79daca97446d241dad5a46407754f"
BASE_INPUTS = "87e4d0b1ab99768ab5cb50590b4fb9d3579c3a525d8d5ee9851d5f4943aa741a"
RECEIPT = "components/.novacoreutils.json"
GUIDE = "components/README.md"


def read(path):
    return json.loads(path.read_bytes())


def changes(left, right):
    return {n for n in left.keys() | right.keys() if left.get(n) != right.get(n)}


def prior():
    prefix = "components/raccordement/novashell/"
    manifest = blob(prefix + "SHA256SUMS")
    require(digest(manifest) == MANIFEST, "06B manifest")
    for line in manifest.decode().splitlines():
        h, name = line.split(maxsplit=1)
        require(digest(blob(name)) == h, name)
    return tuple(json.loads(blob(prefix + "evidence/" + n + ".json"))
                 for n in ("comparison", "network", "checks", "consumers"))


def verify_tree(rev):
    require(git("rev-parse", rev + "^{commit}").decode().strip() == rev, "full SHA required")
    git("merge-base", "--is-ancestor", BASE, rev)
    before, after = tree(BASE), tree(rev)
    removed = set(json.loads(blob(LOCK))["files"])
    require(before.keys() - after.keys() == removed and len(removed) == 40, "exact removal")
    require(all(n == GUIDE or n.startswith(PREFIX) for n in changes(before, after) - removed), "out of scope")
    withdrawals = []
    for commit in git("rev-list", BASE + ".." + rev).decode().splitlines():
        parents = git("show", "-s", "--format=%P", commit).decode().split()
        require(len(parents) == 1, "linear branch")
        left, right = tree(parents[0]), tree(commit)
        delta = changes(left, right)
        if delta & removed:
            require(delta == left.keys() - right.keys() == removed, "withdrawal must stand alone")
            withdrawals.append(commit)
        else:
            require(all(n == GUIDE or n.startswith(PREFIX) for n in delta), "intervening change")
    require(len(withdrawals) == 1, "one deletion commit")
    return withdrawals[0]


def verify(root, old, shell, rev):
    removal = verify_tree(rev)
    comp, network, checks, consumers = prior()
    for path in (root, old, shell):
        require(path.resolve(strict=True) == path, "canonical path required")
    require(git("rev-parse", "HEAD", repo=shell).decode().strip() == SHELL, "supplier")
    require(not git("status", "--porcelain", "--ignored", repo=shell), "clean proof tools")
    lock = json.loads(blob(LOCK))
    require(digest((shell / "migration/SHA256SUMS").read_bytes()) == lock["manifest_sha256"], "06A manifest")
    for line in (shell / "migration/SHA256SUMS").read_text().splitlines():
        h, n = line.split(maxsplit=1)
        require(digest((shell / n).read_bytes()) == h, n)
    # The accepted historical evidence tools are used only by this differential check.
    sys.path[:0] = [str(root / "components"), str(shell / "tools")]
    import novacoreutils as nc
    import assemble as historical
    import cache
    require(nc.HERE == root / "components", "wrong gate")
    nc.verify(nc.HERE)
    first, last = read(old / RECEIPT), read(root / RECEIPT)
    require(first["novaOS"] == BASE and dict(first, novaOS=rev) == last, "provider receipts")
    require(set(last) == {"novaOS", "novaShell", "novaSDK", "novaKernel", "novaDrivers", "novaFS", "coreutils"},
            "six providers")
    old_id = historical.source_identity(old)
    require(old_id == dict(files=8162, sha256=BASE_INPUTS), "06B final inputs")
    require(digest((old / RECEIPT).read_bytes()) ==
            "0c265e1db10c089b08f676ede7e3025b08c6c0ca9706dc0ae0f73f1c033db764", "06B final receipt")
    previous, current = historical.inputs_tree(old), historical.inputs_tree(root)
    delta = sorted(changes(previous, current))
    require(all(n in (GUIDE, "components/.novacoreutils.sha256") or n.startswith(PREFIX) for n in delta),
            "unexpected assembly difference")
    require(all(n in current for n in previous), "missing assembly path")
    require("components/README.md" not in set().union(*(set(row["inputs"]) for row in network.values())),
            "guide used by network build")
    for n in ("novaOS/kernel/build.rs", "novaOS/Makefile", "components/Cargo.toml",
              "components/Cargo.lock", "components/raccordement/novashell/readers.py",
              "novaOS/tests/documentation_catalogue.rs", "components/shell/doc_options.rs"):
        require(current[n] == previous[n], n)
    for n, spec in (lock["files"] | lock["notices"]).items():
        require(previous[n] == current[n] == [spec["mode"], spec["sha256"]], n)
        require((root / n).read_bytes() == blob(n, SHELL, shell), n)
    require(cache.inventory(root) == read(shell / "migration/evidence/cache.json"), "offline cache")
    versions = {name: sp.check_output(cmd, env=historical.ENV, text=True).strip() for name, cmd in (
        ("rustc", ["rustup", "run", "stable", "rustc", "-Vv"]),
        ("cargo", ["rustup", "run", "stable", "cargo", "-V"]),
        ("git", ["git", "--version"]), ("make", ["make", "--version"]),
        ("clang_registry", ["/usr/bin/clang", "--version"]))}
    versions["clang_registry"] = versions["clang_registry"].splitlines()[0]
    require(versions == comp["versions"], "toolchain drift")
    source = read(shell / "migration/evidence/comparison.json")
    targets = {}
    for isa, observed in comp["targets"].items():
        ref = source["targets"][isa]
        require(observed["inputs"] == ref["dependencies"], "compiler dependency trace")
        for n, pair in ref["direct_and_transitive"].items():
            require(previous[n] == current[n] == pair, n)
        require(observed["products"] == ref["products"] and observed["nova_cli_rlib"] == ref["nova_cli_rlib"]
                and observed["vi_memoire_compile_only"] == ref["vi_memoire_darwin"], isa)
        used = sorted(set(ref["direct_and_transitive"]) & lock["files"].keys())
        require(used == ref["imports_observed"] and len(used) == 32, "ordinary profile")
        require(observed["matches"] == len(observed["products"]) + 2, isa)
        targets[isa] = dict(reused=observed["matches"], new_builds=0, closure=len(ref["direct_and_transitive"]),
                            ordinary_imports=used, unexercised=sorted(lock["files"].keys() - set(used)),
                            kernel=observed["products"]["novaos"], nsh=observed["products"]["nsh.elf"],
                            vi=observed["products"]["vi.elf"], vi_compile_only=observed["vi_memoire_compile_only"])
    require(set(checks["network_identical_sha256"].values()) ==
            {digest(blob("components/raccordement/novashell/evidence/network.json"))}, "network record")
    require(len(network) == 4, "two readers on both ISAs")
    for name, row in network.items():
        require("components/shell/netctl_command.rs" in row["inputs"], name)
        for n, h in row["inputs"].items():
            require(previous[n] == current[n] and current[n][1] == h, n)
    sdk = json.loads(blob("components/novasdk.lock.json"))
    dual = {}
    for n, item in consumers["linked_documents"].items():
        require(digest(blob(n)) == digest(blob(n, rev)) == item["sha256"], n)
        require(previous[n] == current[n], n)
        if n in sdk["files"]:
            spec = sdk["files"][n]
            require(current[n] == [spec["mode"], spec["sha256"]], n)
            dual[n] = dict(historical=item["sha256"], assembled=spec["sha256"], provider=sdk["commit"])
        else:
            require(current[n][1] == item["sha256"], n)
    require(len(dual) == 4, "SDK documentation scope")
    return dict(base=BASE, revision=rev, withdrawal=removal, sdk_documents=dual, manifest_06b=MANIFEST, before=old_id,
                after=historical.source_identity(root), changed_assembly_paths=delta, tools=versions,
                receipt=digest((root / RECEIPT).read_bytes()), providers=checks["pins"], targets=targets,
                network_reused={n: {k: item[k] for k in ("elf", "sdk", "cfg")} for n, item in network.items()},
                status="Historical product hashes only, conditional on the same absolute build path and options. No new product execution.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "reference", "shell"):
        cli.add_argument(name, type=lambda s: Path(s).absolute())
    cli.add_argument("revision")
    args = cli.parse_args()
    print(json.dumps(verify(args.assembly, args.reference, args.shell, args.revision), indent=2, sort_keys=True))
