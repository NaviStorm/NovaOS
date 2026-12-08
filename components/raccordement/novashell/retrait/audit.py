#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Historical inputs for the 06C review. Read committed objects, including after withdrawal."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess as sp
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "1311086c7189b156b9ad3d6402cd023a43f6548c"
SHELL = "b9e283e801f67ebc536d7ae235f768375cd03da3"
PREFIX = HERE.relative_to(ROOT).as_posix() + "/"
OS_URL = "https://github.com/NaviStorm/NovaOS/blob/" + BASE + "/"
SH_URL = "https://github.com/NovaOS-Foundation/NovaShell/blob/" + SHELL + "/"
LOCK = "components/novashell.lock.json"
OLD = "components/raccordement/novashell/evidence/consumers.json"
LINK = re.compile(r'''(?:\]\(\s*<?|^\s{0,3}\[[^\]\n]+\]:\s*<?|(?:href|src)=["'])([^)\s>"']+)''', re.M)
HINT = re.compile(r'components[/\\]+(?:shell|vi)\b|(?:shell|vi)/main\.rs|\b(?:nsh|vi_memoire|vi_wire|netctl_command|exec_reference_lab|session_auth_lab)\b|(?:nsh|shell|vi)\.elf')
GIT = re.compile(r'\bgit\b|\.git/|ls-files|rev-parse')
TOOL = re.compile(r'\b(?:cargo|rustc|make|rustup)\b')
SHA = re.compile(r'(?<![a-fA-F0-9])[a-fA-F0-9]{64}(?![a-fA-F0-9])')


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args, repo=ROOT):
    return sp.check_output(["git", "-c", "protocol.allow=never", "-C", repo, *args])


def blob(name, rev=BASE, repo=ROOT):
    return git("show", rev + ":" + name, repo=repo)


def tree(rev, repo=ROOT):
    return {name: spec.split() for row in git("ls-tree", "-rz", rev, repo=repo).decode().split("\0")[:-1]
            for spec, name in [row.split("\t", 1)]}


def texts(entries):
    with sp.Popen(["git", "-C", ROOT, "cat-file", "--batch"], stdin=sp.PIPE, stdout=sp.PIPE) as proc:
        for name, (_, kind, oid) in entries.items():
            require(kind == "blob", name)
            proc.stdin.write(oid.encode() + b"\n")
            proc.stdin.flush()
            observed, typ, size = proc.stdout.readline().split()
            require(observed.decode() == oid and typ == b"blob", name)
            raw = proc.stdout.read(int(size))
            require(len(raw) == int(size) and proc.stdout.read(1) == b"\n", name)
            if b"\0" not in raw:
                yield name, raw.decode(errors="replace")
        proc.stdin.close()
        require(proc.wait() == 0, "cat-file")


def routing(name, text):
    if name == "components/Cargo.toml":
        return "assembled manifest for nsh and vi, invoke via checked run"
    if name == "components/check_sdk_registry.py":
        return "current registry, private index overlays imported paths"
    if name == "components/novacoreutils.py":
        return "current assembler and pre-tool gate"
    if name == "novaOS/Makefile":
        return "current sources-check prerequisites, including kernel and vi memory"
    active = {
        "components/integrator_source.py": "current Git exporter filters paths before opening retained blobs",
        "components/novadrivers_source.py": "current neighbour check after Shell installation",
        "components/novashell_source.py": "current provider, fixed paths verified from Git objects",
        "components/test_novacoreutils.py": "current tests import shell files into private fixtures",
        "components/raccordement/novashell/prove_origin.py": "current missing-blob fixture builds from supplier",
        "components/raccordement/novashell/readers.py": "checked compilation of both consumers of netctl_command",
        "components/raccordement/novashell/test_assembly.py": "current negative tests, historical witness read by explicit Git SHA",
        "components/raccordement/novashell/test_export.py": "current synthetic export tests",
    }
    if name in active:
        return active[name]
    if name.startswith("components/raccordement/"):
        return "migration evidence at its own campaign revision"
    if name.startswith("novaOS/user/novaauth/"):
        return "frozen authentication context, retain its checkout, patches and original Git inputs"
    if name.endswith((".patch", ".diff")):
        return "historical instrumentation, keep original patch base"
    if "/novafs_t" in name:
        return "transaction experiment, retain pinned campaign base, private copies and original scripts"
    if "/nsh_6" in name:
        return "historical shell profile, replay at original campaign revision"
    if name.endswith("Cargo.toml"):
        return "separate manifest, textual lead only"
    if name.startswith("novaOS/tests/vi"):
        return "editor guest or private fixture, use assembled kernel for current Make targets and original snapshot for experiments"
    if name.startswith("novaOS/tests/nsh"):
        return "shell guest or private instrumentation, use assembled kernel for current Make targets and original snapshot for experiments"
    if GIT.search(text):
        return "Git or archive context, retain original campaign revision and its own selected refs"
    if TOOL.search(text):
        return "tool or build lead, use checked assembly for current commands, retain historical profile otherwise"
    return "indirect or textual lead, preserve original inputs for replay, no current source read established"


def scan(shell):
    files = tree(BASE)
    lock = json.loads(blob(LOCK))
    old = json.loads(blob(OLD))
    require(lock["commit"] == SHELL and set(old["files"]) == set(lock["files"]), "scope")
    supplier = tree(SHELL, shell)
    restored = {}
    for name, spec in (lock["files"] | lock["notices"]).items():
        raw = blob(name)
        require(files[name] == supplier[name] == [spec["mode"], "blob", spec["blob"]], name)
        require(raw == blob(name, SHELL, shell) and digest(raw) == spec["sha256"], name)
        restored[name] = raw
    leads = old["recipe_leads"]
    recipes, links, citations, touched = {}, [], defaultdict(set), defaultdict(set)
    more = {}
    for name, text in texts(files):
        for value in set(SHA.findall(text)):
            citations[value.lower()].add(name)
        if name in leads or name.endswith((".py", ".sh", ".toml", ".patch", ".diff", "Makefile")):
            lines = text.splitlines()
            direct = [i for i, line in enumerate(lines, 1) if HINT.search(line)]
            git_lines = [i for i, line in enumerate(lines, 1) if GIT.search(line)]
            tools = [i for i, line in enumerate(lines, 1) if TOOL.search(line)]
            paths = [n for n in lock["files"] if n in text]
            if name in leads or direct or paths or ("components" in text and git_lines):
                for n in paths:
                    touched[n].add(name)
                record = dict(snapshot=OS_URL + name, blob=files[name][2], handling=routing(name, text),
                              git_lines=git_lines, shell_lines=direct, tool_lines=tools, path_strings=paths,
                              revisions_in_text=sorted(set(re.findall(r"\b[0-9a-f]{40}\b", text))))
                if name in leads:
                    require(bool(git_lines) == leads[name]["git_hint"], name)
                    recipes[name] = record
                else:
                    more[name] = record
        if not name.lower().endswith((".md", ".markdown", ".html", ".htm", ".rst")):
            continue
        for match in LINK.finditer(text):
            original = match[1]
            url = urlsplit(original)
            if url.scheme or url.netloc or not url.path:
                continue
            path = unquote(url.path)
            target = posixpath.normpath(path[1:] if path.startswith("/") else posixpath.join(posixpath.dirname(name), path))
            if target not in lock["files"] and target not in ("components/shell", "components/vi"):
                continue
            anchor = url.fragment
            if anchor:
                require(anchor == "L197" and b"fn reply(" in restored[target].splitlines()[196], original)
            require(target in restored, target)
            links.append(dict(document=name, line=text.count("\n", 0, match.start()) + 1,
                              original=original, target=target, review_url=SH_URL + target + ("#" + anchor if anchor else "")))
    require(set(recipes) == set(leads) and len(recipes) == 162, "recipes")
    require(sum(bool(v["git_lines"]) for v in recipes.values()) == 40, "Git leads")
    key = lambda row: (row["document"], row["line"], row["original"], row["target"], row["review_url"])
    require(not (Counter(map(key, old["links"])) - Counter(map(key, links))), "missing earlier links")
    docs = {}
    for name in sorted({x["document"] for x in links}):
        h = digest(blob(name))
        earlier = old["linked_documents"].get(name, {})
        if earlier:
            require(earlier["sha256"] == h, name)
        docs[name] = dict(sha256=h, history=OS_URL + name, citations=sorted(citations[h]),
                          cited_before_06B=bool(earlier.get("digest_mentions")),
                          decision="preserve recorded bytes, navigate at 06B")
    decisions = {}
    for name, row in old["files"].items():
        observed = row["compiler_closure"]
        network = row["network_compile_only"]
        indirect = sorted(set().union(*observed.values()))
        require(row["static_review"] or indirect or network, name)
        history = set(row["static_review"]) | touched[name]
        history.update(n for n, entry in leads.items() if name in entry["literal"])
        # Preserve feature and instrumentation dependencies, including indirect consumers.
        contexts = ["all nine suspended trees keep their own revisions"]
        if name == "components/shell/netctl_command.rs":
            history.update(["novaOS/user/ethernet/client.rs", "novaOS/user/ethernet/config_app.rs",
                            "novaOS/user/ethernet/tcp_app.rs"])
        if name == "components/shell/main.rs":
            history.update(["novaOS/tests/novafs_t4/client.rs", "novaOS/tests/novafs_t5/client.rs"])
        if name.startswith("components/shell/"):
            contexts.extend(["R2 shell/session instrumentation", "T4/T5 optional clients and historical Git exports"])
        if name.startswith("components/vi/") or "/vi" in name:
            contexts.append("private vi snapshots, tests and T5 instrumentation")
        decisions[name] = dict(decision="remove tracked copy only", provider=SH_URL + name,
                               recovery=OS_URL + name, restored=True, mode=row["mode"], blob=row["blob"],
                               sha256=row["sha256"], role=row["role_detail"], observed=observed,
                               network_compile_only=network, static_or_recipe_leads=sorted(history),
                               historical_contexts=contexts, digest_mentions=sorted(citations[row["sha256"]]),
                               readers="verified assembly at original path" if indirect or network else
                                       "conditional source available in assembly, retain original profile for replay",
                               rationale="identical restored object, ordinary readers served by import, historical readers retain original revisions")
    require(all(v["citations"] for v in docs.values()), "review new document")
    require(not citations[digest(blob("components/README.md"))], "navigation protected")
    return dict(base=BASE, supplier=SHELL, decisions=decisions, preserved_notice=lock["notices"],
                reviewed=recipes, additional_leads=more, documents=docs, links=links,
                navigation_digest_mentions=sorted(citations[digest(blob("components/README.md"))]),
                limits="Static lines and revisions are review leads only. Snapshot URLs locate the recipe, not necessarily its original execution revision. Resolve campaign inputs from the dated proof. No replay of suspended profiles.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("restored", type=Path)
    print(json.dumps(scan(cli.parse_args().restored), indent=2, sort_keys=True))
