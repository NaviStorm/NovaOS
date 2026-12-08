#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check migrated relative Markdown links against the original Git tree."""
from collections import Counter
import json
import posixpath
import re
from urllib.parse import quote, unquote

from audit import BASE, HERE, ROOT, entries, nc

LINK = re.compile(r'''(?P<lead>\]\(\s*<?|^\s{0,3}\[[^\]\n]+\]:\s*<?|(?:href|src)=["'])(?P<url>[^)\s>"']+)''', re.M)


def parents(paths):
    return {"/".join(name.split("/")[:i]) for name in paths for i in range(1, name.count("/") + 1)}


def main():
    old = set(entries(ROOT, BASE))
    current = set(entries(ROOT, "HEAD"))
    retired = (old | parents(old)) - (current | parents(current))
    files = json.loads((HERE / "files.json").read_bytes())
    changed = {}
    counts = Counter()

    def target(name, url):
        path = unquote(re.split("[?#]", url)[0])
        return posixpath.normpath(posixpath.join(posixpath.dirname(name), path)).lstrip("/")

    def rewrite(match):
        url = match["url"]
        dest = target(name, url)
        if dest not in retired:
            return match[0]
        kind = "blob" if dest in old else "tree"
        suffix = url[len(re.split("[?#]", url)[0]):]
        if suffix:
            nc.require(re.fullmatch(r"#L\d+(-L\d+)?", suffix), url)
            size = len(nc.git(ROOT, "show", BASE + ":" + dest).splitlines())
            nc.require(all(1 <= int(i) <= size for i in re.findall(r"\d+", suffix)), url)
            counts["lines"] += 1
        counts[kind] += 1
        return match["lead"] + f"https://github.com/NaviStorm/NovaOS/{kind}/{BASE}/" + quote(dest) + suffix

    touched = set(nc.git(ROOT, "diff", "--name-only", BASE, "HEAD").decode().splitlines())
    for name in sorted(current):
        if not name.lower().endswith((".md", ".markdown", ".html")):
            continue
        text = (ROOT / name).read_text(errors="replace")
        for match in LINK.finditer(text):
            nc.require(target(name, match["url"]) not in retired, name + " -> " + match["url"])
        if name not in old or name not in touched:
            continue
        source = nc.git(ROOT, "show", BASE + ":" + name).decode()
        expected = LINK.sub(rewrite, source)
        if name in files:
            nc.require(text == expected, "Non-navigation edit to retained SDK document " + name)
        if expected != source:
            urls = Counter(m["url"] for m in LINK.finditer(expected) if BASE in m["url"])
            actual = Counter(m["url"] for m in LINK.finditer(text))
            nc.require(not (urls - actual), "Missing immutable targets in " + name)
            changed[name] = sum(urls.values())
    print(json.dumps(dict(documents=changed, targets=counts), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
