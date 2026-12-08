# SPDX-License-Identifier: MIT
"""Verified NovaKernel inputs. Only the reviewed integration lock selects versions."""
import hashlib
import json
from pathlib import Path
import re
import stat

LOCK = Path(__file__).resolve().with_name("novakernel.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaKernel.git"
DIRECTORIES = ("novaOS/kernel", "novaOS/boot/diagnostic-5u")
SHARED = "novaOS/boot/diagnostic-5e/topologie5i.rs"
NOTICE = "novaOS/licenses/"


def require(ok, message):
    if not ok:
        raise ValueError(f"NovaKernel: {message}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def oid(kind, data):
    return hashlib.sha1(kind.encode() + b" " + str(len(data)).encode() + b"\0" + data).hexdigest()


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate key")
    return result


def owned(name):
    return name == SHARED or any(name.startswith(d + "/") for d in DIRECTORIES)


def pin():
    require(not LOCK.is_symlink() and LOCK.is_file(), "missing or linked lock")
    lock = json.loads(LOCK.read_bytes(), object_pairs_hook=unique)
    require(lock["repository"] == URL, "repository")
    for field in ("commit", "tree", "projection", "projection_tree"):
        require(re.fullmatch("[0-9a-f]{40}", lock[field]), field)
    for field in ("inventory_sha256", "manifest_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", lock[field]), field)
    files, notices = lock["files"], lock["notices"]
    require(len(files) == 252 and SHARED in files and len(notices) == 9, "scope")
    require(not files.keys() & notices.keys(), "two owners")
    for name, row in (files | notices).items():
        require(all(re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and part not in (".", "..", ".git")
                    for part in name.split("/")), name)
        imported = name in files
        require(owned(name) if imported else name == "novaOS/LICENSE" or name.startswith(NOTICE), name)
        require(row["role"] == ("kernel" if imported else "notice"), name)
        require(row["mode"] in ("100644", "100755") and re.fullmatch("[0-9a-f]{40}", row["blob"])
                and re.fullmatch("[0-9a-f]{64}", row["sha256"]) and row["bytes"] >= 0, name)
    return lock


def receipt(lock):
    return {**{k: v for k, v in lock.items() if k not in ("files", "notices")},
            "files": len(lock["files"]), "notices_checked": len(lock["notices"]),
            "lock_sha256": digest(LOCK.read_bytes())}


def match(name, row, data):
    require(len(data) == row["bytes"] and digest(data) == row["sha256"]
            and oid("blob", data) == row["blob"], f"content {name}")


def check(root, lock):
    root = root.resolve(strict=True)
    for name, row in (lock["files"] | lock["notices"]).items():
        path = root / name
        require(path.resolve(strict=True) == path, f"linked path {name}")
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"type {name}")
        expected = 0o111 if row["mode"] == "100755" else 0
        require(info.st_mode & 0o7111 == expected, f"mode {name}")
        match(name, row, path.read_bytes())

    # Do not silently skip inaccessible directories or allow a second module.
    def visit(directory):
        for path in directory.iterdir():
            name = path.relative_to(root).as_posix()
            require(not path.is_symlink(), f"link {name}")
            if path.is_dir():
                require(any(n.startswith(name + "/") for n in lock["files"]), f"extra directory {name}")
                visit(path)
            else:
                require(name in lock["files"], f"extra path {name}")

    for directory in DIRECTORIES:
        visit(root / directory)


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


def export(repo, root, lock, git):
    require(not git(repo, "rev-parse", "--show-prefix").strip(), "expected repository root")
    delivery = listing(repo, lock["commit"], lock["tree"], git)
    projection = listing(repo, lock["projection"], lock["projection_tree"], git)
    git(repo, "merge-base", "--is-ancestor", lock["projection"], lock["commit"])
    rows = lock["files"] | lock["notices"]
    directories = {str(p) for name in rows for p in Path(name).parents if str(p) != "."}
    require(projection.keys() == rows.keys() | directories, "unexpected projection paths")
    require(all(delivery.get(n) == spec for n, spec in projection.items()
                if n not in directories or n in DIRECTORIES), "delivery differs from projection")
    require({n for n in delivery if owned(n)} == {n for n in projection if owned(n)}, "delivery scope")

    def blob(name):
        mode, value = delivery[name]
        data = git(repo, "cat-file", "blob", value)
        require(mode == "100644" and oid("blob", data) == value, name)
        return data

    inventory = blob("migration/inventory.json")
    require(digest(inventory) == lock["inventory_sha256"]
            and json.loads(inventory, object_pairs_hook=unique) == rows, "inventory")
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
    check(root, lock)
