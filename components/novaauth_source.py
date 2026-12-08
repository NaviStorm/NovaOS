# SPDX-License-Identifier: MIT
"""Exclusive NovaAuth projection and the exact NovaOS neighbours sharing its directory."""
import json
from pathlib import Path
import re
import stat

import projection_source as projection

LOCK = Path(__file__).resolve().with_name("novaauth.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaAuth.git"
ROOT = "novaOS/user/novaauth/"
NOTICE = "novaOS/LICENSE"


def require(ok, reason):
    if not ok:
        raise ValueError(f"NovaAuth: {reason}")


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def metadata(row):
    return {k: v for k, v in row.items() if k != "role"}


def neighbours(lock):
    return {ROOT + path for key in ("system", "reserved") for path in lock[key]}


def pin():
    require(LOCK.is_file() and not LOCK.is_symlink(), "missing or linked lock")
    lock = json.loads(LOCK.read_bytes(), object_pairs_hook=projection.unique)
    ids = {"commit", "tree", "projection", "projection_tree"}
    hashes = {"inventory_sha256", "approved_sha256", "manifest_sha256", "boundary_sha256"}
    require(set(lock) == ids | hashes | {"repository", "files", "notices", "reserved", "system"}, "lock fields")
    require(lock["repository"] == URL, "repository")
    for key in ids | hashes:
        require(re.fullmatch("[0-9a-f]{%d}" % (40 if key in ids else 64), lock[key])
                and int(lock[key], 16), key)
    files = lock["files"]
    require(len(files) == 113 and set(lock["notices"]) == {NOTICE}, "scope")
    require(all(n.startswith(ROOT) for n in files), "import prefix")
    require(len(lock["reserved"]) == 9 and len(lock["system"]) == 70 and len(neighbours(lock)) == 79,
            "neighbour count")
    for name in set(files) | neighbours(lock):
        require(all(re.fullmatch(r"[a-zA-Z0-9_.-]+", p) and p not in (".", "..") for p in name.split("/")), name)
    require(not neighbours(lock).intersection(files), "reserved or system import")
    boundary = dict(imports=sorted(n[len(ROOT):] for n in files), system=lock["system"], reserved=lock["reserved"])
    rows = files | lock["notices"]
    for name, row in rows.items():
        require(set(row) == {"blob", "bytes", "mode", "role", "sha256"}
                and row["role"] == ("notice" if name == NOTICE else "auth")
                and row["mode"] == "100644" and type(row["bytes"]) is int and row["bytes"] >= 0
                and re.fullmatch("[0-9a-f]{40}", row["blob"])
                and re.fullmatch("[0-9a-f]{64}", row["sha256"]), name)
    approved = dict(imports={n: metadata(r) for n, r in files.items()}, notice={NOTICE: metadata(rows[NOTICE])})
    for key, value in (("boundary", boundary), ("inventory", rows), ("approved", approved)):
        require(projection.digest(encoded(value)) == lock[key + "_sha256"], key)
    return lock


def distinct(lock, sdk, *others):
    require(metadata(lock["notices"][NOTICE]) == sdk["files"][NOTICE], "shared SDK notice")
    # Reserve the entire mixed directory, including names absent from the projection.
    prefix = ROOT.rstrip("/").casefold()
    seen = set()
    for path in (*lock["files"], *neighbours(lock)):
        folded = path.casefold()
        require(folded not in seen, f"case overlap {path}")
        seen.add(folded)
    for path in seen:
        require(not any(p.as_posix() in seen for p in Path(path).parents), f"path overlap {path}")
    for package in (sdk, *others):
        for name in package["files"]:
            key = name.casefold()
            require(key != prefix and not key.startswith(prefix + "/") and not prefix.startswith(key + "/")
                    and (name == NOTICE and package is sdk or key != NOTICE.casefold()), f"overlap {name}")
    # CoreUtils, optional CUT and NovaFS own disjoint whole-directory prefixes.
    for name in ("components/coreutils", "components/cut", "novaFS"):
        require(not prefix.startswith(name.casefold() + "/"), name)


def export(repo, root, lock, git):
    projection.install(repo, root, lock, git, lambda n: n.startswith("novaOS/"), ("novaOS",))
    for key in ("approved", "boundary"):
        raw = git(repo, "show", lock["commit"] + ":migration/" + key + ".json")
        require(projection.digest(raw) == lock[key + "_sha256"], key)


def layout(root, paths):
    children = {}
    for name in (*paths, NOTICE):
        p = Path(name)
        while p != Path("."):
            children.setdefault(p.parent, set()).add(p.name)
            p = p.parent
    for parent, expected in children.items():
        folder = root / parent
        require(folder.resolve(strict=True) == folder and folder.is_dir(), f"linked directory {parent}")
        actual = {p.name for p in folder.iterdir()}
        if not (parent.as_posix() + "/").startswith(ROOT):
            folded = {n.casefold() for n in expected}
            actual = {n for n in actual if n.casefold() in folded}
        require(actual == expected, f"mixed paths {parent}: {sorted(actual ^ expected)}")


def history_proof(repo, revision, lock, git):
    # Keep only commit and directory metadata in the private receipt. No
    # historical Auth blob is needed, even for an offline pre-compiler check.
    parents = {p.as_posix() for name in neighbours(lock) for p in Path(name).parents}
    trees = {p: git(repo, "cat-file", "tree", revision + (":" + p if p != "." else "^{tree}")).hex()
             for p in sorted(parents)}
    return dict(commit=git(repo, "cat-file", "commit", revision).hex(), trees=trees)


def children(raw):
    result = {}
    while raw:
        entry, sep, tail = raw.partition(b"\0")
        require(sep and len(tail) >= 20, "truncated tree")
        mode, sep, name = entry.partition(b" ")
        require(sep and name and b"/" not in name and name not in result, "tree entry")
        result[name] = (mode, tail[:20].hex())
        raw = tail[20:]
    return result


def verify_neighbours(revision, lock, entries, proof):
    require(isinstance(proof, dict) and set(proof) == {"commit", "trees"}, "history proof")
    commit = bytes.fromhex(proof["commit"])
    require(projection.oid("commit", commit) == revision and commit.startswith(b"tree "), "revision proof")
    expected = commit.split(b"\n", 1)[0][5:].decode("ascii")
    parents = {p for name in neighbours(lock) for p in Path(name).parents}
    require(set(proof["trees"]) == {p.as_posix() for p in parents}, "tree proof scope")
    verified = {}
    for parent in sorted(parents, key=lambda p: len(p.parts)):
        if parent != Path("."):
            mode, expected = verified[parent.parent].get(parent.name.encode(), (None, None))
            require(mode == b"40000", f"integrator directory {parent}")
        raw = bytes.fromhex(proof["trees"][parent.as_posix()])
        require(projection.oid("tree", raw) == expected, f"tree proof {parent}")
        verified[parent] = children(raw)
    for name in neighbours(lock):
        path = Path(name)
        require(verified[path.parent].get(path.name.encode()) == (b"100644", entries[name]["blob"]),
                f"integrator object {name}")


def checked_receipt(root, revision, lock, proof, sdk, *others):
    require(root.resolve(strict=True) == root, "linked assembly")
    distinct(lock, sdk, *others)
    paths = neighbours(lock) | lock["files"].keys()
    layout(root, paths)
    entries = {}
    for name in sorted(paths | {NOTICE}):
        path = root / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"type {name}")
        require(stat.S_IMODE(info.st_mode) == 0o644, f"mode {name}")
        data = path.read_bytes()
        owner = "NovaOS"
        if name == NOTICE:
            projection.match(name, lock["notices"][name], data)
            owner = "NovaSDK"
        elif name in lock["files"]:
            projection.match(name, lock["files"][name], data)
            owner = "NovaAuth"
        entries[name] = dict(owner=owner, mode="100644", bytes=len(data),
                             blob=projection.oid("blob", data), sha256=projection.digest(data))
    verify_neighbours(revision, lock, entries, proof)
    return dict(projection.receipt(lock, LOCK), novaOS=revision, sdk=sdk["commit"], mixed=entries, history=proof)


def check_history(repo, revision, lock, receipt, git):
    require(receipt["novaOS"] == revision, "integrator revision")
    rows = {}
    for item in git(repo, "ls-tree", "-rz", revision, "--", ROOT).split(b"\0"):
        if item:
            spec, path = item.decode().split("\t", 1)
            require(path not in rows, f"duplicate {path}")
            rows[path] = spec
    # The historical imports may be absent. Never open their source blobs.
    require(rows.keys() - lock["files"].keys() == neighbours(lock), "integrator inventory")
    for name in neighbours(lock):
        row = receipt["mixed"][name]
        require(row["owner"] == "NovaOS" and rows[name] == row["mode"] + " blob " + row["blob"],
                f"integrator object {name}")
