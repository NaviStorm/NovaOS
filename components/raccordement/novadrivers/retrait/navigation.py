#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Reconstruct the consultation index and check only links affected by 05C."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import quote, unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "9ac2510853d98149863b2eb6079dd919a4e34ca8"
OS = "https://github.com/NaviStorm/NovaOS"
DR = "https://github.com/NovaOS-Foundation/NovaDrivers"
LINK = re.compile(r"""(?:\]\(\s*<?|^\s{0,3}\[[^\]\n]+\]:\s*<?|(?:href|src)=["'])([^)\s>"']+)""", re.M)
LIVE = {"novaOS/docs/ethernet-physique/" + n for n in ("README.md", "README.en.md", "sources.md")}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def git(*args, data=None):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", ROOT, *args], input=data)


def blob(name, rev=BASE):
    return git("cat-file", "blob", rev + ":" + name)


def href(name, kind="blob", repo=OS, revision=BASE):
    return f"{repo}/{kind}/{revision}/{quote(name)}"


def scan():
    lock = json.loads(blob("components/novadrivers.lock.json"))
    files = lock["files"]
    audit = json.loads(blob("components/raccordement/novadrivers/consumers.json"))
    expected = Counter((r["reader"], r["line"], r["target"], r["url"]) for r in audit["links"])
    check(sum(expected.values()) == 197, "05B scope")
    dirs = {str(d) for n in files for d in Path(n).parents if len(d.parts) >= 3}
    kept = set(audit["keep_outside_import"])
    names = {r[0] for r in expected}
    hashes = {n: sha256(blob(n)).hexdigest() for n in names}
    matches = git("grep", "-IlF", "-f", "-", BASE, "--", data="\n".join(hashes.values()).encode())
    evidence = defaultdict(list)
    for line in matches.decode().splitlines():
        p = line.split(":", 1)[1]
        data = blob(p)
        for n, h in hashes.items():
            if h.encode() in data:
                evidence[n].append(p)

    lines = ["# Consultation des pièces / Record index", "",
             "Les titres ouvrent les originaux dans le contexte NovaOS 05B. Chaque destination de cette "
             "colonne utilise ce même arbre. La dernière colonne donne aussi le fichier Drivers quand il existe. "
             "Lire les six documents déplacés dans leur contexte pour retrouver les renvois entre dépôts. "
             "Les dates, profils et verdicts restent ceux des pièces d’origine.",
             "", "Headings open the original NovaOS 05B documents. The historical column resolves within that "
             "tree. The last column also links the Drivers copy where available. Use the original context for "
             "cross-repository links in the six moved documents. Campaign dates, profiles and verdicts are unchanged.",
             "", "[FR](README.md) · [EN](README.en.md) · [Détail / Details](links.json)", ""]
    counts, records, edits = Counter(), {}, {}
    tips = set()
    tree = set(git("ls-tree", "-rz", "--name-only", BASE).decode().split("\0"))
    for name in sorted(tree):
        if not name.lower().endswith((".md", ".markdown", ".html", ".rst")):
            continue
        text = blob(name).decode()
        rows = []

        def replace(m):
            raw = m[1]
            first = re.split("[?#]", raw)[0]
            if not first or ":" in first:
                return m[0]
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(first))).lstrip("/")
            if dest not in files and dest not in dirs and dest not in kept and name not in files:
                return m[0]
            line = text.count("\n", 0, m.start()) + 1
            key = (name, line, dest, raw)
            check(expected[key] > 0, key)
            expected[key] -= 1
            kind = "blob" if dest in tree else "tree"
            check(kind == "blob" or any(n.startswith(dest + "/") for n in tree), dest)
            suffix = raw[len(first):]
            if suffix:
                anchor = re.fullmatch(r"#L([1-9]\d*)", suffix)
                check(anchor and int(anchor[1]) <= len(blob(dest).splitlines()), key)
                counts["line_anchors"] += 1
            old = href(dest, kind) + suffix
            provider = None
            if dest in files:
                check(sha256(blob(dest)).hexdigest() == files[dest]["sha256"], dest)
                provider = href(dest, kind, DR, lock["commit"]) + suffix
            if name in files:
                action = "removed-document"
            elif dest in kept:
                action = "retained-target"
            elif name in LIVE:
                check(not evidence[name] and provider, name)
                action = "updated"
            else:
                action = "indexed-history"
            if dest in kept and dest.endswith(".txt"):
                tips.add((name, line, dest, raw))
                check((ROOT / dest).read_bytes() == blob(dest), dest)
            counts[action] += 1
            rows.append(dict(line=line, original=raw, target=dest, historical=old,
                             provider=provider, action=action))
            if action == "updated":
                return m[0][:m.start(1)-m.start()] + provider
            return m[0]

        updated = LINK.sub(replace, text)
        if not rows:
            continue
        if updated != text:
            edits[name] = updated
        elif name not in files:
            actual = (ROOT / name).read_bytes()
            if name == "README.md":  # Live assembly entry, retained MIT link.
                check(b"](novaOS/LICENSE)" in actual, name)
            else:
                check(actual == text.encode(), name)
        records[name] = dict(original_sha256=hashes[name], digest_mentions=evidence[name], links=rows)
        lines.extend([f"## [{name}]({href(name)})", "", "| Ligne / Line | NovaOS 05B | NovaDrivers |",
                      "| ---: | --- | --- |"])
        for row in rows:
            target = row["target"]
            new = f"[source]({row['provider']})" if row["provider"] else "—"
            lines.append(f"| {row['line']} | [{target}]({row['historical']}) | {new} |")
        lines.append("")
    check(not +expected and len(tips) == 8 and set(edits) == LIVE, "coverage")
    lines.extend(["## Comptes rendus conservés / Retained records", "",
                  "Les huit renvois ci-dessous ouvrent les fichiers conservés dans cet arbre. "
                  "Les titres des documents ci-dessus gardent le contexte historique.",
                  "", "These eight links open the records retained here. The headings above preserve "
                  "the original navigation context.", ""])
    for name, line, dest, _ in sorted(tips):
        rel = posixpath.relpath(dest, HERE.relative_to(ROOT).as_posix())
        check((HERE / rel).resolve(strict=True) == ROOT / dest, dest)
        lines.append(f"- {name} L{line} → [{dest}]({rel})")
    lines.append("")
    return dict(base=BASE, counts=counts, report_links=len(tips), documents=records), "\n".join(lines), edits


if __name__ == "__main__":
    report, index, edits = scan()
    check(report == json.loads((HERE / "links.json").read_bytes()), "link matrix")
    check(index == (HERE / "index.md").read_text(), "index")
    for path, text in edits.items():
        check((ROOT / path).read_bytes() == text.encode(), path)
    print(json.dumps(report["counts"], sort_keys=True))
