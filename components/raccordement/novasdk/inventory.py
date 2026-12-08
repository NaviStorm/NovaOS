#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Inventory static candidates at the reference revision and actual Cargo dependencies."""
import argparse
import collections
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
OS = HERE.parents[2]
LOCK = json.loads((OS / "components/novasdk.lock.json").read_text())
FILES = set(LOCK["files"])


def category(n):
    if n.startswith(("distribution/", "novaOS/docs/")):
        return "dated-evidence-or-doc"
    if n.startswith(("novaOS/tests/", "novaOS/user/ethernet/")):
        return "client-fixture-or-test"
    if n.startswith(("novaOS/abi/", "novaOS/user/", "components/")):
        return "shared-contract-or-client-input"
    return "sdk-library-generator-or-license"


def inventory(assembly, original_path, revision=None):
    base = LOCK["source"] if revision is None else revision
    if not re.fullmatch("[0-9a-f]{40}", base):
        raise ValueError("Expected complete NovaOS commit")
    def git(*args):
        return subprocess.check_output(["git", "-C", OS, *args])
    rows = git("ls-tree", "-rz", base).split(b"\0")
    objects = {}
    for row in filter(None, rows):
        spec, name = row.decode().split("\t", 1)
        if name.endswith((".rs", ".toml", ".py", ".sh", ".mk", ".c", ".cpp", ".h", ".hpp",
                          ".md", ".yml", ".yaml", "/Makefile")):
            objects[name] = spec.split()[2]
    all_names = set(objects) | FILES
    edges = collections.defaultdict(set)
    flags = {}
    # Literal paths, Rust child modules and named crate references. Dynamic scripts
    # are candidates for review, even when their target path is constructed at runtime.
    with subprocess.Popen(["git", "-C", OS, "cat-file", "--batch"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        for name, oid in objects.items():
            proc.stdin.write(oid.encode() + b"\n")
            proc.stdin.flush()
            size = int(proc.stdout.readline().split()[-1])
            text = proc.stdout.read(size).decode(errors="replace")
            proc.stdout.read(1)
            parent = Path(name).parent
            for raw in re.findall(r"[.a-zA-Z0-9_/-]+[.](?:rs|py|sh|toml|h|hpp|ld|md)\b", text):
                for root in (parent, Path("."), Path("novaOS")):
                    dest = os.path.normpath(root / raw)
                    if dest in all_names and dest != name:
                        edges[name].add(dest)
            if name.endswith(".rs"):
                for child in re.findall(r"\bmod\s+(\w+)\s*;", text):
                    for folder in (parent, parent / Path(name).stem):
                        for dest in (folder / (child + ".rs"), folder / child / "mod.rs"):
                            if str(dest) in all_names:
                                edges[name].add(str(dest))
            patterns = {"crate": r"nova[-_]system", "abi": r"abi/(?:generated|native|syscalls|services)",
                        "gate": r"user/gate[.]rs", "ffi": r"nova_(?:abi|net_v1|tcp_v1|udp_v1)[.]h|novafs_t3[.]h",
                        "generator": r"generate_abi", "build": r"\bcargo\b|\bmake\b.*\bkernel\b"}
            hits = [k for k, pattern in patterns.items() if re.search(pattern, text)]
            if hits:
                flags[name] = hits
        proc.stdin.close()
        if proc.wait():
            raise ValueError("git cat-file")
    distance = dict.fromkeys(FILES, 0)
    while True:
        new = {n: 1 + min(distance[x] for x in deps if x in distance)
               for n, deps in edges.items() if n not in distance and deps.intersection(distance)}
        if not new:
            break
        distance.update(new)
    candidates = {}
    for n in sorted((set(flags) | set(distance)) - FILES):
        deps = sorted(x for x in edges[n] if x in distance and distance[x] < distance.get(n, 0))
        candidates[n] = dict(distance=distance.get(n), via=deps, tokens=flags.get(n, []),
                             kind="documentation" if n.endswith(".md") else "source-or-recipe")
    observed = {}
    for isa in ("aarch64-unknown-none-softfloat", "x86_64-unknown-none"):
        observed[isa] = {}
        for file in ("novaos.d", "libnova_system.d"):
            dep = assembly / "novaOS/target" / isa / "release" / file
            matches = set()
            for word in dep.read_text().split():
                p = Path(os.path.normpath(word))
                if p.is_relative_to(original_path):
                    matches.add(str(p.relative_to(original_path)))
                elif p.is_relative_to(OS):
                    raise ValueError("monorepo path in dependency output")
            observed[isa][file] = sorted(matches & FILES)
            if not observed[isa][file]:
                raise ValueError(file)
    external = {}
    for folder in ("components/coreutils", "novaFS"):
        external[folder] = {}
        for path in sorted((assembly / folder).rglob("*")):
            if path.suffix not in (".rs", ".toml", ".py", ".sh", ".c", ".cpp"):
                continue
            hits = sorted(set(re.findall(
                r"nova[-_]system|user/gate[.]rs|abi/native[.]rs|nova_cli|novafs_t3[.]h",
                path.read_text(errors="replace"))))
            if hits:
                external[folder][path.relative_to(assembly).as_posix()] = hits
    return dict(base=base, external_tokens=external, files={n: category(n) for n in sorted(FILES)},
                static_candidates=candidates, cargo_depfiles=observed)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assembly", type=Path)
    cli.add_argument("original_build_path", type=Path)
    cli.add_argument("--revision", help="Scan this exact NovaOS commit, including consumers added after extraction")
    args = cli.parse_args()
    print(json.dumps(inventory(args.assembly, args.original_build_path.resolve(), args.revision), indent=2, sort_keys=True))
