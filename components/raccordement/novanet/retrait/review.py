#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reproduce the 07C decisions and immutable navigation from local objects."""
import argparse
import ast
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import compare as c
import inventory as old

OS = "cebbfd50aafe000a883280943764f1b243cb7ea3"
OS_TREE = "21e394ed34579c67b613c21cbd66bd29356bc2a8"
MANIFEST = "134ab70ae231ef9cba13bbb2d1790766abb2417335b38af53a7e9d65bab96042"
PREFIX = c.PREFIX + "retrait/"
SDK = "df8e59aafca7ca75aa57413f09644721fd7a99ec"
git, require = c.nc.git, c.check
T, U = c.nc.net.TEST, c.nc.net.USER
EXCEPTIONS = {
    "contrat-v1-phase2.md": "Phase 2 versioned private wire contract. The original normative codec must remain identifiable.",
    "phase2.md": "Phase 2 transport decision and qualification record.",
    "ipv4-icmp.md": "Nine-boot IPv4/ICMP campaign, French record.",
    "ipv4-icmp.en.md": "Nine-boot IPv4/ICMP campaign, English record.",
}


def encoded(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def tracked(repo, rev):
    return {path: meta for row in git(repo, "ls-tree", "-rz", rev).decode().split("\0")[:-1]
            for meta, path in [row.split("\t", 1)]}


def snapshot():
    require(git(c.ROOT, "rev-parse", OS + "^{tree}").decode().strip() == OS_TREE, "07B tree")
    raw = c.blob(c.ROOT, OS, c.PREFIX + "SHA256SUMS")
    require(c.digest(raw) == MANIFEST, "07B manifest")
    lines = raw.decode().splitlines()
    require(len(lines) == 33, "07B entries")
    for line in lines:
        h, path = line.split("  ", 1)
        require(c.digest(c.blob(c.ROOT, OS, path)) == h, path)
    raw = c.blob(c.ROOT, OS, c.PREFIX + "evidence/consumers.json")
    require(c.digest(raw) == "e3260ed86d93c9ebfcc8f69fd1535cbe7779793de305c85f641309641a0505fd", "review keys")
    return json.loads(raw)


def url(repo, sha, name, anchor=""):
    return "https://github.com/" + repo + "/blob/" + sha + "/" + quote(name) + ("#" + anchor if anchor else "")


def navigation(reference, foundation, scan, files):
    header = """# NovaNet · consultation historique / historical navigation

Les 18 pièces NovaOS sont consultables à la dernière révision avec copies. Les cinq versions SDK ont leurs propres octets. Pour celles-ci, lire le document au SHA SDK puis suivre la cible explicite ci-dessous ou ouvrir le document dans l’assemblage vérifié. Les chemins relatifs ne sont pas tous disponibles dans le dépôt SDK isolé. Les liens Foundation exigent un accès privé. Les bornes de ligne ont été contrôlées dans les objets Git locaux.

Read the 18 NovaOS records at the last revision containing the copies. For the five distinct SDK versions, use the exact SDK document and the explicit target below, or the verified assembly. Relative destinations can be absent in an isolated SDK checkout. Foundation links require private access. Line ranges were checked in local Git objects.

[Décisions / Decisions](navigation.json) · [Rapport](README.md) · [English](README.en.md)
"""
    text, documents, links = [header], {}, []
    groups = defaultdict(list)
    for i, link in enumerate(scan["links"]):
        groups[link["document"]].append((i, link))
    require(groups.keys() == scan["documents"].keys(), "documents")
    for key in sorted(groups):
        context, name = key.split(":", 1)
        sdk = context == "assembly-specific"
        repo, slug, rev = ((foundation / "NovaSDK", "NovaOS-Foundation/NovaSDK", SDK)
                           if sdk else (c.ROOT, "NaviStorm/NovaOS", OS))
        row = scan["documents"][key]
        raw = c.blob(repo, rev, name)
        require(c.digest(raw) == row["sha256"], key)
        if sdk:
            require((reference / name).read_bytes() == raw, key)
            require(name in c.read(reference / "components/novasdk.lock.json")["files"], key)
        else:
            require((c.ROOT / name).read_bytes() == raw, key)
        reason = "campaign or recorded digest"
        if row["review"] != "preserve/index":
            reason = EXCEPTIONS[Path(name).name]
        address = url(slug, rev, name)
        documents[key] = dict(owner=slug, revision=rev, document=address, decision="preserve",
                              reason=reason, sha256=row["sha256"], digest_mentions=row["digest_mentions"])
        text.extend(["## " + slug.split("/")[-1] + " · [" + name + "](" + address + ")", ""])
        source = raw.decode()
        actual = []
        for m in old.LINK.finditer(source):
            path, kind, anchor = old.target(name, m[1])
            if path in files:
                require(kind == "relative", key)
                actual.append((source.count("\n", 0, m.start()) + 1, m[1], path, anchor))
        require(actual == [(r["line"], r["raw"], r["target"], r["anchor"]) for _, r in groups[key]], key)
        for i, r in groups[key]:
            line, path, anchor = r["line"], r["target"], r["anchor"]
            data = (reference / path).read_bytes()
            require(c.digest(data) == files[path]["sha256"], path)
            if anchor:
                span = re.fullmatch(r"L(\d+)(?:-L?(\d+))?", anchor)
                require(span and 1 <= int(span[1]) <= int(span[2] or span[1]) <= len(data.splitlines()), anchor)
            where = address + "#L" + str(line)
            then = url("NaviStorm/NovaOS", OS, path, anchor)
            now = url("NovaOS-Foundation/NovaNet", c.NET, path, anchor)
            links.append(dict(index=i, document=key, source=where, original=r["raw"], path=path,
                              anchor=anchor, historical=then, provider=now, sha256=files[path]["sha256"]))
            text.append(f"- [L{line}]({where}) · [{path}{'#' + anchor if anchor else ''}]({then}) · [NovaNet]({now})")
        text.append("")
    require(len(documents) == 23 and len(links) == 154 and sum(bool(x["anchor"]) for x in links) == 92, "links")
    return dict(documents=documents, links=sorted(links, key=lambda x: x["index"])), "\n".join(text)


def route(i):
    # Stable ordinals of the digest-checked 07B matrix, never inferred from keywords.
    if i == 0:
        return "Drivers neighbour check, still active in verified export"
    if i == 1:
        return "Old Shell receipt input superseded in 07B. Net now checks client and config_app"
    if i in (2, 5):
        return "Guarded Drivers or Shell witness against the assembly"
    if i in (3, 4, 6, 7, 8):
        return "Earlier migration evidence, replay at the recorded campaign revision"
    if i in (17, 18, 29, 30, 43, 47, 48, 59, 62, 64, 65, 66, 67, 69):
        return "Historical export, comparison, patch or Git-bound harness. Preserve its pinned history"
    if 9 <= i <= 34:
        return "Shared harness path or reader. Resolve the whole tests directory in assembly, keep campaign inputs"
    if i in (44, 50, 51, 87, 89, 102):
        return "Patch data only at matching historical source revision"
    if i in (108, 111):
        return "Current nested build via checked Make. Preserve privileged implementation and relative paths"
    if i in (54, 55, 56, 57, 58, 79, 80, 81, 82, 83, 84, 90, 91):
        return "NovaNet helper. Use checked assembly with its neighbours, never regenerate the locked corpus in place"
    if i in (45, 46, 53, 109, 114):
        return "Mixed Python participant. Use complete assembly and original campaign context if required"
    if i in (71, 72, 73, 74):
        return "Historical host harness. Use guarded net-host for its seven suites only, retain full original recipe"
    if i == 113:
        return "External Linux Git reference data. Preserve that input independently of NovaOS network paths"
    if i in (37, 92, 93, 95, 96, 97, 98, 99, 100, 101, 104, 105, 106, 112, 113, 116):
        return "Git-bound system/driver campaign. Preserve refs, inputs and original builder, no raw HEAD substitution"
    if i in (35, 36, 38, 39, 94, 103, 107, 110, 115):
        return "Cross-component reader or historical harness. Use assembled paths and its qualified profile"
    require(i in (40, 41, 42, 49, 52, 60, 61, 63, 68, 70, 75, 76, 77, 78, 85, 86, 88), str(i))
    return "System campaign, replay or analysis. Keep original campaign revision, inputs and evidence"


def review(reference, foundation):
    scan = snapshot()
    lock = c.nc.net.pin()
    files = lock["files"]
    require(lock["commit"] == c.NET and scan["files"].keys() == files.keys(), "scope")
    historical = tracked(c.ROOT, OS)
    provider = tracked(foundation / "NovaNet", c.NET)
    receipt = c.read(reference / c.RECEIPT)
    require(receipt["novaOS"] == OS, "reference")
    c.nc.verify(reference / "components")
    mixed = receipt["novaNet"]["mixed"]
    require(len(mixed) == 128 and {p: r["owner"] for p, r in mixed.items()} == scan["mixed_owners"], "owners")
    for p, r in (files | lock["notices"]).items():
        require(historical[p] == provider[p] == r["mode"] + " blob " + r["blob"], p)
        require(c.blob(c.ROOT, OS, p) == c.blob(foundation / "NovaNet", c.NET, p)
                == (reference / p).read_bytes() and c.sha(reference / p) == r["sha256"], p)
    docs, index = navigation(reference, foundation, scan, files)
    owners = {}
    for repo in ("NovaKernel", "NovaDrivers", "NovaNet", "NovaSDK", "NovaShell"):
        pin = c.read(reference / "components" / (repo.lower() + ".lock.json"))
        for p in pin["files"]:
            require(p not in owners, p)
            owners[p] = (repo, pin["commit"])
    reverse = defaultdict(set)
    for edge in scan["static_edges"]:
        reverse[edge["target"]].add(edge["reader"])
    peers = {Path(p).stem: p for p in mixed if p.startswith(T) and p.endswith(".py") and "/" not in p[len(T):]}
    recipes = []
    hints = scan["recipe_hints"]
    require(len(hints) == 117 and sum(r["git_hint"] for r in hints) == 37, "recipes")
    for i, hint in enumerate(hints):
        p = hint["path"]
        name, revision = owners.get(p, ("NovaOS", OS))
        repo = c.ROOT if name == "NovaOS" else foundation / name
        raw = c.blob(repo, revision, p)
        require(raw == (reference / p).read_bytes(), p)
        if i == 1:
            require(c.digest(c.blob(c.ROOT, c.BASE, p)) == hint["sha256"], p)
            require(b"user/ethernet/config_app.rs" not in raw, "old Shell input")
        else:
            require(c.digest(raw) == hint["sha256"], p)
        text = raw.decode()
        git_lines = [j for j, line in enumerate(text.splitlines(), 1) if old.GIT.search(line)]
        imports = []
        if p.endswith(".py"):
            for node in ast.walk(ast.parse(text, filename=p)):
                names = ([node.module] if isinstance(node, ast.ImportFrom)
                         else [a.name for a in node.names] if isinstance(node, ast.Import) else [])
                for module in names:
                    if module in peers:
                        target = peers[module]
                        imports.append([node.lineno, target])
                        reverse[target].add(p)
        recipes.append(dict(id=i, path=p, owner=name, revision=revision, sha256=c.digest(raw),
                            git_hint_07B=hint["git_hint"], git_lines=git_lines,
                            possible_python_edges=sorted(imports), treatment=route(i)))
    # Literal and import leads include inactive branches and similarly named
    # modules. Never turn this reachability estimate into observed execution.
    by_path = {}
    for p, row in files.items():
        previous = scan["files"][p]
        direct = sorted(reverse[p])
        upstream = old.closure(reverse, p)
        hints = {r[1] for r in previous["literal_hints"]}
        candidates = [r["id"] for r in recipes if r["path"] in hints | set(upstream) | {p}]
        by_path[p] = dict(**row, decision="withdraw NovaOS copy only", provider=c.NET,
                          original=OS, access="same path in verified assembly",
                          reason="restored exact object, owners and recipe routes checked, suspended revisions retained",
                          historical_links=previous["links"], recipe_candidates=candidates,
                          possible_direct=direct, possible_upstream=upstream,
                          prior_kernel_inputs=previous["measured_kernel_dep_info"],
                          prior_reader_inputs=previous["measured_reader_dep_info"])
    return {"decisions.json": encoded(dict(files=by_path, retained_notice=lock["notices"],
                                           retained_neighbours={p: r for p, r in mixed.items() if p not in files})),
            "recipes.json": encoded(recipes), "navigation.json": encoded(docs), "index.md": index}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "foundation"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    cli.add_argument("--write", action="store_true", help="create new records only")
    args = cli.parse_args()
    for name, value in review(args.reference, args.foundation).items():
        path = HERE / name
        if args.write:
            with path.open("x", encoding="utf-8") as out:
                out.write(value)
        require(path.read_bytes() == value.encode(), name)
        print(name, c.sha(path))
