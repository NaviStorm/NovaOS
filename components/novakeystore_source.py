# SPDX-License-Identifier: MIT
"""Two documentary contracts. The shared MIT notice remains an SDK input."""
import json
from pathlib import Path
import re
import stat

import projection_source as projection

LOCK = Path(__file__).resolve().with_name("novakeystore.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaKeyStore.git"
ROOT = "novaOS/docs/novakeystore/"
FILES = {ROOT + "contrat." + lang + ".md" for lang in ("fr", "en")}
NOTICE = "novaOS/LICENSE"
API = "novaOS/docs/api-publiques/"
NEIGHBOURS = {API + name for name in ("contrat.fr.md", "contrat.en.md", "registre.csv",
                                      "catalogue/historique-natif.csv")}
ANCHOR = "cc4f80099881c580d7c8d3632b55a0ee641fa7be"


def require(ok, reason):
    if not ok:
        raise ValueError(f"NovaKeyStore: {reason}")


def pin():
    require(LOCK.is_file() and not LOCK.is_symlink() and LOCK.stat().st_nlink == 1, "lock")
    lock = json.loads(LOCK.read_bytes(), object_pairs_hook=projection.unique)
    require(set(lock) == {"repository", "commit", "tree", "projection", "projection_tree",
                          "inventory_sha256", "manifest_sha256", "files", "notices"}, "schema")
    require(lock["repository"] == URL, "repository")
    for key in ("commit", "tree", "projection", "projection_tree"):
        require(re.fullmatch("[0-9a-f]{40}", lock[key]), key)
    for key in ("inventory_sha256", "manifest_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", lock[key]), key)
    require(set(lock["files"]) == FILES and set(lock["notices"]) == {NOTICE}, "scope")
    for row in (lock["files"] | lock["notices"]).values():
        require(set(row) == {"blob", "mode", "bytes", "sha256"} and row["mode"] == "100644"
                and type(row["bytes"]) is int and row["bytes"] > 0
                and re.fullmatch("[0-9a-f]{40}", row["blob"])
                and re.fullmatch("[0-9a-f]{64}", row["sha256"]), "file metadata")
    return lock


def distinct(lock, sdk, *others):
    require(sdk["files"].get(NOTICE) == lock["notices"][NOTICE], "SDK notice")
    # FS and CoreUtils/CUT have disjoint fixed roots. Other projections use path inventories.
    for provider in (sdk, *others):
        for name in provider["files"].keys() | provider.get("notices", {}).keys():
            path = Path(name.casefold())
            if path == Path(NOTICE.casefold()):
                require(name == NOTICE and (provider is sdk or name not in provider["files"]),
                        "notice owner")
                continue
            for reserved in (ROOT, NOTICE, *NEIGHBOURS):
                target = Path(reserved.casefold())
                require(not (target.is_relative_to(path) or path.is_relative_to(target)),
                        f"overlap {name}")


def export(repo, root, lock, git):
    projection.install(repo, root, lock, git, lambda n: n.startswith("novaOS/"), ("novaOS",),
                       inventory_key="files")


def checked_receipt(root, revision, lock, proof, sdk, *others):
    distinct(lock, sdk, *others)
    paths = FILES | NEIGHBOURS | {NOTICE}
    names = {}
    for name in paths:
        for path in (Path(name), *Path(name).parents):
            if path != Path("."):
                names.setdefault(path.parent, set()).add(path.name)
    for parent, expected in names.items():
        folder = root / parent
        require(folder.resolve(strict=True) == folder and folder.is_dir(), f"directory {parent}")
        actual = {p.name for p in folder.iterdir()}
        if parent != Path(ROOT):
            folded = {n.casefold() for n in expected}
            actual = {n for n in actual if n.casefold() in folded}
        require(actual == expected, f"path or case {parent}")
    entries = {}
    for name in sorted(paths):
        path = root / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and stat.S_IMODE(info.st_mode) == 0o644,
                f"type or mode {name}")
        data = path.read_bytes()
        owner = "NovaOS"
        if name not in NEIGHBOURS:
            owner = "NovaSDK" if name == NOTICE else "NovaKeyStore"
            projection.match(name, lock["notices" if name == NOTICE else "files"][name], data)
        entries[name] = dict(owner=owner, mode="100644", bytes=len(data),
                             blob=projection.oid("blob", data), sha256=projection.digest(data))
    projection.verify_neighbours(revision, NEIGHBOURS, entries, proof, require)
    return dict(projection.receipt(lock, LOCK), novaOS=revision, sdk=sdk["commit"],
                kind="documentation", mixed=entries, history=proof)


def check_history(repo, revision, recorded, git):
    require(recorded["novaOS"] == revision, "integrator revision")
    require(recorded["history"] == projection.history_proof(repo, revision, NEIGHBOURS, git),
            "integrator proof")
    for name in NEIGHBOURS:
        row = recorded["mixed"][name]
        expected = f"100644 blob {row['blob']}\t{name}\0".encode()
        require(git(repo, "ls-tree", "-z", revision, "--", name) == expected, f"integrator input {name}")
