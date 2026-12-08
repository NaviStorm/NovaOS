#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare the paired 05B assemblies and determine which 05A evidence still applies."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import novacoreutils as nc

BASE = "53b4f40a147224782073e83781da569dac354ca0"
TECH = "e2935deb7b8628983da5f97514979d0285cec0e8"
RECEIPT = "components/.novacoreutils.json"
check = nc.require


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=nc.projection.unique)


def evidence(repo):
    lock = nc.drivers.pin()
    rev = lock["commit"]
    def blob(name):
        return nc.git(repo, "show", rev + ":" + name)
    check(nc.git(repo, "rev-parse", rev + "^{tree}").decode().strip() == lock["tree"], "tree")
    raw = blob("migration/SHA256SUMS")
    check(digest(raw) == lock["manifest_sha256"], "05A manifest")
    hashes = {}
    for line in raw.decode().splitlines():
        value, name = line.split("  ", 1)
        check(name not in hashes and digest(blob(name)) == value, name)
        hashes[name] = value
    check(len(hashes) == 200, "05A scope")
    def load(name):
        key = "migration/evidence/" + name + ".json"
        data = blob(key)
        check(digest(data) == hashes[key], key)
        return json.loads(data)
    return lock, load


def compare(opts):
    before, after = opts.before / "assembly", opts.after / "assembly"
    lock, old = evidence(opts.drivers)
    prior = old("comparison")
    spec = importlib.util.spec_from_file_location("ordinary", HERE.parent / "novakernel/compare.py")
    tools = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tools)
    nc.verify(after / "components")
    original, current = [read(root / RECEIPT) for root in (before, after)]
    check(original.pop("novaOS") == BASE and current.pop("novaOS") == TECH, "wrong pair")
    check(current.pop("novaDrivers") == nc.drivers.checked_receipt(after, lock), "driver receipt")
    check(original == current, "other suppliers")
    a, b = tools.sources(before), tools.sources(after)
    encoded = json.dumps(a, sort_keys=True, separators=(",", ":")).encode()
    check(prior["inputs"] == dict(files=len(a), sha256=digest(encoded)), "05A reference inputs")
    changes = {n: [a.get(n), b.get(n)] for n in sorted(a.keys() | b.keys()) if a.get(n) != b.get(n)}
    allowed = {"components/" + s for s in ("novacoreutils.py", "test_novacoreutils.py",
               "check_sdk_registry.py", "novakernel_source.py", "projection_source.py",
               "novadrivers_source.py", "novadrivers.lock.json", ".novacoreutils.sha256",
               "raccordement/novadrivers/test_assembly.py")} | {"novaOS/Makefile"}
    check(changes.keys() == allowed, "unexpected assembled delta " + str(changes.keys() ^ allowed))
    for name in allowed - {"components/.novacoreutils.sha256"}:
        check(digest(nc.git(HERE, "show", TECH + ":" + name)) == b[name][1], name)
    for name, row in (lock["files"] | lock["notices"]).items():
        check(a[name] == b[name] == [row["mode"], row["sha256"]], name)
    graph = old("consumers")
    for name, row in graph["external"].items():
        check(a[name] == b[name] and b[name][1] == row["sha256"], name)
    for inputs in graph["cargo_project_inputs"].values():
        check(all(a[n] == b[n] for n in inputs), "host inputs")
    cache = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")) / "registry/cache"
    crates = old("provenance")["crates"]
    for name, row in crates.items():
        check(any(digest(p.read_bytes()) == row["sha256"] for p in cache.glob("*/" + name + ".crate")), name)
    for tool, field, flag in (("rustc", "compiler", "-Vv"), ("cargo", "cargo", "-V")):
        version = sp.check_output(["rustup", "run", "stable", tool, flag], text=True)
        check(version == prior["models"][field], tool)
    ordinary = tools.compare(before, after, after)
    check(ordinary == prior["ordinary"], "ordinary products, feature set, inputs or ABI targets")
    def pair(name, expected):
        left, right = [(d / name).read_bytes() for d in (opts.before, opts.after)]
        check(left == right and digest(right) == expected, str(name))
    for label, expected in (("witness", prior["witness"]), ("manager", old("manager"))):
        for prefix in ("ref", "new"):
            check(read(opts.logs / (prefix + "-" + label + ".log")) == expected, label)
    direct = read(opts.logs / "direct.log")
    check(direct["commit"] == lock["commit"] and direct["package_elf"] == old("provenance")["payload"],
          "package ELF")
    summary = {}
    for target, row in ordinary["targets"].items():
        arch = target.split("-")[0]
        witnesses = prior["witness"][target]
        for name, item in witnesses.items():
            pair(Path("witness") / target / name, item["sha256"])
        actors = old("manager")[target]
        for name, item in actors["products"].items():
            pair(Path("manager") / target / target / "release" / name, item["sha256"])
        for name, value in actors["fixtures"].items():
            pair(Path("manager") / target / "fixtures" / name, value)
        models = prior["models"]["targets"][arch]
        host = {n: h for n, h in prior["host_test_binaries"].items() if n.startswith(arch + "/")}
        check(direct["models"][arch] == models["sha256"], "direct " + arch)
        for name, value in models["sha256"].items():
            check(tools.digest(opts.after / "models" / arch / name) == value, name)
        summary[arch] = dict(paired=dict(ordinary=len(row["sha256"]), witnesses=len(witnesses),
                                        actors=len(actors["products"])),
                             rebuilt_against_05A=len(models["sha256"]), reused_host=len(host),
                             kernel=row["sha256"]["novaos"])
    efi = prior["efi"]
    pair(Path("assembly") / efi["path"], efi["sha256"])
    dep = (after / efi["path"]).with_suffix(".d").read_text().splitlines()[0].split()
    check(dep[0] == str(after / efi["path"]) + ":", "EFI path")
    check(sorted({Path(os.path.normpath(w)).relative_to(after).as_posix() for w in dep[1:]})
          == efi["inputs"], "EFI inputs")
    check(sum(sum(v["paired"].values()) + v["rebuilt_against_05A"] + v["reused_host"]
              for v in summary.values()) == 179,
          "incomplete comparison")
    return dict(base=BASE, candidate=TECH, delivery=lock["commit"], manifest=lock["manifest_sha256"],
                before=prior["inputs"], after_count=len(b), changes=changes, crates=len(crates),
                external=len(graph["external"]), targets=summary, extra_5W=efi["sha256"],
                ordinary=ordinary["targets"], witnesses=prior["witness"], actors=old("manager"),
                direct=direct, reused_05A=dict(host=prior["host_test_binaries"],
                                                     previous_model_runs=prior["models"]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("drivers", "before", "after", "logs"):
        cli.add_argument(key, type=lambda s: Path(s).resolve(strict=True))
    print(json.dumps(compare(cli.parse_args()), indent=2, sort_keys=True))
