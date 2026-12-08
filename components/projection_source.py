# SPDX-License-Identifier: MIT
"""Byte, mode and Git object checks shared by pinned projections."""
import hashlib
import json
from pathlib import Path
import stat


def require(ok, message):
    if not ok:
        raise ValueError(f"Projection: {message}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def oid(kind, data):
    return hashlib.sha1(kind.encode() + b" " + str(len(data)).encode() + b"\0" + data).hexdigest()


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate key")
    return result


def receipt(lock, path):
    return {**{k: v for k, v in lock.items() if k not in ("files", "notices")},
            "files": len(lock["files"]), "notices_checked": len(lock["notices"]),
            "lock_sha256": digest(path.read_bytes())}


def match(name, row, data):
    require(len(data) == row["bytes"] and digest(data) == row["sha256"]
            and oid("blob", data) == row["blob"], f"content {name}")


def check_files(root, lock):
    root = root.resolve(strict=True)
    for name, row in (lock["files"] | lock["notices"]).items():
        path = root / name
        require(path.resolve(strict=True) == path, f"linked path {name}")
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"type {name}")
        expected = 0o111 if row["mode"] == "100755" else 0
        require(info.st_mode & 0o7111 == expected, f"mode {name}")
        match(name, row, path.read_bytes())


def history_proof(repo, revision, paths, git):
    # Keep only commit and directory metadata in the private receipt. No
    # excluded source blob is needed, even for an offline pre-compiler check.
    parents = {p.as_posix() for name in paths for p in Path(name).parents}
    trees = {p: git(repo, "cat-file", "tree", revision + (":" + p if p != "." else "^{tree}")).hex()
             for p in sorted(parents)}
    return dict(commit=git(repo, "cat-file", "commit", revision).hex(), trees=trees)


def children(raw, require):
    result = {}
    while raw:
        entry, sep, tail = raw.partition(b"\0")
        require(sep and len(tail) >= 20, "truncated tree")
        mode, sep, name = entry.partition(b" ")
        require(sep and name and b"/" not in name and name not in result, "tree entry")
        result[name] = (mode, tail[:20].hex())
        raw = tail[20:]
    return result


def verify_neighbours(revision, paths, entries, proof, require):
    require(isinstance(proof, dict) and set(proof) == {"commit", "trees"}, "history proof")
    commit = bytes.fromhex(proof["commit"])
    require(oid("commit", commit) == revision and commit.startswith(b"tree "), "revision proof")
    expected = commit.split(b"\n", 1)[0][5:].decode("ascii")
    parents = {p for name in paths for p in Path(name).parents}
    require(set(proof["trees"]) == {p.as_posix() for p in parents}, "tree proof scope")
    verified = {}
    for parent in sorted(parents, key=lambda p: len(p.parts)):
        if parent != Path("."):
            mode, expected = verified[parent.parent].get(parent.name.encode(), (None, None))
            require(mode == b"40000", f"integrator directory {parent}")
        raw = bytes.fromhex(proof["trees"][parent.as_posix()])
        require(oid("tree", raw) == expected, f"tree proof {parent}")
        verified[parent] = children(raw, require)
    for name in paths:
        path = Path(name)
        require(verified[path.parent].get(path.name.encode()) == (b"100644", entries[name]["blob"]),
                f"integrator object {name}")


def listing(repo, commit, tree, git):
    raw = git(repo, "cat-file", "commit", commit)
    require(oid("commit", raw) == commit and raw.startswith(b"tree " + tree.encode() + b"\n"),
            "wrong commit or tree")
    rows = {}
    trees = {tree}
    for entry in git(repo, "ls-tree", "-rtz", tree).split(b"\0"):
        if not entry:
            continue
        spec, name = entry.decode().split("\t", 1)
        mode, kind, value = spec.split()
        require(name not in rows, f"duplicate {name}")
        if kind == "tree":
            require(mode == "040000", name)
            trees.add(value)
        else:
            require(kind == "blob" and mode in ("100644", "100755"), name)
        rows[name] = (mode, value)
    for value in trees:
        require(oid("tree", git(repo, "cat-file", "tree", value)) == value, "tree integrity")
    return rows


def install(repo, root, lock, git, owned, directories_exact, *, inventory_key=None):
    require(not git(repo, "rev-parse", "--show-prefix").strip(), "expected repository root")
    delivery = listing(repo, lock["commit"], lock["tree"], git)
    projection = listing(repo, lock["projection"], lock["projection_tree"], git)
    git(repo, "merge-base", "--is-ancestor", lock["projection"], lock["commit"])
    rows = lock["files"] | lock["notices"]
    directories = {str(p) for name in rows for p in Path(name).parents if str(p) != "."}
    require(projection.keys() == rows.keys() | directories, "unexpected projection paths")
    require(all(delivery.get(n) == spec for n, spec in projection.items()
                if n not in directories or n in directories_exact), "delivery differs from projection")
    require({n for n in delivery if owned(n)} == {n for n in projection if owned(n)}, "delivery scope")

    def blob(name):
        mode, value = delivery[name]
        data = git(repo, "cat-file", "blob", value)
        require(mode == "100644" and oid("blob", data) == value, name)
        return data

    inventory = blob("migration/inventory.json")
    parsed = json.loads(inventory, object_pairs_hook=unique)
    selected = parsed if inventory_key is None else parsed[inventory_key]
    require(digest(inventory) == lock["inventory_sha256"] and selected == rows, "inventory")
    require(digest(blob("migration/SHA256SUMS")) == lock["manifest_sha256"], "manifest")
    for name, row in rows.items():
        require(projection[name] == (row["mode"], row["blob"]), f"mode or blob {name}")
        data = git(repo, "cat-file", "blob", row["blob"])
        match(name, row, data)
        if name in lock["files"]:
            dest = root / name
            require(dest.resolve() == dest, f"linked destination {name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
            dest.chmod(int(row["mode"], 8) & 0o777)
