# SPDX-License-Identifier: MIT
"""Offline verification of the 02C removal and the public MPL source offer."""
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "5216a8008ffb96a18d2df03f228acb9d10bd2bce"
PUBLIC = "https://github.com/NaviStorm/NovaOS/"
REGISTRY = "novaOS/docs/api-publiques/registre.csv"
sys.path.insert(0, str(ROOT / "novaOS/scripts"))
sys.path.insert(0, str(ROOT / "components"))
from licences_service import storage_source
import novafs_source


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_link(url):
    kind, rev, path = url.removeprefix(PUBLIC).split("/", 2)
    path, _, anchor = path.partition("#")
    require(url.startswith(PUBLIC) and rev == BASE and path.startswith("novaFS/"), url)
    obj = rev + ":" + unquote(path)
    require(git("cat-file", "-t", obj).decode().strip() == kind, url)
    if anchor:
        headings = re.findall(r"^#+ (.+)$", git("show", obj).decode(), re.M)
        slugs = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
        require(unquote(anchor) in slugs, url)


def main():
    lock = novafs_source.pin()
    tree = git("rev-parse", BASE + ":novaFS").decode().strip()
    require(tree == lock["tree"], "public tree differs from lock")
    url = PUBLIC + "tree/" + BASE + "/novaFS"
    require(url in storage_source(ROOT / "components"), "wrong source offer")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "novafs.lock.json").write_text(json.dumps(dict(lock, tree="0"*40)))
        try:
            storage_source(path)
        except ValueError:
            pass
        else:
            raise ValueError("unverified MPL source accepted")

    files = json.loads((HERE / "removed.json").read_text())
    rows = git("ls-tree", "-r", BASE, "--", "novaFS").decode().splitlines()
    require(len(rows) == len(files) == lock["files"], "incomplete manifest")
    require(not git("ls-files", "--", "novaFS"), "tracked historical copy")
    packed = []
    for line in rows:
        mode, kind, oid, name = line.split(maxsplit=3)
        data = git("cat-file", "blob", oid)
        digest = hashlib.sha256(data).hexdigest()
        require(kind == "blob" and files[name] == dict(mode=mode, blob=oid, bytes=len(data),
                                                      sha256=digest), name)
        packed.append((name.removeprefix("novaFS/"), mode, digest))
    encoded = json.dumps(sorted(packed), separators=(",", ":")).encode()
    require(hashlib.sha256(encoded).hexdigest() == lock["sha256"], "lock digest")

    proof = json.loads((HERE / "evidence.json").read_text())
    require(proof["baseline"] == BASE and proof["lock"] == lock, "wrong comparison")
    for path, oid in proof["unchanged_trees"].items():
        for rev in (BASE, "HEAD"):
            require(git("rev-parse", rev + ":" + path).decode().strip() == oid, path)
    retained = json.loads((HERE / "retained.json").read_text())
    for name, row in retained.items():
        original = row["original_blob"]
        require(git("rev-parse", BASE + ":" + name).decode().strip() == original, name)
        require((ROOT / name).is_file(), name)
        if row["action"] == "keep":
            require(git("hash-object", "--no-filters", "--", name).decode().strip() == original, name)
    for name, digest in proof["historical_checksums"].items():
        require(files["novaFS/" + name]["sha256"] == digest, name)
    prior = json.loads((HERE.parent / "evidence.json").read_text())["comparison"]
    result = proof["comparison"]
    require(result["darwin"] == prior["darwin"] and len(result["darwin"]) == 4, "Darwin")
    require(result["targets"].keys() == prior["targets"].keys() and len(result["targets"]) == 2,
            "native architectures")
    for isa, row in result["targets"].items():
        require(len(row["identical"]) == 42 and
                row["identical"] == prior["targets"][isa]["identical"], isa)

    consumers = json.loads((HERE / "consumers.json").read_text())
    found = git("grep", "-Il", "novaFS", BASE, "--", ".", ":(exclude)novaFS")
    require(set(consumers) == {s.split(":", 1)[1] for s in found.decode().splitlines()},
            "missing consumer")
    original = json.loads((HERE.parent / "references.json").read_text())["files"]
    require(set(original) <= set(consumers) and len(original) == 221, "02B scope")
    count = 0
    for name, row in consumers.items():
        require(git("rev-parse", BASE + ":" + name).decode().strip() == row["blob"], name)
        text = (ROOT / name).read_text()
        for link in row["links"]:
            require(link["pinned"] in text, name)
            check_link(link["pinned"])
            count += 1
        if name.endswith(".md"):
            require(not re.search(r"\]\((?:\.\.?/)*novaFS(?:/|\))", text), name)
    previous = list(csv.DictReader(io.StringIO(git("show", BASE + ":" + REGISTRY).decode())))
    current = list(csv.DictReader(io.StringIO((ROOT / REGISTRY).read_text())))
    updates = 0
    for row in previous:
        if row["evidence"].startswith("novaFS/"):
            row["evidence"] = PUBLIC + "blob/" + BASE + "/" + row["evidence"]
            check_link(row["evidence"])
            updates += 1
    require(previous == current and updates == 10, "registry contract changed")
    print(f"{len(files)} source blobs, {len(retained)} retained paths, {len(consumers)} consumers, "
          f"{count} links, {updates} evidence paths, MPL positive/negative OK")


if __name__ == "__main__":
    main()
