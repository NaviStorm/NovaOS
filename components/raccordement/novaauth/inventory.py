#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Plan 08C. Literal references are candidates, never an execution trace."""
import argparse
import ast
from collections import defaultdict
import json
from pathlib import Path
import posixpath
import re
import sys
import tomllib
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import BASE, VERSION, ROOT, check, digest, nc, sources

A = nc.auth.ROOT
LINK = re.compile(r"""(?:\]\(\s*<?|^\s{0,3}\[[^\]\n]+\]:\s*<?|(?:href|src)\s*=\s*["']|<(?=https://github.com/))([^)\s>"']+)""", re.M)
HEX = re.compile(r"(?<![a-fA-F0-9])[a-fA-F0-9]{64}(?![a-fA-F0-9])")
FAMILY = re.compile(r"nova[-_]?auth|novaos[-_](identity|auth_session|recovery)|paquet_lab|pkg01|autorite_qemu|transport_qemu", re.I)
GIT = re.compile(r"\bgit\b|\.git/|ls-files|rev-parse")
CODE = {".rs", ".toml", ".c", ".h", ".cc", ".cpp", ".hpp", ".lock"}
SCRIPT = {".py", ".sh", ".bash", ".zsh", ".mk", ".yml", ".yaml", ".patch", ".diff"}
DOC = {".md", ".markdown", ".html", ".htm"}


def target(doc, raw):
    uri = urlsplit(raw)
    path = unquote(uri.path)
    if uri.netloc:
        m = re.fullmatch(r"/(NaviStorm/NovaOS|NovaOS-Foundation/\w+)/(?:blob|tree)/([^/]+)/(.+)", path)
        if uri.hostname == "github.com" and m:
            return m[3].rstrip("/"), m[1] + "@" + m[2], unquote(uri.fragment)
        return "", "", ""
    if uri.scheme or not path:
        return "", "", ""
    return posixpath.normpath(path.lstrip("/") if path.startswith("/") else
                             posixpath.join(posixpath.dirname(doc), path)), "relative", unquote(uri.fragment)


def closure(edges, start):
    found, pending = set(), [start]
    while pending:
        for reader in edges[pending.pop()]:
            if reader != start and reader not in found:
                found.add(reader)
                pending.append(reader)
    return sorted(found)


def inventory(reference, candidate):
    files = nc.auth.pin()["files"]
    retained = nc.auth.neighbours(nc.auth.pin())
    names = sources(reference)
    receipt = json.loads((reference / "components/.novacoreutils.json").read_bytes())
    check(receipt["novaOS"] == BASE, "use the 08A reference export")
    owners = {n: owner + "@" + pin["commit"] for owner, pin in (
        ("NovaSDK", nc.sdk.pin()), ("NovaKernel", nc.kernel.pin()), ("NovaDrivers", nc.drivers.pin()),
        ("NovaShell", nc.shell.pin()), ("NovaNet", nc.net.pin())) for n in pin["files"]}
    owners.update({n: "NovaAuth@" + VERSION for n in files})
    def owner(n):
        if n.startswith("novaFS/"):
            return "NovaFS@" + receipt["novaFS"]["commit"]
        if n.startswith("components/coreutils/"):
            return "NovaCoreUtils@" + receipt["coreutils"]["commit"]
        return owners.get(n, "NovaOS@" + BASE)

    edges, reverse, mentions = set(), defaultdict(set), defaultdict(list)
    scripts, hashes, docs, links, refs = [], defaultdict(set), {}, [], defaultdict(list)
    captures, parse_gaps, prose, embeddings, profiles = {}, [], {}, {}, {}
    dirs = {str(parent) for n in files for parent in Path(n).parents if str(parent).startswith(A.rstrip("/"))}
    def edge(reader, path, kind, line=0):
        name = posixpath.normpath(str(path))
        if name in names and reader != name:
            edges.add((reader, name, kind, line))
            reverse[name].add(reader)

    def dependencies(n, text):
        p = Path(n)
        if p.suffix == ".rs":
            for pattern, kind in ((r'#\[\s*path\s*=\s*"([^"]+)"', "path"),
                                  (r'\binclude(?:_bytes|_str)?!\s*\(\s*"([^"]+)"', "include")):
                for m in re.finditer(pattern, text):
                    edge(n, p.parent / m[1], kind, text.count("\n", 0, m.start()) + 1)
            for m in re.finditer(r'\bmod\s+(\w+)\s*;', text):
                for folder in (p.parent, p.with_suffix("")):
                    for part in (m[1]+".rs", m[1]+"/mod.rs"):
                        edge(n, folder / part, "module candidate", text.count("\n", 0, m.start()) + 1)
            if n in files:
                lines = [i for i, s in enumerate(text.splitlines(), 1) if "include_bytes!" in s]
                if lines:
                    captures[n] = lines
                    embeddings[n] = re.findall(r'include_bytes!\s*\(\s*env!\s*\(\s*"(\w+)"', text)
                    check(len(embeddings[n]) == len(lines), "review embedded inputs")
        if p.suffix == ".py":
            try:
                module = ast.parse(text)
            except SyntaxError:
                parse_gaps.append(n)
                return
            for node in ast.walk(module):
                if isinstance(node, ast.Import):
                    modules = [item.name for item in node.names]
                elif isinstance(node, ast.ImportFrom):
                    modules = [node.module] if node.module else [item.name for item in node.names]
                else:
                    continue
                for mod in modules:
                    leaf = mod.split(".")[-1] + ".py"
                    edge(n, p.parent / leaf, "Python sibling candidate", node.lineno)
                    if leaf == "paquet_lab.py":
                        edge(n, A+"service/"+leaf, "pkg01 import", node.lineno)
                    if FAMILY.search(text) or n.startswith(A):
                        for folder in ("autorite_qemu", "transport_qemu"):
                            edge(n, A+folder+"/"+leaf, "Python search path candidate", node.lineno)
        if p.name == "Cargo.toml":
            try:
                manifest = tomllib.loads(text)
            except tomllib.TOMLDecodeError:
                parse_gaps.append(n)
                return
            for m in re.finditer(r'\bpath\s*=\s*"([^"]+)"', text):
                path = p.parent / m[1]
                edge(n, path if path.suffix == ".rs" else path / "Cargo.toml", "Cargo path", text.count("\n", 0, m.start()) + 1)
            if "package" in manifest:
                for part in ("Cargo.lock", "src/lib.rs", "src/main.rs", "build.rs"):
                    edge(n, p.parent / part, "Cargo convention")
                if n.startswith(A):
                    for folder in ("tests", "examples", "src/bin"):
                        for q in (reference / p.parent / folder).glob("*.rs"):
                            edge(n, q.relative_to(reference), "conditional Cargo target")
                for group in ("test", "example", "bin"):
                    for item in manifest.get(group, []):
                        if "path" in item:
                            edge(n, p.parent / item["path"], "declared target")
                            if n.startswith(A):
                                profiles[str(p.parent / item["path"])] = item.get("required-features", [])

    def inspect(n, data, context, assembled):
        if b"\0" in data:
            return
        text = data.decode(errors="replace")
        key = context + ":" + n
        for h in set(HEX.findall(text)):
            hashes[h.lower()].add(key)
        p = Path(n)
        if p.suffix.lower() in DOC:
            hits = [i for i, line in enumerate(text.splitlines(), 1)
                    if re.search(r'(?:user/novaauth|novaauth/(?:service|src|autorite_qemu|transport_qemu|recuperation))', line)]
            if hits:
                prose[key] = hits
                docs[key] = digest(data)
            for m in LINK.finditer(text):
                dest, where, anchor = target(n, m[1])
                if dest not in files and dest not in dirs:
                    continue
                status = "external revision requires review"
                if where in ("relative", "NaviStorm/NovaOS@" + BASE, "NovaOS-Foundation/NovaAuth@" + VERSION):
                    status = "directory" if dest in dirs else "file"
                    if anchor:
                        lines = re.fullmatch(r"L(\d+)(?:-L?(\d+))?", anchor)
                        if lines and dest in files:
                            start, stop = int(lines[1]), int(lines[2] or lines[1])
                            status = ("line range checked" if 1 <= start <= stop <=
                                      len((reference / dest).read_bytes().splitlines()) else "invalid range")
                        else:
                            status = "manual fragment"
                if where.startswith("NaviStorm/NovaOS@") and status.startswith("external"):
                    rev = where.split("@")[1]
                    if re.fullmatch("[0-9a-f]{40}", rev) and dest in files and not anchor:
                        check(nc.git(ROOT, "rev-parse", rev + ":" + dest).decode().strip()
                              == files[dest]["blob"], "review immutable link")
                        status = "historical blob checked"
                docs[key] = digest(data)
                refs[dest].append(len(links))
                links.append(dict(document=key, line=text.count("\n", 0, m.start()) + 1,
                                  target=dest, anchor=anchor, scope=where, check=status))
            return
        script = p.suffix.lower() in SCRIPT or p.name in ("Makefile", "build.rs") or data.startswith(b"#!"+b"/")
        if p.suffix.lower() not in CODE and not script:
            return
        if assembled:
            dependencies(n, text)
        hits = [i for i, line in enumerate(text.splitlines(), 1) if FAMILY.search(line)]
        explicit = []
        if hits or n.startswith(A):
            for f in files:
                rel = posixpath.relpath(f, p.parent)
                if f in text or f[7:] in text or ("/" in rel and rel in text) or (
                        p.parent == Path(f).parent and Path(f).name in text):
                    mentions[f].append(key)
                    explicit.append(f)
            if script:
                role = ("production builder via checked Make" if n == "novaOS/kernel/build.rs" else
                        "original revision for Git or patch based campaign" if GIT.search(text) or p.suffix in (".patch", ".diff") else
                        "source or recipe candidate, use checked assembly only if compatible, retain original campaign")
                scripts.append(dict(path=n, context=context, sha256=digest(data), lines=hits,
                                    git_hint=bool(GIT.search(text)), names=sorted(explicit), use=role))

    # Read each version once. A base document replaced in the assembly keeps its own digest.
    base = {}
    for row in nc.git(ROOT, "ls-tree", "-rz", BASE).decode().split("\0")[:-1]:
        info, name = row.split("\t", 1)
        base[name] = info.split()[2]
    for n in sorted(names):
        data = (reference / n).read_bytes()
        same = base.get(n) == nc.projection.oid("blob", data)
        inspect(n, data, "NovaOS@" + BASE if same else owner(n), True)
        if same:
            del base[n]
    # Historical texts which do not survive unchanged in the assembly.
    for n, oid in sorted(base.items()):
        inspect(n, nc.git(ROOT, "cat-file", "blob", oid), "historical@" + BASE, False)

    for name in ["Cargo.toml", "lab/guest.rs"] + [n[len(A):] for n in files if n.startswith(A+"src/")]:
        edge("novaOS/kernel/build.rs", A+name, "conditional storage build/watch")
    edge("novaOS/boot/diagnostic-5e/regression.sh", A+"tests/distribution.rs", "5E filtered test")
    edge("novaOS/boot/diagnostic-5e/regression.sh", A+"Cargo.toml", "5E Cargo root")
    for folder in ("", "service/", "recuperation/"):
        edge(A+folder+"Cargo.toml", A+folder+"Cargo.lock", "workspace lock")
    check(len(captures) == 13 and sum(map(len, captures.values())) == 18, "private inclusion review")
    measured = defaultdict(set)
    for label, root in (("reference", reference), ("candidate", candidate)):
        for folder in ("novaOS/target", "novaOS/build/auth08/target"):
            for dep in (root / folder).rglob("*.d"):
                for token in dep.read_text(errors="replace").split():
                    path = posixpath.normpath(token.rstrip(":"))
                    if "/user/novaauth/" in path:
                        n = "novaOS/user/novaauth/" + path.split("/user/novaauth/")[-1]
                        if n in files:
                            measured[n].add(label + "/" + dep.relative_to(root).as_posix())
    check(not any(measured[n] for n in captures), "review embedded products")
    impacted = set(files)
    for n in files:
        impacted.update(closure(reverse, n))
    rows = {}
    for n, row in files.items():
        readers = closure(reverse, n)
        rows[n] = dict(**row, owner=owner(n), direct=sorted(reverse[n]), upstream=readers,
                       literal_hints=sorted(mentions[n]), measured=sorted(measured[n]),
                       links=refs[n], embedded_input_lines=captures.get(n, []),
                       embedded_variables=embeddings.get(n, []), required_features=profiles.get(n),
                       current_access=("Cargo manifest or lock" if Path(n).name in ("Cargo.toml", "Cargo.lock")
                                       else "Python module or lab entry" if n.endswith(".py")
                                       else "Rust source or target" if n.endswith(".rs") else "support file"),
                       recovery="https://github.com/NaviStorm/NovaOS/blob/" + BASE + "/" + n,
                       suspended="retain original branches, private state and pinned paths",
                       proposal="keep in 08B, review restoration, readers and links before any 08C removal")
    protected = {}
    for key, h in sorted(docs.items()):
        old = re.search(r"/(validation|preuves|qualification|retrait|raccordement|evidence)/", key)
        protected[key] = dict(sha256=h, digest_mentions=sorted(hashes[h]),
                              review="preserve/index" if hashes[h] or old else "review role before editing")
    return dict(base=BASE, provider=VERSION, files=rows, prose_path_hints=prose, notice=nc.auth.pin()["notices"],
                neighbours={n: "NovaOS@" + BASE for n in sorted(retained)}, reserved=nc.auth.pin()["reserved"],
                readers={n: owner(n) for n in sorted(impacted)},
                edges=sorted(e for e in edges if e[1] in impacted), recipes=scripts, links=links,
                directories={n: refs[n] for n in sorted(dirs) if refs[n]}, documents=protected,
                parse_gaps=sorted(parse_gaps),
                limits="Static candidates include optional profiles. Literal, Git and digest hits need review. "
                       "A missing hit proves neither absence nor redistribution rights. Link indices are zero-based. "
                       "Line checks use the local matching source version. No external availability claim.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("reference", type=Path)
    cli.add_argument("candidate", type=Path)
    args = cli.parse_args()
    print(json.dumps(inventory(args.reference, args.candidate), indent=2, sort_keys=True))
