# SPDX-License-Identifier: MIT
"""Verified NovaKernel inputs. Only the reviewed integration lock selects versions."""
import json
from pathlib import Path
import re

import projection_source as projection
from projection_source import match, unique


LOCK = Path(__file__).resolve().with_name("novakernel.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaKernel.git"
DIRECTORIES = ("novaOS/kernel", "novaOS/boot/diagnostic-5u")
SHARED = "novaOS/boot/diagnostic-5e/topologie5i.rs"
NOTICE = "novaOS/licenses/"


def require(ok, message):
    if not ok:
        raise ValueError(f"NovaKernel: {message}")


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
    return projection.receipt(lock, LOCK)


def check(root, lock):
    root = root.resolve(strict=True)
    projection.check_files(root, lock)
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


def export(repo, root, lock, git):
    projection.install(repo, root, lock, git, owned, DIRECTORIES)
    check(root, lock)
