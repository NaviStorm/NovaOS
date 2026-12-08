#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Rebuild the public index from immutable Git objects and check the assembled links."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import subprocess as sp
from urllib.parse import quote

if not __debug__:
    raise SystemExit("Assertions required")
ROOT = Path(__file__).resolve().parents[4]
BASE = "86942c20123ca37da584fd06e4e4466c6173f367"
FS = "5216a8008ffb96a18d2df03f228acb9d10bd2bce"
ANCHOR = "cc4f80099881c580d7c8d3632b55a0ee641fa7be"
PREFIX = "components/raccordement/novakeystore/"
DOCS = {"novaOS/docs/novakeystore/contrat." + lang + ".md" for lang in ("fr", "en")}
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")


def read(rev, path, repo=ROOT):
    return sp.check_output(["git", "-C", repo, "cat-file", "blob", rev + ":" + path], env=ENV)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def url(rev, path, owner="NaviStorm/NovaOS"):
    return "https://github.com/" + owner + "/blob/" + rev + "/" + quote(path)


def link(label, rev, path, line=None, owner="NaviStorm/NovaOS"):
    return "[" + label + "](" + url(rev, path, owner) + ("#L" + str(line) if line else "") + ")"


def lang(path):
    return "FR" if path.endswith(".fr.md") else "EN"


def index(repos, root):
    data = json.loads(read(BASE, PREFIX + "evidence/readers.json"))
    lock = json.loads(read(BASE, "components/novakeystore.lock.json"))
    assert set(lock["files"]) == DOCS
    assert len(data["integrator"]) == 38
    sp.run(["git", "-C", ROOT, "cat-file", "-e", ANCHOR + "^{commit}"], env=ENV, check=True)
    for path in DOCS:
        raw = read(BASE, path)
        assert sha(raw) == lock["files"][path]["sha256"]
        assert raw == (root / path).read_bytes() == read(lock["commit"], path, repos / "NovaKeyStore")
        assert raw == read(data["base"], path)
        assert raw != read(FS, path)
        for target in re.findall(r"\]\(([^)]+)\)", raw.decode()):
            if target.startswith("https://"):
                prefix = "https://github.com/NaviStorm/NovaOS/blob/" + FS + "/"
                if target.startswith(prefix):
                    read(FS, target[len(prefix):])
                continue
            other = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
            assert read(BASE, other) == (root / other).read_bytes()
    lines = ["# NovaKeyStore · Consultation publique / Public reading", "",
             " · ".join(link(lang(n), BASE, n) for n in sorted(DOCS, reverse=True)), "",
             "Ces versions publiques sont identiques aux contrats verrouillés. Les chemins relatifs "
             "supposent la révision indiquée ou l’assemblage complet. Le checkout après retrait est incomplet. "
             "Les liens Foundation peuvent demander un accès privé. Les citations web externes ne sont pas vérifiées.", "",
             "These public copies match the pinned contracts. Relative links require the indicated revision "
             "or the full assembly. The post-removal checkout is incomplete. Foundation links may require private "
             "access. External web citations were not checked.", "",
             "## NovaOS · 23 renvois dans 14 documents / 23 links in 14 documents", "",
             "| Document | Ligne / Line | Contrat exact / Exact contract |",
             "|---|---:|---|"]
    counts = {"NovaOS": 0, "NovaFS": 0, "NovaSDK": 0}
    records = []
    for path, item in data["integrator"].items():
        raw = read(BASE, path)
        assert sha(raw) == item["sha256"] and raw == read(data["base"], path)
        assert (root / path).read_bytes() == raw
        assert raw.count(b"novakeystore/contrat") == item["occurrences"]
        for proof in item["sha_mentions"]:
            assert item["sha256"].encode() in read(data["base"], proof)
        if not item["links"]:
            records.append("| " + link(path, BASE, path) + " | " + item["kind"] +
                           " | " + str(item["occurrences"]) + " |")
        for entry in item["links"]:
            n, target, dest = entry["line"], entry["link"], entry["assembled"]
            assert "](" + target + ")" in raw.decode().splitlines()[n - 1]
            assert posixpath.normpath(posixpath.join(posixpath.dirname(path), target)) == dest in DOCS
            assert entry["public"] == url(data["base"], dest)
            lines.append("| " + link(path, BASE, path, n) + " | " + str(n) + " | " +
                         link(lang(dest), BASE, dest) + " |")
            counts["NovaOS"] += 1
    assert len(records) == 24
    lines.extend(["", "## NovaFS et NovaSDK / NovaFS and NovaSDK", "",
                  "La première colonne ouvre une copie publique exacte de la page source. "
                  "Les liens relatifs NovaFS à cette ancienne révision ouvrent une édition antérieure. "
                  "La dernière colonne donne toujours la version verrouillée. Dans l’assemblage, "
                  "les cinq liens aboutissent aux deux contrats verrouillés.", "",
                  "The first column opens a byte-identical public copy of the referring page. "
                  "Relative NovaFS links at that revision open an older edition. The last column always gives "
                  "the pinned version. All five links resolve to the pinned pair in the assembly.", "",
                  "| Source publique / Public source | Fournisseur / Provider | Contrat exact / Exact contract |",
                  "|---|---|---|"])
    for key, revision in (("FS", FS), ("SDK", BASE)):
        provider = "Nova" + key
        supplier = data["suppliers"][key]
        commit = supplier["commit"]
        assert json.loads(read(BASE, "components/" + provider.lower() + ".lock.json"))["commit"] == commit
        for path, item in supplier["references"].items():
            name = ("novaFS/" if key == "FS" else "") + path
            raw = read(commit, path, repos / provider)
            assert sha(raw) == item["sha256"] and raw == read(revision, name) == (root / name).read_bytes()
            for entry in item["links"]:
                n, target, dest = entry["line"], entry["link"], entry["assembled"]
                assert "](" + target + ")" in raw.decode().splitlines()[n - 1]
                assert posixpath.normpath(posixpath.join(posixpath.dirname(name), target)) == dest in DOCS
                assert entry["public"] == url(data["base"], dest)
                read(revision, dest)
                lines.append("| " + link(name, revision, name, n) + " | " +
                             link(provider, commit, path, n, "NovaOS-Foundation/" + provider) + " | " +
                             link(lang(dest), BASE, dest) + " |")
                counts[provider] += 1
    assert counts == {"NovaOS": 23, "NovaFS": 3, "NovaSDK": 2}
    lines.extend(["", "## Registre, éditions et preuves / Registry, editions and evidence", "",
                  "Les occurrences ci-dessous sont textuelles. Elles ne prouvent aucune exécution. "
                  "Les données générées sont conservées. La vérification complète du catalogue échoue.", "",
                  "These are text occurrences. They establish no execution coverage. Generated data are preserved. "
                  "Full catalogue verification fails.", "",
                  "| Pièce / Record | Rôle / Role | Occurrences |", "|---|---|---:|", *records, "",
                  " · ".join([link("Inventaire 09B / 09B inventory", BASE, PREFIX + "evidence/readers.json"),
                              link("Manifeste 09B / 09B manifest", BASE, PREFIX + "SHA256SUMS"),
                              "[cc4f8009](https://github.com/NaviStorm/NovaOS/commit/" + ANCHOR + ")"]), "",
                  "## Références supplémentaires de 09B / Additional 09B references", ""])
    extra = sp.check_output(["git", "-C", ROOT, "grep", "-Il", "novakeystore/contrat", BASE,
                             "--"], env=ENV).decode().splitlines()
    for path in sorted({s.split(":", 1)[1] for s in extra} - data["integrator"].keys()):
        assert path.startswith(PREFIX) or path == "components/novakeystore.lock.json"
        read(BASE, path)
        lines.append("- " + link(path, BASE, path))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repos", type=Path)
    cli.add_argument("assembly", type=Path)
    args = cli.parse_args()
    print(index(args.repos, args.assembly), end="")
