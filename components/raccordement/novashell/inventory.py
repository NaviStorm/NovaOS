#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""06C preparation. Separate measured dependency closures from static review leads."""
import argparse
import hashlib
from collections import defaultdict
import json
from pathlib import Path
import posixpath
import re
import subprocess as sp
from urllib.parse import unquote, urlsplit

from compare import BASE, SHELL, check, read

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
LINK = re.compile(r'''(?:\]\(\s*<?|^\s{0,3}\[[^\]\n]+\]:\s*<?|(?:href|src)=["'])([^)\s>"']+)''', re.M)
FAMILY = re.compile(r'''components[/\\]+(?:shell|vi)\b|(?:shell|vi)/main\.rs|\b(?:nsh|vi_memoire|vi_wire|netctl_command|exec_reference_lab|session_auth_lab)\b|(?:nsh|shell|vi)\.elf''')
GIT = re.compile(r'''(?:\bgit\b|\.git/|ls-files|rev-parse)''')
MOD = re.compile(r'#\s*\[\s*path\s*=\s*"([^"]+)"\s*\]|(?:^|\s)mod\s+(\w+)\s*;', re.M)


def sources():
    raw = sp.check_output(["git", "ls-tree", "-rz", BASE], cwd=REPO)
    with sp.Popen(["git", "cat-file", "--batch"], cwd=REPO, stdin=sp.PIPE, stdout=sp.PIPE) as git:
        for row in raw.decode().split("\0")[:-1]:
            spec, path = row.split("\t", 1)
            if not (path.endswith((".md", ".rs", ".toml", ".py", ".sh", ".html", ".json", ".txt",
                                   ".sha256", ".yml", ".yaml", ".patch", ".diff", ".tsv", ".csv", "Makefile", "SHA256SUMS"))
                    or "manifest" in Path(path).name.lower()):
                continue
            oid = spec.split()[2]
            git.stdin.write(oid.encode() + b"\n")
            git.stdin.flush()
            obj, kind, size = git.stdout.readline().split()
            check(obj.decode() == oid and kind == b"blob", path)
            data = git.stdout.read(int(size))
            check(len(data) == int(size) and git.stdout.read(1) == b"\n", path)
            if b"\0" not in data:
                yield path, data.decode(errors="replace")
        git.stdin.close()
        check(git.wait() == 0, "cat-file")


def target(doc, raw):
    uri = urlsplit(raw)
    name = unquote(uri.path)
    if uri.netloc:
        match = re.match(r"/(?:NaviStorm/NovaOS|NovaOS-Foundation/NovaShell)/(?:blob|tree)/[^/]+/(.*)", name)
        return match[1] if match else ""
    if uri.scheme or not name:
        return ""
    return posixpath.normpath(name[1:] if name.startswith("/") else posixpath.join(posixpath.dirname(doc), name))


def audit(shell, comparison, network, assembly):
    lock = read(HERE.parents[1] / "novashell.lock.json")
    check(lock["commit"] == SHELL and comparison["supplier"] == SHELL, "revision")
    ownership = read(shell / "migration/evidence/ownership.json")
    files = lock["files"]
    check(set(ownership["files"]) == set(files) | {"components/LICENSE"}, "ownership")
    edges, links, mentions, recipes, documents, proof = defaultdict(set), [], defaultdict(set), {}, [], []
    directories = {"components/shell", "components/vi"}
    citations = defaultdict(set)
    for path, text in sources():
        for digest in set(re.findall(r"(?<![a-fA-F0-9])[a-fA-F0-9]{64}(?![a-fA-F0-9])", text)):
            citations[digest.lower()].add(path)
        if path.endswith(".rs"):
            override = None
            for match in MOD.finditer(text):
                if match[1]:
                    override = match[1]
                    continue
                name = posixpath.normpath(posixpath.join(posixpath.dirname(path), override or match[2] + ".rs"))
                override = None
                if name in files and path != name:
                    edges[name].add(path)
        # Match split path expressions too. Never infer execution from a text match.
        compact = re.sub(r'''["'\s(),]+''', "", text) if path.endswith((".py", ".sh", "Makefile")) else ""
        if path.endswith((".patch", ".diff", ".py")):
            for name in files:
                stem = Path(name).stem
                if name in text or (stem.endswith("_lab") or stem == "stream_display") and re.search(
                        r"\b" + stem + r"\b", text):
                    edges[name].add(path)
        hits = sorted(n for n in files if n in text or (compact and n in compact))
        for name in hits:
            mentions[name].add(path)
        related = bool(hits or FAMILY.search(text) or "components/shell" in compact or "components/vi" in compact)
        if path.endswith((".md", ".html")):
            if related:
                documents.append(path)
            for match in LINK.finditer(text):
                url = match[1]
                name = target(path, url).rstrip("/")
                if name in files or name in directories:
                    links.append(dict(document=path, line=text.count("\n", 0, match.start()) + 1,
                                      target=name, original=url))
        elif path.endswith((".sh", ".py", ".patch", ".diff", "Makefile", ".toml", ".yml", ".yaml")):
            broad = "components" in text and GIT.search(text) and re.search(r'archive|ls-files|worktree|git show', text)
            if related or broad:
                recipes[path] = dict(git_hint=bool(GIT.search(text)), literal=hits,
                                     scope="shell lead" if related else "review whole-tree Git export",
                                     policy=("checked Make targets" if path == "novaOS/Makefile" else
                                             "manifest via checked assembly" if path == "components/Cargo.toml" else
                                             "review raw invocation or replay at original revision"))
        elif related and not path.endswith(".rs"):
            proof.append(path)
    edges["components/shell/main.rs"].add("components/Cargo.toml#nsh")
    edges["components/vi/main.rs"].add("components/Cargo.toml#vi")
    edges["novaOS/tests/vi_memoire.rs"].add("novaOS/Makefile#vi-memoire-test")
    for path in ("novaOS/user/ethernet/config_app.rs", "novaOS/user/ethernet/client.rs"):
        check("netctl_command.rs" in (assembly / path).read_text(), path)
        edges["components/shell/netctl_command.rs"].add(path)
    for link in links:
        name = link["target"]
        check(name in files, name)
        data = sp.check_output(["git", "show", BASE + ":" + name], cwd=REPO)
        check(hashlib.sha256(data).hexdigest() == files[name]["sha256"], name)
        anchor = urlsplit(link["original"]).fragment
        if anchor:
            check(anchor == "L197" and b"fn reply(" in data.splitlines()[196], link)
        link["review_url"] = "https://github.com/NovaOS-Foundation/NovaShell/blob/" + SHELL + "/" + name + ("#" + anchor if anchor else "")
    evidence = {}
    for doc in sorted({x["document"] for x in links}):
        digest = hashlib.sha256(sp.check_output(["git", "show", BASE + ":" + doc], cwd=REPO)).hexdigest()
        evidence[doc] = dict(sha256=digest, digest_mentions=sorted(citations[digest]),
                             historical_url="https://github.com/NaviStorm/NovaOS/blob/" + BASE + "/" + doc)
    rows = {}
    for name, row in files.items():
        historic = ownership["files"][name]
        observed = {isa: sorted(k for k, deps in t["inputs"].items() if name in deps)
                    for isa, t in comparison["targets"].items()}
        check({k: sorted(v) for k, v in historic["observed"].items()} == observed, name)
        readers = sorted(k for k, t in network.items() if name in t["inputs"])
        static = sorted(edges[name] | set(historic["other_edges"]))
        docs = sorted({x["document"] for x in links if x["target"] in (name, posixpath.dirname(name))})
        rows[name] = dict(**row, role_detail=historic["role"], compiler_closure=observed,
                          network_compile_only=readers, static_review=static, linked_from=docs,
                          literal_mentions=sorted(mentions[name]), digest_mentions=sorted(citations[row["sha256"]]), decision="keep unchanged in 06B",
                          next_review="restore and check readers, citations and frozen profiles before any removal",
                          original=BASE, import_commit=SHELL)
    return dict(base=BASE, compiled_at=comparison["revision"], files=rows, shared_notice=lock["notices"],
                links=links, linked_documents=evidence, documents_to_review=documents, possible_records=proof, recipe_leads=recipes,
                shared_library_readers=ownership["common_library"], other_inputs=ownership["observed_external"],
                limits="Static leads include inactive profiles and incidental mentions. Only dep-info measures compiled inputs. See report for dynamic, historical and suspended consumers.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("shell", "comparison", "network", "assembly"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    print(json.dumps(audit(args.shell, read(args.comparison), read(args.network), args.assembly),
                     indent=2, sort_keys=True))
