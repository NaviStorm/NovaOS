# SPDX-License-Identifier: MIT
"""Import the qualified SDK projection from local Git objects only."""
import hashlib
import json
from pathlib import Path
import re
import stat

LOCK = Path(__file__).resolve().with_name("novasdk.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaSDK.git"


def require(ok, reason):
    if not ok:
        raise ValueError(f"NovaSDK: {reason}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pin():
    require(not LOCK.is_symlink(), "linked lock")
    data = json.loads(LOCK.read_bytes())
    require(data["repository"] == URL, "repository")
    for field in ("commit", "tree", "projection", "projection_tree", "source"):
        require(re.fullmatch("[0-9a-f]{40}", data[field]), field)
    require(data["dependencies"] == {n: digest((LOCK.parent / n).read_bytes())
            for n in ("novacoreutils.lock.json", "novafs.lock.json")}, "integration locks")
    files = data["files"]
    raw = (json.dumps(files, indent=2, sort_keys=True) + "\n").encode()
    require(len(files) == 123 and digest(raw) == data["inventory_sha256"], "inventory")
    for name, row in files.items():
        require(all(re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and part not in (".", "..")
                    for part in name.split("/")), name)
        require(row["mode"] in ("100644", "100755"), name)
    return data


def receipt(lock):
    return {**{k: v for k, v in lock.items() if k != "files"},
            "files": len(lock["files"]), "lock_sha256": digest(LOCK.read_bytes())}


def check(root, lock):
    root = root.resolve(strict=True)
    for name, row in lock["files"].items():
        path = root / name
        require(path.resolve(strict=True) == path, f"link {name}")
        info = path.stat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"type {name}")
        mode = "100755" if info.st_mode & 0o111 else "100644"
        require(mode == row["mode"] and info.st_size == row["bytes"]
                and digest(path.read_bytes()) == row["sha256"], f"mode or bytes {name}")
    # Disallow shadow modules or build scripts inside wholly imported source trees.
    for prefix in ("novaOS/abi", "novaOS/libs/nova-system"):
        for path in (root / prefix).rglob("*"):
            require(not path.is_symlink() and
                    (path.is_dir() or path.relative_to(root).as_posix() in lock["files"]),
                    f"unexpected input {path}")


def export(repo, root, lock, git):
    require(not git(repo, "rev-parse", "--show-prefix").strip(), "expected repository root")
    delivery, projection = lock["commit"], lock["projection"]
    for rev, tree in ((delivery, lock["tree"]), (projection, lock["projection_tree"])):
        require(git(repo, "cat-file", "-t", rev) == b"commit\n", "expected commit")
        require(git(repo, "rev-parse", rev + "^{tree}").decode().strip() == tree, "wrong tree")
    git(repo, "merge-base", "--is-ancestor", projection, delivery)
    raw = git(repo, "cat-file", "blob", delivery + ":migration/inventory.json")
    require(digest(raw) == lock["inventory_sha256"] and json.loads(raw) == lock["files"], "manifest")
    provenance = json.loads(git(repo, "cat-file", "blob", delivery + ":migration/source.lock.json"))
    require((provenance["revision"], provenance["projection"], provenance["tree"]) ==
            (lock["source"], projection, lock["projection_tree"]), "source provenance")
    expected = {name: (row["mode"] + " blob " + row["blob"]).encode()
                for name, row in lock["files"].items()}
    for rev in (projection, delivery):
        listing = {}
        for record in git(repo, "ls-tree", "-rz", rev).split(b"\0"):
            if record:
                spec, name = record.split(b"\t", 1)
                listing[name.decode()] = spec
        if rev == delivery:
            listing = {k: v for k, v in listing.items() if k in expected}
        require(listing == expected, "projection or delivery entries")
    for name, row in lock["files"].items():
        path = root / name
        require(path.resolve() == path and not path.is_symlink(), f"unsafe destination {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        data = git(repo, "cat-file", "blob", row["blob"])
        require(digest(data) == row["sha256"], f"object {name}")
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(0o755 if row["mode"] == "100755" else 0o644)
    check(root, lock)
