#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Plan only. Analyse the immutable base and the six-provider reference export."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import posixpath
import re
import subprocess as sp
import sys
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import BASE, NET, ROOT, blob, check, digest, identity, nc, read, sources

LINK = re.compile(r"""(?:\]\(\s*<?|^\s{0,3}\[[^\]\n]+\]:\s*<?|(?:href|src)\s*=\s*["']|<(?=https://github.com/))([^)\s>"']+)""", re.M)
HEX = re.compile(r"(?<![a-fA-F0-9])[a-fA-F0-9]{64}(?![a-fA-F0-9])")
FAMILY = re.compile(r"ethernet_v1|user[/\\]+ethernet\b|net-(?:q35|arm)-lab|NOVAOS_ETH3|tcp_app\.rs|netctl_command\.rs|net_trames")
GIT = re.compile(r"\bgit\b|\.git/|ls-files|rev-parse")
RECIPE = {".py", ".sh", ".bash", ".zsh", ".mk", ".yml", ".yaml", ".patch", ".diff"}
CODE = {".rs", ".toml", ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp"}
DIRS = {nc.net.TEST.rstrip("/"), nc.net.USER.rstrip("/")}


def base_text():
    rows = nc.git(ROOT, "ls-tree", "-rz", BASE)
    with sp.Popen(["git", "cat-file", "--batch"], cwd=ROOT, env=nc.ENV,
                  stdin=sp.PIPE, stdout=sp.PIPE) as git:
        for item in rows.decode().split("\0")[:-1]:
            spec, path = item.split("\t", 1)
            if spec.split()[1] != "blob":
                continue
            oid = spec.split()[2].encode()
            git.stdin.write(oid + b"\n")
            git.stdin.flush()
            obj, kind, size = git.stdout.readline().split()
            data = git.stdout.read(int(size))
            check(obj == oid and kind == b"blob" and len(data) == int(size)
                  and git.stdout.read(1) == b"\n", path)
            if b"\0" not in data:
                yield path, data
        git.stdin.close()
        check(git.wait() == 0, "cat-file")


def target(doc, raw):
    uri = urlsplit(raw)
    path = unquote(uri.path)
    if uri.netloc:
        m = re.fullmatch(r"/(NaviStorm/NovaOS|NovaOS-Foundation/NovaNet)/(?:blob|tree)/([^/]+)/(.+)", path)
        if uri.hostname == "github.com" and m:
            return m[3], m[1] + "@" + m[2], uri.fragment
        return "", "", ""
    if uri.scheme or not path:
        return "", "", ""
    path = path[1:] if path.startswith("/") else posixpath.join(posixpath.dirname(doc), path)
    return posixpath.normpath(path), "relative", unquote(uri.fragment)


def closure(edges, start):
    found, pending = set(), [start]
    while pending:
        for p in edges[pending.pop()]:
            if p != start and p not in found:
                found.add(p)
                pending.append(p)
    return sorted(found)


def inspect_mixed(reference, owners):
    # Literal source statements, including conditional imports, are evidence
    # of source dependencies only. The compiler records actual profile inputs.
    pattern = re.compile(r'^\s*(?:from\s+[\w.]+\s+import\s|import\s+|#\s*include\s*["<])'
                         r'|#\[\s*path\s*=|\bmod\s+\w+\s*;|\binclude(?:_bytes|_str)?!\s*\(')
    result = {}
    for n in sorted(owners):
        if Path(n).suffix in CODE | {".py"}:
            lines = (reference / n).read_text().splitlines()
            result[n] = [[i, line.strip()] for i, line in enumerate(lines, 1)
                         if not line.lstrip().startswith("//") and pattern.search(line)]
    return result


def dynamic(reference, edges):
    # These entry points form names at run time, so literal filename scans
    # alone miss them. Assert the relevant source tokens when refreshing.
    def path(reader, token, targets):
        lines = (reader.read_text()).splitlines()
        line = next(i for i, s in enumerate(lines, 1) if token in s)
        name = str(reader.relative_to(ROOT if reader.is_relative_to(ROOT) else reference))
        for target in targets:
            check((reference / target).is_file(), target)
            edges.append(dict(kind="recipe selection", reader=name, line=line, target=target,
                              reader_owner="NovaKernel" if name.endswith("kernel/build.rs") else "NovaOS",
                              target_owner="NovaNet"))

    user, test = nc.net.USER, nc.net.TEST
    path(reference / "novaOS/tests/vtd_natif/pilote.py", 'f"user/ethernet/{role}.rs"',
         [user + n + ".rs" for n in ("application_pci", "client", "service")])
    for name in ("service", "client"):
        path(reference / "novaOS/kernel/build.rs", '"ethernet/' + name + '"', [user + name + ".rs"])
    recipes = Path(__file__).resolve().with_name("recipes.py")
    path(recipes, 'src / (name + ".rs")', [test + n + ".rs" for n in (
        "lib", "ipv4", "socle", "udp_tests", "tcp_tests", "config_tests", "auto_tests")])
    path(recipes, '"vecteurs.py"', [test + "vecteurs.py"])
    path(reference / test / "vecteurs.py", '"vecteurs.bin"', [test + "vecteurs.bin"])


def recipe_policy(name):
    if name == "novaOS/kernel/build.rs" or name == "novaOS/tests/vtd_natif/pilote.py":
        return "nested build input via verified Make, keep paths"
    if name in ("components/novadrivers_source.py", "components/novashell_source.py"):
        return "provider control, use current seven-provider revision"
    if name in ("components/raccordement/novashell/readers.py", "components/raccordement/novadrivers/direct.py"):
        return "checked assembly witness, preserve original campaign conditions"
    if name.startswith("components/raccordement/"):
        return "historical audit/test, consult its campaign commit"
    return "only inside checked assembly when compatible, otherwise original campaign Git tree"


def inventory(reference, net, comparison):
    lock = nc.net.pin()
    files = lock["files"]
    boundary = json.loads(blob(net, NET, "migration/evidence/boundary.json"))
    check(identity(sources(reference)) == comparison["before"] and comparison["base"] == BASE, "base")
    edges = boundary["static_candidates_only"]
    dynamic(reference, edges)
    reverse = defaultdict(set)
    for edge in edges:
        reverse[edge["target"]].add(edge["reader"])
    pattern = re.compile(r"(?<![a-zA-Z0-9_])(" + "|".join(sorted(
        {re.escape(Path(p).name) for p in files})) + r")(?![a-zA-Z0-9_])")
    mentions, scripts, hashes = defaultdict(list), [], defaultdict(set)
    documents, links, refs = {}, [], defaultdict(list)
    seen = {}

    def inspect(path, data, context):
        sig = digest(data)
        if seen.get(path) == sig:
            return
        seen[path] = sig
        suffix = Path(path).suffix.lower()
        name = Path(path).name
        text = data.decode(errors="replace")
        for value in set(HEX.findall(text)):
            hashes[value.lower()].add(context + ":" + path)
        if suffix in (".md", ".markdown", ".html", ".htm"):
            for m in LINK.finditer(text):
                dest, location, anchor = target(path, m[1])
                if dest not in files and dest not in DIRS:
                    continue
                status = "external revision, inspect separately"
                if location in ("relative", "NaviStorm/NovaOS@" + BASE, "NovaOS-Foundation/NovaNet@" + NET):
                    status = "directory" if dest in DIRS else "present"
                    if anchor:
                        lines = re.fullmatch(r"L(\d+)(?:-L?(\d+))?", anchor)
                        if dest in files and lines:
                            start, stop = int(lines[1]), int(lines[2] or lines[1])
                            check(1 <= start <= stop <= len((reference / dest).read_bytes().splitlines()), m[1])
                            status = "line range checked"
                        else:
                            status = "manual fragment review"
                key = context + ":" + path
                documents[key] = sig
                refs[dest].append(len(links))
                links.append(dict(document=key, line=text.count("\n", 0, m.start()) + 1,
                                  raw=m[1], target=dest, anchor=anchor, scope=location, check=status))
            return
        if suffix not in RECIPE | CODE and name != "Makefile":
            return
        hits = [i for i, line in enumerate(text.splitlines(), 1) if FAMILY.search(line)]
        explicit = []
        for m in pattern.finditer(text):
            leaf = m[1]
            for f in (nc.net.TEST + leaf, nc.net.USER + leaf):
                if f not in files:
                    continue
                prefix = text[max(0, m.start() - 112):m.start()]
                if (Path(path).parent == Path(f).parent or prefix.endswith(f[:-len(leaf)][7:])
                        or (hits and leaf not in ("lib.rs", "client.rs", "tests.rs", "wire.rs", "bench.rs"))):
                    mentions[f].append([context, path, text.count("\n", 0, m.start()) + 1])
                    explicit.append(f)
        if (hits or explicit or path.startswith(nc.net.TEST)) and (
                suffix in RECIPE or name in ("Makefile", "build.rs")):
            scripts.append(dict(context=context, path=path, use=recipe_policy(path), lines=hits, git_hint=bool(GIT.search(text)),
                                names=sorted(set(explicit)), sha256=sig))

    for path, data in base_text():
        inspect(path, data, "base")
    for path in sorted(sources(reference)):
        p = reference / path
        if p.suffix.lower() in RECIPE | CODE | {".md", ".html"} or p.name == "Makefile":
            inspect(path, p.read_bytes(), "assembly-specific")
    docs = {}
    for key, sig in documents.items():
        historical = re.search(r"/(?:validation|evidence|preuves|qualification|retrait|raccordement)/", key)
        docs[key] = dict(sha256=sig, digest_mentions=sorted(hashes[sig]),
                         review="preserve/index" if hashes[sig] or historical else "review navigation and campaign role")
    rows = {}
    for path, row in files.items():
        measured = [k for k, v in comparison["profiles"].items() if path[7:] in v["linked"]]
        readers = [k for k, v in comparison["readers"].items() if path in v["inputs"]]
        role = {".bin": "binary corpus, preserve byte identity and generator",
                ".py": "peer, replay or corpus helper", ".c": "Darwin host helper",
                ".rs": "service or module" if path.startswith(nc.net.USER) else "test or model"}
        rows[path] = dict(**row, provider="NovaNet@" + NET, use=role[Path(path).suffix],
                          measured_kernel_dep_info=measured, measured_reader_dep_info=readers,
                          direct_candidates=sorted(reverse[path]), upstream_candidates=closure(reverse, path),
                          literal_hints=mentions[path], links=refs[path], historical_context=BASE,
                          suspension="keep pinned original worktrees and recipes at their own revisions",
                          proposal="keep in 07B; conditional withdrawal only after restore, consumer and navigation review")
    return dict(base=BASE, provider=NET, files=rows, shared_notice=lock["notices"],
                directory_links={p: refs[p] for p in sorted(DIRS)}, links=links, documents=docs,
                mixed_statements=inspect_mixed(reference, boundary["mixed_owners"]),
                recipe_hints=scripts, static_edges=edges, mixed_owners=boundary["mixed_owners"],
                limits="Base and differing assembly texts. Zero-based link indices. Static candidates and Git/digest hits need review. No execution inferred. No external URL availability claim.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("reference", "net", "comparison"):
        cli.add_argument(key, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    print(json.dumps(inventory(args.reference, args.net, read(args.comparison)),
                     indent=2, sort_keys=True, ensure_ascii=False))
