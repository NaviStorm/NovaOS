#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check navigation against Git objects, including frozen evidence and line anchors."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import posixpath
import re
import subprocess
from urllib.parse import quote, unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "05f1e7351da45de46abeb91574fc68f985ae815c"
DELIVERY = "f3efc891e01352b49225941d15b74cb28be73910"
RECIPE = "b081cfeebd27dd9aa6f015ab245b6725785e4e66"
OS = "https://github.com/NaviStorm/NovaOS"
KERNEL = "https://github.com/NovaOS-Foundation/NovaKernel"
LINK = re.compile(r'''(?P<lead>\]\(\s*<?|^\s{0,3}\[[^\]\n]+\]:\s*<?|(?:href|src)=["'])(?P<url>[^)\s>"']+)''', re.M)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", ROOT, *args])


def blob(rev, name):
    return git("show", rev + ":" + name)


def href(repo, revision, dest, kind="blob"):
    return f"{repo}/{kind}/{revision}/{quote(dest)}"


def scan():
    frozen = json.loads((HERE / "protected.json").read_bytes())
    lock = json.loads(blob(BASE, "components/novakernel.lock.json"))
    check(lock["commit"] == DELIVERY, "release")
    files = lock["files"]
    dirs = {str(p) for n in files for p in Path(n).parents
            if str(p).startswith(("novaOS/kernel", "novaOS/boot/diagnostic-5u"))}
    git("merge-base", "--is-ancestor", RECIPE, BASE)
    result = {}
    counts = Counter()
    pages = ["# Consultation historique / Historical navigation", "",
             "Ouvrir chaque pièce dans sa révision 04B. Les liens relatifs vers le noyau y restent utilisables. "
             "Les numéros indiquent les lignes du document. La campagne et son verdict restent ceux de la pièce originale.",
             "", "Open the pinned 04B document. Its relative kernel links still resolve there. Numbers refer to "
             "document lines. Follow the original record for the campaign revision and verdict.",
             "", "[FR](README.md) · [EN](README.en.md) · [Inventaire / Inventory](links.json)", ""]
    names = git("ls-tree", "-rz", "--name-only", BASE).decode().split("\0")
    for name in sorted(names):
        if name in files or not name.lower().endswith((".md", ".markdown", ".html", ".rst")):
            continue
        if name not in frozen and not (ROOT / name).is_file():
            raise ValueError(name)
        raw = blob(BASE, name)
        text = raw.decode("utf-8")
        historical = name in frozen or name.startswith("novaOS/docs/validation/")
        records = []

        def replace(m):
            url = m["url"]
            first = re.split("[?#]", url)[0]
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(first))).lstrip("/")
            if target not in files and target not in dirs:
                return m[0]
            suffix = url[len(first):]
            kind = "tree" if target in dirs else "blob"
            if suffix:
                check(kind == "blob" and re.fullmatch(r"#L\d+(-L\d+)?", suffix), url)
                lines = list(map(int, re.findall(r"\d+", suffix)))
                check(1 <= lines[0] <= lines[-1] <= len(blob(BASE, target).splitlines()), url)
                counts["line_anchors"] += 1
            if historical:
                new = href(OS, BASE, target, kind)
            elif target.endswith(("/qualifier.sh", "/README.md")):
                check(blob(RECIPE, target) == blob(BASE, target), target)
                new = href(OS, RECIPE, target)
            else:
                new = href(KERNEL, DELIVERY, target, kind)
            line = text.count("\n", 0, m.start("url")) + 1
            records.append(dict(line=line, original=url, target=target, url=new + suffix))
            counts["indexed" if historical else "updated"] += 1
            return m[0] if historical else m["lead"] + new + suffix

        expected = LINK.sub(replace, text)
        if not records:
            continue
        digest = hashlib.sha256(raw).hexdigest()
        evidence = frozen.get(name, [])
        for manifest in evidence:
            check(digest.encode() in blob(BASE, manifest), manifest)
        result[name] = dict(original_sha256=digest, evidence=evidence, links=records,
                            action="historical-index" if historical else "immutable-links")
        if historical:
            pages.extend([f"### [{name}]({href(OS, BASE, name)})", ""])
            pages.extend(f"- [{r['line']} · {r['target']}]({r['url']})" for r in records)
            pages.append("")
        check((ROOT / name).read_bytes() == expected.encode(), name)
    check(frozen.keys() <= result.keys(), "unknown protected document")
    return dict(base=BASE, counts=counts, documents=result), "\n".join(pages)


if __name__ == "__main__":
    data, index = scan()
    check(json.loads((HERE / "links.json").read_bytes()) == data, "navigation inventory")
    check((HERE / "historique.md").read_text() == index, "historical index")
    print(dict(data["counts"]))
