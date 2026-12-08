# SPDX-License-Identifier: MIT
"""NovaShell owns nsh, its companion vi and the memory witness. NovaOS supplies the notice."""
import json
from pathlib import Path
import re
import stat

import projection_source as projection

LOCK = Path(__file__).resolve().with_name("novashell.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaShell.git"
NOTICE = "components/LICENSE"
# Integrator inputs bound by the receipt, never imported from NovaShell.
MIXED = (
    "components/Cargo.lock",
    "components/Cargo.toml",
    "components/libraries/command.rs",
    "components/libraries/console.rs",
    "components/libraries/directory.rs",
    "components/libraries/documentation.rs",
    "components/libraries/documentation_iana.rs",
    "components/libraries/documentation_locale.rs",
    "components/libraries/focused_input.rs",
    "components/libraries/lib.rs",
    "components/libraries/options.rs",
    "components/libraries/process.rs",
    "components/libraries/terminal_decode.rs",
    "components/libraries/terminal_key.rs",
    "novaOS/tests/documentation_catalogue.rs",
    "novaOS/user/ethernet/client.rs",
    "novaOS/user/ethernet/config_app.rs",
    "novaOS/user/heap.rs",
    "novaOS/user/input/layout.rs",
    "novaOS/user/services/journal_wire.rs",
    "novaOS/user/services/protocol.rs",
)
WITNESS = "novaOS/tests/vi_memoire.rs"
PRIVATE = ("components/shell", "components/vi")


def require(ok, reason):
    if not ok:
        raise ValueError(f"NovaShell: {reason}")


def pin():
    require(not LOCK.is_symlink() and LOCK.is_file(), "missing or linked lock")
    lock = json.loads(LOCK.read_bytes(), object_pairs_hook=projection.unique)
    require(set(lock) == {"repository", "commit", "tree", "projection", "projection_tree",
                          "inventory_sha256", "manifest_sha256", "files", "notices"}, "lock fields")
    require(lock["repository"] == URL, "repository")
    for key in ("commit", "tree", "projection", "projection_tree"):
        require(re.fullmatch("[0-9a-f]{40}", lock[key]), key)
    for key in ("inventory_sha256", "manifest_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", lock[key]), key)
    files = lock["files"]
    require(len(files) == 40 and WITNESS in files and set(lock["notices"]) == {NOTICE}, "scope")
    require([sum(n.startswith(p + "/") for n in files) for p in PRIVATE] == [31, 8], "subtrees")
    rows = files | lock["notices"]
    raw = (json.dumps(rows, indent=2, sort_keys=True) + "\n").encode()
    require(projection.digest(raw) == lock["inventory_sha256"], "inventory")
    require(len({n.casefold() for n in rows}) == len(rows), "case alias")
    for name, row in rows.items():
        require(name in (NOTICE, WITNESS) or re.fullmatch(r"components/(shell|vi)/[a-z0-9_]+\.rs", name), name)
        require(set(row) == {"blob", "bytes", "mode", "role", "sha256"}, name)
        require(row["role"] == ("notice" if name == NOTICE else "shell"), name)
        require(row["mode"] == "100644" and re.fullmatch("[0-9a-f]{40}", row["blob"])
                and re.fullmatch("[0-9a-f]{64}", row["sha256"])
                and type(row["bytes"]) is int and row["bytes"] >= 0, name)
    return lock


def distinct(lock, sdk, kernel, drivers):
    # CoreUtils (including optional CUT) and NovaFS own whole subtrees.
    others = {"components/coreutils", "components/cut", "novafs"}
    for package in (sdk, kernel, drivers):
        others.update(n.casefold() for n in (*package["files"], *package.get("notices", {})))
    parents = {str(p) for name in others for p in Path(name).parents}
    for name in (*PRIVATE, *lock["files"], NOTICE):
        key = name.casefold()
        require(key not in others | parents and not any(str(p) in others for p in Path(key).parents),
                f"overlapping import {name}")


def checked_receipt(root, lock):
    projection.check_files(root, lock)
    # Check actual directory entries even on a case-insensitive volume.
    entries = {}
    for name in (*lock["files"], NOTICE, *MIXED):
        for part in (Path(name), *Path(name).parents):
            if part != Path("."):
                entries.setdefault(str(part.parent), set()).add(part.name)
    for directory, names in entries.items():
        wanted = {n.casefold() for n in names}
        actual = {p.name for p in (root / directory).iterdir() if p.name.casefold() in wanted}
        require(actual == names, f"non-canonical path spelling in {directory or '.'}")
    for directory in PRIVATE:
        expected = {Path(n).name for n in lock["files"] if n.startswith(directory + "/")}
        require({p.name for p in (root / directory).iterdir()} == expected, f"extra path in {directory}")
    shared = {}
    for name in MIXED:
        path = root / name
        require(path.resolve(strict=True) == path, f"linked input {name}")
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o7111,
                f"mixed input type or mode {name}")
        shared[name] = projection.digest(path.read_bytes())
    require({p.name for p in (root / "components/libraries").iterdir()} ==
            {Path(n).name for n in MIXED if n.startswith("components/libraries/")} | {"vi_wire.rs"},
            "unexpected shared library layout")
    return dict(projection.receipt(lock, LOCK), integrator_inputs=shared)


def export(repo, root, lock, git):
    projection.install(repo, root, lock, git, lambda n: n.startswith(("components/", "novaOS/")),
                       ("components", "novaOS"))
    return checked_receipt(root, lock)
