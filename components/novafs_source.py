# SPDX-License-Identifier: MIT
"""Verify the pure NovaFS projection, including executable bits and hidden files."""
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile
import tempfile

LOCK = Path(__file__).resolve().with_name("novafs.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaFS.git"


def require(condition, reason):
    if not condition:
        raise ValueError(f"NovaFS: {reason}")


def pin():
    data = json.loads(LOCK.read_text())
    require(set(data) == {"repository", "commit", "tree", "sha256", "files"}
            and data["repository"] == URL, "unexpected lock")
    for key, size in (("commit", 40), ("tree", 40), ("sha256", 64)):
        require(re.fullmatch("[0-9a-f]{%d}" % size, data[key]), f"invalid {key}")
    require(type(data["files"]) is int and data["files"] > 0, "invalid file count")
    return data


def check(root, locked, *, built=False):
    require(root.is_dir() and not root.is_symlink(), f"missing or unsafe {root}")
    rows = []

    def visit(directory):
        for p in directory.iterdir():
            require(not p.is_symlink(), f"unexpected link {p}")
            # Historical image tools locate Darwin products in this directory.
            # Only an already assembled workspace may contain this build output.
            if built and p == root / "target":
                require(p.is_dir(), "invalid Cargo output directory")
                continue
            if p.is_dir():
                require(any(p.iterdir()), f"empty directory {p}")
                visit(p)
            else:
                require(p.is_file(), f"unexpected file type {p}")
                mode = "100755" if p.stat().st_mode & 0o111 else "100644"
                with p.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                rows.append((p.relative_to(root).as_posix(), mode, digest))

    visit(root)
    encoded = json.dumps(sorted(rows), separators=(",", ":")).encode()
    require(len(rows) == locked["files"] and hashlib.sha256(encoded).hexdigest() == locked["sha256"],
            f"source or mode mismatch in {root}")


def export(repo, parent, locked, git):
    dest = parent / "novaFS"
    require(not dest.exists() and not dest.is_symlink(), f"refusing to replace {dest}")
    rev = locked["commit"]
    require(git(repo, "cat-file", "-t", rev) == b"commit\n", "expected commit")
    require(git(repo, "rev-parse", rev + "^{tree}").decode().strip() == locked["tree"],
            "unexpected Git tree")
    # Read committed objects only. Reject omissions or substitutions from archive
    # attributes through the independently pinned full-tree digest.
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        stage = Path(tmp) / "novaFS"
        stage.mkdir()
        with tarfile.open(fileobj=io.BytesIO(git(repo, "archive", "--format=tar", rev))) as archive:
            for member in archive:
                require((member.isdir() or member.isfile()) and all(
                    re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and part not in (".", "..")
                    for part in member.name.split("/")), "unsafe archive entry")
                archive.extract(member, stage, filter="data")
        check(stage, locked)
        stage.rename(dest)
