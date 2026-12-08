#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""07B differential check. Use local Git evidence and two successive exports."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc

BASE = "18148241348f8cff5bb464efe467b39a5eb64349"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"
PREFIX = "components/raccordement/novanet/"
TECH = {"components/" + p for p in ("novanet.lock.json", "novanet_source.py", "novacoreutils.py",
        "novashell_source.py", "check_sdk_registry.py", "test_novacoreutils.py")} | {
        "novaOS/Makefile", PREFIX + "recipes.py"}
GUIDES = {"components/raccordement/README.md", "components/raccordement/README.en.md"}
RECEIPT = "components/.novacoreutils.json"
SUM = "components/.novacoreutils.sha256"
check = nc.require
digest = nc.projection.digest


def sha(path):
    return digest(path.read_bytes())


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=nc.projection.unique)


def blob(repo, rev, path):
    return nc.git(repo, "show", rev + ":" + path)


def sources(root):
    def fail(error):
        raise error

    result = {}
    check(root.resolve(strict=True) == root, "real root")
    for folder, dirs, names in os.walk(root, onerror=fail):
        for name in dirs.copy():
            p = Path(folder) / name
            check(not p.is_symlink(), str(p))
            if p.relative_to(root).as_posix() in ("novaOS/target", "novaOS/build"):
                dirs.remove(name)
        for name in names:
            p = Path(folder) / name
            n = p.relative_to(root).as_posix()
            if n == RECEIPT:
                continue
            info = p.lstat()
            check(p.is_file() and not p.is_symlink() and info.st_nlink == 1
                  and info.st_mode & 0o7111 in (0, 0o111), n)
            result[n] = ["100755" if info.st_mode & 0o111 else "100644", sha(p)]
    return result


def identity(rows):
    return dict(files=len(rows), sha256=digest(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()))


def delta(old, new):
    check(not old.keys() - new.keys(), "unexpected removal")
    changes = {n: [old.get(n), new[n]] for n in sorted(new) if old.get(n) != new[n]}
    for n in changes:
        check(n in TECH | GUIDES | {SUM} or n.startswith(PREFIX), "unexpected difference " + n)
    return changes


def tools(root, expected, cache):
    versions = {name: sp.check_output(cmd, env=nc.ENV, text=True).strip() for name, cmd in (
        ("rustc", ["rustup", "run", "stable", "rustc", "-Vv"]),
        ("cargo", ["rustup", "run", "stable", "cargo", "-V"]),
        ("make", ["make", "--version"]), ("git", ["git", "--version"]),
        ("clang_registry", ["/usr/bin/clang", "--version"]))}
    versions["clang_registry"] = versions["clang_registry"].splitlines()[0]
    # The profile builds used Apple Git, already compared with Git 2.56.1 in 07A.
    check(all(versions[k] == v for k, v in expected.items() if k != "git"), "compiler or Make")
    check(versions["git"] in (expected["git"], "git version 2.54.0 (Apple Git-157)"), "Git")
    for name in ("clang", "clang++"):
        check(sp.check_output([name, "--version"], env=nc.ENV, text=True).splitlines()[0]
              == expected["clang_registry"], name)
    crates = {}
    folder = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")) / "registry/cache"
    for name, h in cache["locks"].items():
        check(sha(root / name) == h, name)
        for pkg in tomllib.loads((root / name).read_text())["package"]:
            if "source" in pkg:
                fn = pkg["name"] + "-" + pkg["version"] + ".crate"
                check(pkg["source"] == "registry+https://github.com/rust-lang/crates.io-index", fn)
                check(crates.setdefault(fn, pkg["checksum"]) == pkg["checksum"], fn)
                check(any(sha(p) == pkg["checksum"] for p in folder.glob("*/" + fn)), fn)
    check(crates == cache["crates"], "registry cache")
    return versions


def setup(old, new, net):
    nc.verify(new / "components")
    lock = nc.net.pin()
    check(lock["commit"] == NET, "07A delivery")
    prior = json.loads(blob(net, NET, "migration/evidence/comparison.json"))
    boundary = json.loads(blob(net, NET, "migration/evidence/boundary.json"))
    a, b = sources(old), sources(new)
    check(prior["base"] == BASE and identity(a) == prior["inputs"], "historical export")
    check(sha(old / RECEIPT) == prior["system"], "base receipt")
    changes = delta(a, b)
    check(TECH <= changes.keys(), "missing technical change")
    before, after = read(old / RECEIPT), read(new / RECEIPT)
    check(before["novaOS"] == BASE, "base")
    revision = after["novaOS"]
    nc.net.check_history(ROOT, revision, after["novaNet"], nc.git)
    moved = {}
    for name in ("client", "config_app"):
        path = nc.net.USER + name + ".rs"
        moved[path] = before["novaShell"]["integrator_inputs"].pop(path)
    check({k: v for k, v in before.items() if k != "novaOS"} ==
          {k: v for k, v in after.items() if k not in ("novaOS", "novaNet")}, "six prior providers")
    mixed = after["novaNet"]["mixed"]
    check({k: v["owner"] for k, v in mixed.items()} == boundary["mixed_owners"], "owners")
    for name, row in mixed.items():
        check(a[name] == b[name] == [row["mode"], row["sha256"]], name)
        if name in moved:
            check(row["owner"] == "NovaNet" and row["sha256"] == moved[name], name)
    for name, row in (lock["files"] | lock["notices"]).items():
        check(a[name] == b[name] == [row["mode"], row["sha256"]], name)
        check((new / name).read_bytes() == blob(net, NET, name) == blob(ROOT, BASE, name)
              == blob(ROOT, revision, name), name)
    docs = {}
    for name, row in boundary["documents"].items():
        original = nc.projection.oid("blob", blob(ROOT, revision, name))
        actual = nc.projection.oid("blob", (new / name).read_bytes())
        check(original == row["NovaOS_blob"] and actual == row.get("sdk_blob", original), name)
        docs[name] = dict(owner=row["assembly_owner"], historical=original, installed=actual)
    pins = {n: b[n][1] for n in b if n.startswith("components/nova") and n.endswith(".lock.json")}
    check(len(pins) == 7 and all(blob(ROOT, revision, n) == (new / n).read_bytes() for n in pins), "locks")
    return prior, a, b, dict(base=BASE, revision=revision, delivery=NET, locks=pins, documents=docs,
                             before=identity(a), after=identity(b), receipt=sha(new / RECEIPT),
                             changes=changes, transferred=moved)


def products(root, prior, tree, readers):
    result = {}
    for name in ("arm", "q35", "pci"):
        row = prior["fresh_byte_pairs"][name]
        release = root / "novaOS/build/net-proof" / name / row["target"] / "release"
        out, = (release / "build").glob("novaos-*/out")
        paths = {p.name: p for p in out.iterdir() if p.suffix in (".elf", ".bin", ".rlib", ".o")}
        paths["novaos"] = release / "novaos"
        hashes = {k: sha(p) for k, p in paths.items()}
        check(hashes == row["products"], name + " " + str([k for k in hashes if hashes[k] != row["products"].get(k)]))
        dep = (release / "novaos.d").read_text().split(":", 1)[1].split()
        linked = sorted({Path(os.path.normpath(root / "novaOS" / p)).relative_to(root / "novaOS").as_posix()
                         for p in dep if "/user/ethernet/" in p})
        check(linked == row["kernel_network_inputs"], name)
        result[name] = dict(products=hashes, linked=linked, target=row["target"], command=row["command"])
    ordinary = {}
    for isa, row in prior["ordinary_reused_only"].items():
        release = root / "novaOS/target" / isa / "release"
        out, = (release / "build").glob("novaos-*/out")
        hashes = {}
        for name, expected in row["products"].items():
            folder = release if name in ("novaos", "libnova_system.rlib") or name.startswith("deps/") else out
            hashes[name] = sha(folder / name)
            check(hashes[name] == expected, isa + "/" + name)
        lib = out / "service-target" / isa / "release/libnova_cli.rlib"
        check(sha(lib) == row["nova_cli_rlib"], isa)
        for n, pair in row["closure"].items():
            check(tree[n] == pair, n)
        ordinary[isa] = dict(products=hashes, nova_cli_rlib=sha(lib), reused_vi_compile_only=row["vi_compile_only"],
                             closure=len(row["closure"]))
    check(readers == prior["readers_rebuilt_against_previous"], "SDK/Shell witnesses")
    for key, row in readers.items():
        folder = root / "novaOS/build/shell-readers" / key
        check(sha(folder / (folder.name + ".elf")) == row["elf"], key)
        check(sha(folder / "libnova_system.rlib") == row["sdk"], key)
        check(all(tree[n][1] == h for n, h in row["inputs"].items()), key)
    return dict(profiles=result, ordinary=ordinary, readers=readers)


def compare(args):
    prior, a, b, report = setup(args.reference, args.assembly, args.net)
    prior_shell = read(args.assembly / RECEIPT)["novaShell"]["commit"]
    cache = blob(args.shell, prior_shell, "migration/evidence/cache.json")
    check(digest(cache) == prior["records"][prior_shell + ":migration/evidence/cache.json"], "cache record")
    report["tools"] = tools(args.assembly, prior["tools"], json.loads(cache))
    report.update(products(args.assembly, prior, b, read(args.readers)))
    host = {}
    for arch in ("aarch64", "x86_64"):
        row = prior["fresh_byte_pairs"][arch]
        check(row["corpus"] == b[nc.net.TEST + "vecteurs.bin"][1], "host corpus")
        check(row["rustc"] == report["tools"]["rustc"], arch)
        check(row["clang"] == sp.check_output(["clang", "-dumpversion"], text=True).strip(), arch)
        if arch == "aarch64":
            check(sp.check_output(["pkg-config", "--modversion", "slirp"], text=True).strip() == row["slirp"], arch)
        count = sum(map(len, row["tests"].values()))
        check(count == 82, arch)
        host[arch] = dict(reused_pairs=row["products"], historical_passes_per_tree=count,
                          historical_trees=2, new_executions=0)
    report["host_history_only"] = host
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "assembly", "net", "shell", "readers"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    print(json.dumps(compare(cli.parse_args()), indent=2, sort_keys=True))
