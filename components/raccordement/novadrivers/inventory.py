#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""05C review inputs. Static edges and textual leads are distinct from dependency traces."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import posixpath
import re
import subprocess as sp
import sys
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import BASE, TECH, HERE, check, digest, evidence, nc

LINK = re.compile(r'''(?:\]\(\s*<?|^\s{0,3}\[[^\]\n]+\]:\s*<?|(?:href|src)=["'])([^)\s>"']+)''', re.M)
GIT = re.compile(r'''(?:\bgit(?:\s+["'-]|["'],|\s+(?:show|archive|diff|ls-|rev-|worktree|status))|\.git/)''')
FAMILY = re.compile(r'catalogue[-_]pilotes|gestionnaire[-_]pilotes|gestionnaire[-_]4d|killer[-_]e2400|'
                    r'ethernet[-_]pci|virtio_net|device_inventory|nvme_driver|user/edu|net_preparation|'
                    r'input/(?:driver|hid|set2)|nvme_diagnostic|lecture_bornee|reprise_wire|edu_protocol')
HISTORY = "consult-at-base"
CHECKED = "checked-assembly"
REVIEW = "review-before-removal"


def tree():
    return {name: spec.split() for spec, name in
            (row.split("\t", 1) for row in nc.git(HERE.parents[2], "ls-tree", "-rz", BASE).decode().split("\0") if row)}


def texts(entries):
    with sp.Popen(["git", "cat-file", "--batch"], cwd=HERE.parents[2], env=nc.ENV,
                  stdin=sp.PIPE, stdout=sp.PIPE) as process:
        for name, (_, kind, oid) in sorted(entries.items()):
            if kind != "blob" or not (name.endswith((".md", ".py", ".sh", ".toml", ".rs", ".txt",
                                                      ".json", ".sha256", ".yml", ".yaml", ".html"))
                                       or name.endswith(("Makefile", "SHA256SUMS"))):
                continue
            process.stdin.write(oid.encode() + b"\n")
            process.stdin.flush()
            key, kind, size = process.stdout.readline().split()
            check(key.decode() == oid and kind == b"blob", name)
            raw = process.stdout.read(int(size))
            check(len(raw) == int(size) and process.stdout.read(1) == b"\n", name)
            yield name, raw.decode(errors="replace")
        process.stdin.close()
        check(process.wait() == 0, "cat-file")


def closure(start, reverse):
    seen, pending = {start}, [start]
    while pending:
        for caller in reverse[pending.pop()]:
            if caller not in seen:
                pending.append(caller)
                seen.add(caller)
    return sorted(seen - {start} - reverse[start])


def audit(repo):
    lock, old = evidence(repo)
    files = lock["files"]
    graph = old("consumers")
    entries = tree()
    reports = {"novaOS/" + n for n in nc.drivers.REPORTS}
    names = set(files) | reports | {nc.drivers.NOTICE}
    directories = {str(d) for n in files for d in Path(n).parents if len(d.parts) >= 3}
    checksums = {}
    for name in sorted(names):
        mode, kind, oid = entries[name]
        data = nc.git(HERE.parents[2], "show", BASE + ":" + name)
        check(kind == "blob" and nc.git(HERE.parents[2], "ls-tree", BASE, name) == nc.git(HERE.parents[2], "ls-tree", TECH, name), name)
        checksums[name] = digest(data)
        if name not in reports:
            row = (files | lock["notices"])[name]
            check([mode, oid, digest(data)] == [row["mode"], row["blob"], row["sha256"]], name)
            for commit in (lock["projection"], lock["commit"]):
                check(nc.git(repo, "ls-tree", commit, name) == nc.git(HERE.parents[2], "ls-tree", BASE, name), name)
                check(nc.git(repo, "show", commit + ":" + name) == data, name)
    # Dynamic user.join(format!("{source}.rs")) and 4D Cargo routes do not
    # appear as literal file names. Tie the reviewed lines to the immutable builder.
    builder = "novaOS/kernel/build.rs"
    constructor = nc.kernel.pin()["files"][builder]
    check(constructor["sha256"] == '490fa7402bb09cfd2644fa2b17fb0938ee1646d686d3cde1b94d5c68bf2fe161', "review builder again")
    edges = list(graph["literal_candidates"])
    for line, target, condition in (
        (116, "input/driver.rs", "input-6d-lab"), (128, "devices.rs", "ordinary"),
        (129, "edu.rs", "materiel-lab"), (130, "edu_dma.rs", "x86 vtd-lab"),
        (131, "nvme_driver.rs", "x86 nvme-lab, also nvme_rw_driver"),
        (135, "nvme_manager.rs", "x86 nvme-lab"), (140, "net_preparation.rs", "network feature"),
        (348, "gestionnaire-4d/acteur.ld", "4D linker"),
        (352, "gestionnaire-4d/preparer.py", "4D fixtures"),
        (362, "gestionnaire-4d/Cargo.toml", "4D Cargo directory"),
    ):
        path = "novaOS/user/" + target
        check(path in files, target)
        edges.append(dict(reader=builder, path=path, line=line, kind="reviewed builder " + condition))
    reverse = defaultdict(set)
    for edge in edges:
        reverse[edge["path"]].add(edge["reader"])
    by_hash = defaultdict(list)
    for n, value in checksums.items():
        by_hash[value].append(n)
    links, recipes, mentions = [], {}, defaultdict(list)
    keys = defaultdict(list)
    for n in names:
        for k in (n, n.removeprefix("novaOS/")):
            keys[k].append(n)
    paths = re.compile("|".join(map(re.escape, sorted(keys, key=lambda x: (-len(x), x)))))
    for name, text in texts(entries):
        if name.endswith((".md", ".html")):
            for match in LINK.finditer(text):
                url = match[1]
                target = unquote(url.split("#")[0].split("?")[0])
                if not target or ":" in target:
                    continue
                dest = posixpath.normpath(target[1:] if target.startswith("/") else
                                          posixpath.join(posixpath.dirname(name), target))
                if dest in names | directories or name in files:
                    links.append(dict(reader=name, line=text.count("\n", 0, match.start()) + 1,
                                      target=dest, url=url, at_base=dest in entries or
                                      any(p.startswith(dest + "/") for p in entries),
                                      scope="outgoing" if name in files else "incoming"))
        script = name.endswith((".py", ".sh", "Makefile", ".yml", ".yaml"))
        if script and (FAMILY.search(text) or name in files or name == "novaOS/Makefile"):
            git_lines = [i for i, line in enumerate(text.splitlines(), 1) if GIT.search(line)]
            if name in ("novaOS/Makefile", "novaOS/tests/materiel_modeles.py",
                        "novaOS/boot/diagnostic-5e/regression.sh", "novaOS/user/gestionnaire-4d/preparer.py",
                        "novaOS/tests/killer_e2400/construire.py"):
                route = CHECKED
            elif name == "novaOS/tests/ethernet_pci/identifiants.py":
                route = "pinned-Linux-Git-input"
            elif git_lines or name.startswith(("novaOS/boot/", "novaOS/tests/gestionnaire_")):
                route = HISTORY
            else:
                route = REVIEW
            recipes[name] = dict(route=route, git_lines=git_lines,
                                 terms=sorted(set(FAMILY.findall(text))))
        # A hash hit is a reason to inspect a proof. It need not be a manifest.
        if not (script or name.endswith((".md", ".txt", ".json", ".sha256", "SHA256SUMS"))):
            continue
        for line, value in enumerate(text.splitlines(), 1):
            if any(k in value for k in ("user/", "tests/", "libs/", "novaOS/LICENSE")):
                for key in set(paths.findall(value)):
                    for n in keys[key]:
                        mentions[n].append([name, line, "path"])
            for h in set(re.findall(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])", value)):
                for n in by_hash.get(h, ()):
                    mentions[n].append([name, line, "digest"])
    # These current wrappers can invoke readers indirectly, without a family literal.
    for name in ("novaOS/boot/diagnostic-5e/construire.sh", "novaOS/boot/diagnostic-5w/construire.sh",
                 "components/check_sdk_registry.py", "components/novacoreutils.py"):
        recipes.setdefault(name, dict(git_lines=[], terms=[]))["route"] = CHECKED
    matrix = {}
    for name in sorted(files):
        if "/paquet/" in name or "/vecteurs/" in name and not name.endswith(".py"):
            reason = "signed-package-or-public-vector"
        elif name.endswith(".md"):
            reason = "documentation-and-relative-links"
        elif name.endswith(".gitattributes"):
            reason = "review-attributes-with-package"
        else:
            reason = "source-or-recipe"
        observed = graph["files"][name]
        route = CHECKED
        if name in recipes:
            route = recipes[name]["route"]
        elif reason != "source-or-recipe":
            route = "preserve-original-and-links"
        matrix[name] = dict(route=route, **files[name], action_now="keep", next_review=reason,
                            historical_restore=BASE, assembly_provider=lock["commit"],
                            direct_candidates=[e for e in edges if e["path"] == name], indirect_candidates=closure(name, reverse),
                            observed_05A=observed["observed"], mentions=sorted(mentions[name]),
                            links=[i for i, l in enumerate(links) if name in (l["reader"], l["target"])])
    retained = {n: dict(blob=entries[n][2], sha256=checksums[n], mode=entries[n][0],
                        reason="SDK shared MIT" if n not in reports else "NovaOS original evidence",
                        mentions=sorted(mentions[n]), links=[i for i, l in enumerate(links)
                                                           if n in (l["reader"], l["target"])])
                for n in sorted(names - files.keys())}
    return dict(base=BASE, verified=TECH, delivery=lock["commit"], manifest=lock["manifest_sha256"],
                counts=dict(Counter(v["next_review"] for v in matrix.values())),
                files=matrix, keep_outside_import=retained, links=links, recipes=recipes,
                mixed_inputs=graph["external"], builder=constructor, static_edges=edges)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("drivers", type=Path)
    print(json.dumps(audit(cli.parse_args().drivers), sort_keys=True, indent=2))
