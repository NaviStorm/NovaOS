#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Render the historical index or check its links against both committed trees."""
import argparse
from collections import Counter
import posixpath
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

from audit import BASE, HERE, LINK, OS_URL, PREFIX, ROOT, SH_URL, SHELL, blob, digest, require, tree


FS_REV = "dd8e2dc92211c6c0001adf734458508968c474b0"
FS_DOC = "novaFS/docs/transactions-natives/t5/README.md"
FS_TARGET = "components/shell/vi.rs"
FS_URL = "https://github.com/NaviStorm/NovaOS/blob/" + FS_REV + "/"


def assembled(root, fs):
    matrix = json.loads((HERE / "decisions.json").read_bytes())
    expected = Counter((x["document"], x["target"], urlsplit(x["original"]).fragment) for x in matrix["links"])
    actual = Counter()
    for path in root.rglob("*"):
        if path.suffix.lower() not in (".md", ".markdown", ".html", ".htm", ".rst") or not path.is_file():
            continue
        name = path.relative_to(root).as_posix()
        for match in LINK.finditer(path.read_text(errors="replace")):
            url = urlsplit(match[1])
            if url.scheme or url.netloc:
                continue
            raw = unquote(url.path)
            target = posixpath.normpath(raw[1:] if raw.startswith("/") else posixpath.join(posixpath.dirname(name), raw))
            if target not in matrix["decisions"] and target not in ("components/shell", "components/vi"):
                continue
            require((root / target).read_bytes() == blob(target), target)
            if url.fragment:
                require(url.fragment == "L197" and b"fn reply(" in (root / target).read_bytes().splitlines()[196], target)
            actual[name, target, url.fragment] += 1
    expected[FS_DOC, FS_TARGET, ""] += 1
    require(actual == expected, "assembled references")
    pin = json.loads(blob("components/novafs.lock.json"))["commit"]
    require((root / FS_DOC).read_bytes() == blob(FS_DOC, FS_REV) == blob(FS_DOC[7:], pin, fs), FS_DOC)
    require(blob(FS_TARGET, FS_REV) == blob(FS_TARGET), FS_TARGET)
    return dict(relative_links=sum(actual.values()), documents=len({n for n, _, _ in actual}),
                anchors=sum(v for (_, _, a), v in actual.items() if a), additional_document=FS_DOC,
                source_sha256=digest(blob(FS_DOC, FS_REV)), original=FS_URL + FS_DOC, target=SH_URL + FS_TARGET)


def render(matrix):
    out = [
        "# Consultation historique · Historical navigation", "",
        "[FR](README.md) · [EN](README.en.md) · [Décisions / Decisions](decisions.json)", "",
        "Les liens relatifs des 32 originaux se consultent à la révision 06B de NovaOS. "
        "La colonne centrale donne le numéro de ligne du renvoi dans ce document. "
        "La dernière colonne ouvre la source identique de NovaShell à sa livraison verrouillée. "
        "L’accès au dépôt privé exige une autorisation GitHub. Les chemins retirés restent disponibles dans l’assemblage.", "",
        "Read the relative links in the 32 originals at the NovaOS 06B revision. "
        "The middle column identifies the referring line. The final column opens the identical pinned NovaShell source. "
        "Access requires permission to the private repository. Removed paths remain available in the assembly.", "",
        "NovaOS \x60" + BASE + "\x60 · NovaShell \x60" + SHELL + "\x60", "",
        "| Document 06B | Ligne / Line | Source NovaShell |", "|---|---:|---|",
    ]
    for item in matrix["links"]:
        name = item["document"]
        title = item["target"]
        anchor = urlsplit(item["original"]).fragment
        if anchor:
            title += "#" + anchor
        out.append(f"| [{name}]({OS_URL}{name}) | {item['line']} | [{title}]({item['review_url']}) |")
    out.extend(["", "## NovaFS T5", "",
                "Dans l’assemblage, un renvoi supplémentaire du rapport T5 atteint le dialogue privé de vi. "
                "La révision antérieure au retrait NovaFS conserve les deux fichiers ensemble. "
                "Quatre des 32 documents ci-dessus prennent leur version SDK dans l’assemblage, avec les mêmes renvois vers NovaShell.", "",
                "The assembly adds one link from the T5 report to the private vi dialogue. "
                "The revision before NovaFS withdrawal retains both files together. "
                "Four of the 32 documents above use their SDK versions in the assembly with matching Shell links.", "",
                "[T5](" + FS_URL + FS_DOC + ") · [vi.rs](" + SH_URL + FS_TARGET + ")"])
    return "\n".join(out) + "\n"


def verify(shell, rev):
    matrix = json.loads(blob(PREFIX + "decisions.json", rev))
    require(blob(PREFIX + "index.md", rev).decode() == render(matrix), "index drift")
    require(len(matrix["links"]) == 100 and len(matrix["documents"]) == 32, "coverage")
    anchors = 0
    for name, row in matrix["documents"].items():
        require(digest(blob(name, rev)) == row["sha256"] == digest(blob(name)), name)
    for link in matrix["links"]:
        line = blob(link["document"]).decode().splitlines()[link["line"] - 1]
        require(link["original"] in line, line)
        name = link["target"]
        require(blob(name) == blob(name, SHELL, shell), name)
        anchor = urlsplit(link["original"]).fragment
        require(link["review_url"] == SH_URL + name + ("#" + anchor if anchor else ""), name)
        if anchor:
            require(anchor == "L197" and b"fn reply(" in blob(name).splitlines()[196], name)
            anchors += 1
    require(anchors == 14, "anchors")
    paths = tree(rev)
    counted = 0
    for name in sorted(paths):
        if name != "components/README.md" and not (name.startswith(PREFIX) and name.endswith(".md")):
            continue
        for match in LINK.finditer(blob(name, rev).decode()):
            url = match[1]
            if name == "components/README.md" and url == "https://github.com/NovaOS-Foundation/NovaCoreUtils":
                require(url.encode() in blob(name), "unrelated pre-existing repository link")
                continue
            if url == FS_URL + FS_DOC:
                blob(FS_DOC, FS_REV)
            elif url.startswith((OS_URL, SH_URL)):
                provider = url.startswith(SH_URL)
                path = url.split("#")[0].removeprefix(SH_URL if provider else OS_URL)
                blob(path, SHELL if provider else BASE, shell if provider else ROOT)
            else:
                require(not urlsplit(url).scheme, "unverified external URL " + url)
                path = (ROOT / name).parent / urlsplit(url).path
                require(path.resolve().relative_to(ROOT).as_posix() in paths, url)
            counted += 1
    return dict(revision=rev, preserved=32, historical_links=100, line_anchors=anchors,
                navigation_occurrences=counted, method="Git objects and relative paths. No HTTP availability claim.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", nargs=2, metavar=("RESTORED", "REVISION"))
    cli.add_argument("--assembly", nargs=2, type=Path, metavar=("ROOT", "NOVAFS"))
    args = cli.parse_args()
    if args.assembly:
        print(json.dumps(assembled(*args.assembly), sort_keys=True))
    elif args.check:
        print(json.dumps(verify(Path(args.check[0]), args.check[1]), sort_keys=True))
    else:
        print(render(json.loads((HERE / "decisions.json").read_bytes())), end="")
