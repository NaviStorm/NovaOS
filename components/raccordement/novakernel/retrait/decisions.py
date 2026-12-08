#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Rebuild the decision matrix using Git identities, observed inputs and static leads."""
import argparse
import json
from pathlib import Path
import re
import sys
import tomllib

from navigation import BASE, DELIVERY, HERE, ROOT, check

sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc

OLD = HERE.parent
SHARED = nc.kernel.SHARED
LIB = "novaOS/boot/diagnostic-5u"
CORE = "novaOS/kernel"


def entries(repo, rev):
    return {p.decode(): spec.decode().split() for spec, p in
            (row.split(b"\t", 1) for row in nc.git(repo, "ls-tree", "-rz", rev).split(b"\0") if row)}


def route(name, text):
    if name.startswith("novaOS/docs/validation/"):
        return "original-campaign"
    if name.endswith((".md", ".txt")):
        return "documentation"
    if name.startswith(("novaOS/user/novaauth/", "novaOS/boot/preparation-a8/")):
        return "frozen-or-conditional"
    if name in ("novaOS/Makefile", "components/check_sdk_registry.py", "components/novacoreutils.py",
                "components/novakernel_source.py", "components/test_novacoreutils.py",
                "novaOS/tests/abi_registre.py", "novaOS/tests/materiel_modeles.py",
                "novaOS/Cargo.toml", "novaOS/abi/syscalls.toml", "novaOS/abi/services.toml"):
        return "current-assembly"
    if name.startswith("novaOS/boot/diagnostic-5") and name.split("/")[2] in (
            "diagnostic-5e", "diagnostic-5i", "diagnostic-5w"):
        return "shared-reader-in-assembly"
    if name.startswith("components/raccordement/") or re.search(
            r"\bgit\b.{0,80}\b(archive|ls-files|show|rev-parse|worktree|diff)\b", text):
        return "original-git-context"
    return "conditional-assembly-or-original-profile"


def access(name):
    if name == SHARED:
        return "shared-5I"
    if name.startswith(LIB + "/"):
        return "5U-package"
    if name.endswith((".py", ".bin")):
        return "font-input-or-tool"
    if name in (CORE + "/build.rs", CORE + "/Cargo.toml", CORE + "/linker.ld"):
        return "system-build"
    return "kernel-module-or-profile"


def matrix(assembly, kernel, restored, retired):
    nc.verify(assembly / "components")
    lock = nc.kernel.pin()
    prior = json.loads((OLD / "consumers.json").read_bytes())
    proof = json.loads((OLD / "comparison.json").read_bytes())
    check(lock["commit"] == DELIVERY == prior["delivery"], "wrong release")
    check(set(lock["files"]) == set(prior["files"]), "scope")
    historical = entries(ROOT, BASE)
    trees = [historical, entries(kernel, lock["projection"]), entries(kernel, DELIVERY),
             entries(restored, DELIVERY)]
    current = entries(ROOT, "HEAD")
    result = {}
    consumers = {}
    targets = proof["targets"] | proof["extra"]
    for n, r in (lock["files"] | lock["notices"]).items():
        spec = [r["mode"], "blob", r["blob"]]
        check(all(t.get(n) == spec for t in trees), n)
        for folder in (assembly, restored):
            p = folder / n
            check(p.resolve() == p and p.is_file() and p.stat().st_nlink == 1, n)
            check((p.stat().st_mode & 0o7111) == (int(r["mode"], 8) & 0o111), n)
            nc.kernel.match(n, r, p.read_bytes())
        if n in lock["notices"]:
            check(current.get(n) == spec, n)
            continue
        if retired:
            check(n not in current and not (ROOT / n).exists() and not (ROOT / n).is_symlink(), n)
        else:
            check(current.get(n) == spec, n)
            nc.kernel.match(n, r, (ROOT / n).read_bytes())
        depfiles = sorted(k for k, row in targets.items() if n in row["inputs"])
        check(depfiles == prior["files"][n]["depfiles"], n)
        result[n] = dict(**r, decision="remove-integrator-copy", route=access(n),
                         reason="verified-identical-restore-and-import-at-same-path",
                         restoration="recovery.json", observed_04B=depfiles,
                         index=n.endswith((".rs", ".S", ".s")), static_edges=[])
    # Rust path attributes and literal includes, plus ordinary file modules.
    # These are source relationships, never assertions that a cfg branch ran.
    candidates = set(prior["leads"]) | set(result)
    for sub in ("novaOS", "components"):
        for p in sorted((assembly / sub).rglob("*.rs")):
            n = p.relative_to(assembly).as_posix()
            if n.startswith(("novaOS/target/", "novaOS/build/")):
                continue
            hits = set()
            for match in re.finditer(r'(?:#\[\s*path\s*=\s*|include(?:_bytes|_str)?!\s*\(\s*)"([^"]+)"',
                                     p.read_text()):
                hits.add(p.parent / match[1])
            for mod in re.findall(r"\bmod\s+([a-zA-Z0-9_]+)\s*;", p.read_text()):
                parent = p.parent if p.name in ("lib.rs", "main.rs", "mod.rs", "build.rs") else p.with_suffix("")
                hits.update((parent / (mod + ".rs"), parent / mod / "mod.rs"))
            for target in sorted(hits):
                path = target.resolve()
                if path.is_relative_to(assembly):
                    item = path.relative_to(assembly).as_posix()
                    if item in result:
                        candidates.add(n)
                        result[item]["static_edges"].append(n)
    for name in sorted(candidates - result.keys()):
        old = prior["leads"].get(name, {})
        text = (assembly / name).read_text(errors="replace")
        consumers[name] = dict(route=route(name, text), origin=old.get("origin", "additional-static-edge"),
                               original_lead=name in prior["leads"])
    for n in (CORE + "/Cargo.toml", "novaOS/boot/diagnostic-5w/Cargo.toml"):
        manifest = tomllib.loads((assembly / n).read_text())
        sections = [manifest, *manifest.get("target", {}).values()]
        check(any((assembly / n).parent.joinpath(dep["path"]).resolve() == assembly / LIB
                  for s in sections for k, dep in s.get("dependencies", {}).items()
                  if k == "novaos-vtd-multi"), n)
        result[LIB + "/Cargo.toml"]["static_edges"].append(n)
    for row in result.values():
        row["static_edges"] = sorted(set(row["static_edges"]))
    check("novaOS/boot/diagnostic-5i/relire.rs" in result[SHARED]["static_edges"], SHARED)
    check(len(result) == 252 and sum(r["index"] for r in result.values()) == 239, "coverage")
    return dict(base=BASE, release=DELIVERY, projection=lock["projection"], files=result,
                notices={n: dict(**r, decision="keep", reason="required-notice-or-attributes",
                                 assembly_owner="NovaSDK" if n == "novaOS/LICENSE" else "NovaOS")
                         for n, r in lock["notices"].items()}, consumers=consumers)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "kernel", "restored"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    cli.add_argument("--before", action="store_true")
    args = cli.parse_args()
    print(json.dumps(matrix(args.assembly, args.kernel, args.restored, not args.before),
                     sort_keys=True, indent=2))
