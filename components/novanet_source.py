# SPDX-License-Identifier: MIT
"""Project NovaNet and bind every mixed neighbour to its own source revision."""
import json
from pathlib import Path
import re
import stat

import projection_source as projection

LOCK = Path(__file__).resolve().with_name("novanet.lock.json")
URL = "https://github.com/NovaOS-Foundation/NovaNet.git"
NOTICE = "novaOS/LICENSE"
USER = "novaOS/user/ethernet/"
TEST = "novaOS/tests/ethernet_v1/"
# Only these neighbours belong to NovaOS. Their contents evolve with the
# integrator commit. A new path requires an explicit ownership decision.
INTEGRATOR = frozenset(TEST + name for name in (
    "bilan.py",
    "bilan_cycle_vie.py",
    "bilan_phase3e.py",
    "bilan_retrait_duo.py",
    "cloture_froide.patch",
    "commandes_config_fr.txt",
    "config_console.py",
    "cycle_vie.py",
    "guest.rs",
    "hote.py",
    "hote_retrait.py",
    "invite.py",
    "ipv4_resident_duo.patch",
    "modele_reset_arm.patch",
    "modele_reset_arm.py",
    "pair_auto.py",
    "performance.py",
    "performance_bilan.py",
    "phase2b/acteur.rs",
    "phase2b/bilan.py",
    "phase2b/course.rs",
    "phase2b/invite.rs",
    "port_construire_q35.py",
    "port_preuves.py",
    "port_q35_stockage.py",
    "port_qemu.py",
    "preuves_auto.py",
    "preuves_config.py",
    "preuves_socle.py",
    "preuves_tcp.py",
    "preuves_udp.py",
    "qualifier_auto_hote.py",
    "qualifier_config_hote.py",
    "qualifier_ipv4.py",
    "qualifier_tcp_hote.py",
    "refus_4d.py",
    "rejouer_phase3d.py",
    "rejouer_phase3e.py",
    "relecture_esp.py",
    "reproduire_auto.py",
    "reproduire_config.sh",
    "retrait_dma.rs",
    "retrait_duo.patch",
    "retrait_duo.py",
    "sonde_garde_q35.patch",
))


def require(ok, message):
    if not ok:
        raise ValueError(f"NovaNet: {message}")


def pin():
    require(not LOCK.is_symlink() and LOCK.is_file(), "missing or linked lock")
    lock = json.loads(LOCK.read_bytes(), object_pairs_hook=projection.unique)
    require(set(lock) == {"repository", "commit", "tree", "projection", "projection_tree",
                          "inventory_sha256", "approved_sha256", "manifest_sha256", "files", "notices"}, "lock fields")
    require(lock["repository"] == URL, "repository")
    for key in ("commit", "tree", "projection", "projection_tree"):
        require(re.fullmatch("[0-9a-f]{40}", lock[key]) and int(lock[key], 16), key)
    for key in ("inventory_sha256", "approved_sha256", "manifest_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", lock[key]), key)
    files = lock["files"]
    require(len(files) == 71 and set(lock["notices"]) == {NOTICE} and NOTICE not in files, "scope")
    require([sum(n.startswith(p) for n in files) for p in (USER, TEST)] == [41, 30], "subtrees")
    rows = files | lock["notices"]
    raw = (json.dumps(rows, indent=2, sort_keys=True) + "\n").encode()
    require(projection.digest(raw) == lock["inventory_sha256"], "inventory")
    for name, row in rows.items():
        require(name == NOTICE or re.fullmatch(r"novaOS/(user/ethernet|tests/ethernet_v1)/[a-z0-9_]+\.(rs|py|c|bin)", name), name)
        require(set(row) == {"blob", "bytes", "mode", "role", "sha256"}, name)
        require(row["role"] == ("notice" if name == NOTICE else "net"), name)
        require(row["mode"] == "100644" and re.fullmatch("[0-9a-f]{40}", row["blob"])
                and re.fullmatch("[0-9a-f]{64}", row["sha256"])
                and type(row["bytes"]) is int and row["bytes"] >= 0, name)
    return lock


def owners(lock, sdk, kernel, drivers, shell):
    require({k: v for k, v in lock["notices"][NOTICE].items() if k != "role"} == sdk["files"][NOTICE],
            "shared SDK notice")
    # Only imported files own paths. Notices checked by other providers can
    # refer to the same SDK licence. Whole-directory providers reserve prefixes.
    occupied = {"components/coreutils", "components/cut", "novafs"}
    result = {n: ("NovaOS", None) for n in INTEGRATOR}
    occupied.update(n.casefold() for n in INTEGRATOR)
    for owner, package in (("NovaSDK", sdk), ("NovaKernel", kernel), ("NovaDrivers", drivers),
                           ("NovaShell", shell), ("NovaNet", lock)):
        for name, row in package["files"].items():
            key = name.casefold()
            require(key not in occupied, f"overlap {name}")
            occupied.add(key)
            if key.startswith((USER.casefold(), TEST.casefold())):
                require(name.startswith((USER, TEST)), f"mixed path spelling {name}")
                result[name] = (owner, row)
    for name in occupied:
        require(not any(str(p) in occupied for p in Path(name).parents), f"overlap {name}")
    return result


def export(repo, root, lock, git):
    projection.install(repo, root, lock, git, lambda n: n.startswith("novaOS/"), ("novaOS",))
    raw = git(repo, "show", lock["commit"] + ":migration/approved.json")
    require(projection.digest(raw) == lock["approved_sha256"], "approved inventory")
    approved = json.loads(raw, object_pairs_hook=projection.unique)
    require(set(approved["imports"]) == set(lock["files"]) and set(approved["notice"]) == {NOTICE},
            "approved paths")
    for name, row in (approved["imports"] | approved["notice"]).items():
        expected = (lock["notices"] if name == NOTICE else lock["files"])[name]
        require(all(row[k] == expected[k] for k in ("blob", "mode", "bytes", "sha256")), name)


def exact_layout(root, paths):
    # Enumerate actual spellings, including ancestors on insensitive volumes.
    children = {}
    for name in (*paths, NOTICE):
        p = Path(name)
        while p != Path("."):
            children.setdefault(p.parent, set()).add(p.name)
            p = p.parent
    for parent, expected in children.items():
        directory = root / parent
        require(directory.resolve(strict=True) == directory, f"linked directory {parent}")
        actual = {p.name for p in directory.iterdir()}
        if not (parent.as_posix() + "/").startswith((USER, TEST)):
            folded = {n.casefold() for n in expected}
            actual = {n for n in actual if n.casefold() in folded}
        require(actual == expected, f"mixed paths {parent}: {sorted(actual ^ expected)}")


def checked_receipt(root, revision, lock, sdk, kernel, drivers, shell):
    require(root.resolve(strict=True) == root, "linked assembly")
    sources = owners(lock, sdk, kernel, drivers, shell)
    exact_layout(root, sources)
    projection.check_files(root, lock)
    entries = {}
    for name, (owner, expected) in sorted(sources.items()):
        path = root / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"type {name}")
        require(info.st_mode & 0o7111 in (0, 0o111), f"mode {name}")
        mode = "100755" if info.st_mode & 0o111 else "100644"
        data = path.read_bytes()
        if expected is not None:
            require(mode == expected["mode"], f"mode {name}")
            projection.match(name, expected, data)
        entries[name] = dict(owner=owner, mode=mode, blob=projection.oid("blob", data),
                             sha256=projection.digest(data))
    return dict(projection.receipt(lock, LOCK), novaOS=revision,
                providers={name: pkg["commit"] for name, pkg in
                           (("NovaSDK", sdk), ("NovaDrivers", drivers), ("NovaNet", lock))},
                mixed=entries)


def check_history(repo, revision, receipt, git):
    # No historical network blob is read. An integrator entry must be present
    # with its exact mode and object in the same revision as the receipt.
    rows = {}
    for item in git(repo, "ls-tree", "-rz", revision, "--", USER, TEST).split(b"\0"):
        if item:
            spec, path = item.decode().split("\t", 1)
            require(path not in rows, f"duplicate {path}")
            rows[path] = spec
    require(receipt["novaOS"] == revision, "integrator revision")
    for name in INTEGRATOR:
        row = receipt["mixed"][name]
        require(row["owner"] == "NovaOS" and rows.get(name) == row["mode"] + " blob " + row["blob"],
                f"integrator object {name}")
