#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run the registry gates against assembled sources, with read-only NovaOS history."""
import argparse
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

import novacoreutils as nc


def check(history, catalogue=False):
    nc.require(Path(__file__).absolute() == nc.HERE / "check_sdk_registry.py", "Linked registry entry point")
    root = nc.HERE.parent
    nc.verify(nc.HERE)
    revision = json.loads((nc.HERE / ".novacoreutils.json").read_bytes())["novaOS"]
    nc.require(re.fullmatch("[0-9a-f]{40}", revision), "Invalid NovaOS revision")
    lock = nc.sdk.LOCK
    nc.require(nc.git(history, "show", revision + ":components/" + lock.name) == lock.read_bytes(),
               "NovaOS history and assembly disagree")
    kernel = nc.kernel.pin()
    nc.require(nc.git(history, "show", revision + ":components/" + nc.kernel.LOCK.name)
               == nc.kernel.LOCK.read_bytes(), "NovaKernel lock and history disagree")
    drivers = nc.drivers.pin()
    nc.require(nc.git(history, "show", revision + ":components/" + nc.drivers.LOCK.name)
               == nc.drivers.LOCK.read_bytes(), "NovaDrivers lock and history disagree")
    shell = nc.shell.pin()
    nc.require(nc.git(history, "show", revision + ":components/" + nc.shell.LOCK.name)
               == nc.shell.LOCK.read_bytes(), "NovaShell lock and history disagree")
    network = nc.net.pin()
    nc.require(nc.git(history, "show", revision + ":components/" + nc.net.LOCK.name)
               == nc.net.LOCK.read_bytes(), "NovaNet lock and history disagree")
    recorded = json.loads((nc.HERE / ".novacoreutils.json").read_bytes(), object_pairs_hook=nc.kernel.unique)
    nc.net.check_history(history, revision, recorded["novaNet"], nc.git)
    identity = nc.auth.pin()
    nc.require(nc.git(history, "show", revision + ":components/" + nc.auth.LOCK.name)
               == nc.auth.LOCK.read_bytes(), "NovaAuth lock and history disagree")
    nc.auth.check_history(history, revision, identity, recorded["novaAuth"], nc.git)
    document = nc.keystore.pin()
    nc.require(nc.git(history, "show", revision + ":components/" + nc.keystore.LOCK.name)
               == nc.keystore.LOCK.read_bytes(), "NovaKeyStore lock and history disagree")
    nc.keystore.check_history(history, revision, recorded["novaKeyStore"], nc.git)
    sdk_files = nc.sdk.pin()["files"]
    nc.require(not sdk_files.keys() & kernel["files"].keys(), "Duplicate registry input")
    files = sdk_files | kernel["files"] | drivers["files"] | shell["files"] | network["files"]
    nc.require(not files.keys() & identity["files"].keys(), "Duplicate Auth registry input")
    files.update(identity["files"])
    nc.require(not files.keys() & document["files"].keys(), "Duplicate documentary input")
    files.update(document["files"])
    directory = nc.git(history, "rev-parse", "--absolute-git-dir").decode().strip()
    with tempfile.TemporaryDirectory(prefix="registry-", dir=root.parent) as tmp:
        # git show needs history. git ls-files needs the imported projections, including
        # files no longer tracked by NovaOS. Never touch the developer's index.
        env = dict(nc.ENV, GIT_DIR=directory, GIT_WORK_TREE=str(root),
                   GIT_INDEX_FILE=str(Path(tmp) / "index"), CARGO_NET_OFFLINE="true",
                   PYTHONDONTWRITEBYTECODE="1")

        def git(*args, data=None):
            return sp.check_output(["git", "-c", "core.splitIndex=false", "-c",
                                    "core.sparseCheckout=false", *args], input=data, cwd=root, env=env)

        git("read-tree", revision)
        rows = b"".join(f"{row['mode']} {row['blob']}\t{name}\0".encode()
                        for name, row in files.items())
        git("update-index", "-z", "--index-info", data=rows)
        actual = dict(item.rsplit(b"\t", 1)[::-1] for item in git("ls-files", "--stage", "-z").split(b"\0") if item)
        for path, row in files.items():
            nc.require(actual.get(path.encode()) == f"{row['mode']} {row['blob']} 0".encode(),
                       f"Wrong private index entry {path}")
        indexed = set(git("ls-files", "-z", "--", "*.rs", "*.S", "*.s").decode().split("\0")) - {""}
        expected = {p for p in files if p.endswith((".rs", ".S", ".s"))}
        nc.require(expected <= indexed, "Incomplete SDK, Kernel, Drivers, Shell, Net or Auth selector scan")
        sdk_count = len(expected.intersection(sdk_files))
        kernel_count = len(expected.intersection(kernel["files"]))
        driver_count = len(expected.intersection(drivers["files"]))
        shell_count = len(expected.intersection(shell["files"]))
        print(f"Selector scan: {len(indexed)} paths including {sdk_count} SDK paths, "
              f"{kernel_count} Kernel paths and {driver_count} Drivers paths, "
              f"{shell_count} Shell paths and {len(expected.intersection(network['files']))} Net paths and "
              f"{len(expected.intersection(identity['files']))} Auth paths", flush=True)
        print("Private index verified both NovaKeyStore contracts", flush=True)
        commands = [["novaOS/tests/abi_registre.py", "-v"],
                     ["novaOS/scripts/controle_api_publiques.py"],
                     ["novaOS/tests/registre_api_publiques.py", "-v"]]
        if catalogue:
            commands.extend([
                ["novaOS/scripts/inventaire_externe/controle.py", "--against", nc.keystore.ANCHOR],
                ["novaOS/tests/cycles_catalogue.py", "-v"],
                ["novaOS/scripts/catalogue_api_externes.py"],
            ])
        for args in commands:
            sp.run([sys.executable, "-B", *args], cwd=root, env=env, check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("history", type=Path, help="Local NovaOS repository with complete history")
    cli.add_argument("--catalogue", action="store_true", help="Also run the full historical catalogue checks")
    try:
        args = cli.parse_args()
        check(args.history, args.catalogue)
    except (ValueError, KeyError, OSError, sp.CalledProcessError) as error:
        cli.error(str(error))
