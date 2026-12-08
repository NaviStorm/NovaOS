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


def check(history):
    root = nc.HERE.parent
    nc.verify(nc.HERE)
    revision = json.loads((nc.HERE / ".novacoreutils.json").read_bytes())["novaOS"]
    nc.require(re.fullmatch("[0-9a-f]{40}", revision), "Invalid NovaOS revision")
    lock = nc.sdk.LOCK
    nc.require(nc.git(history, "show", revision + ":components/" + lock.name) == lock.read_bytes(),
               "NovaOS history and assembly disagree")
    files = nc.sdk.pin()["files"]
    directory = nc.git(history, "rev-parse", "--absolute-git-dir").decode().strip()
    with tempfile.TemporaryDirectory(prefix="registry-", dir=root.parent) as tmp:
        # git show needs history. git ls-files needs the imported SDK, including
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
        indexed = set(git("ls-files", "-z", "--", "*.rs", "*.S", "*.s").decode().split("\0")) - {""}
        expected = {p for p in files if p.endswith((".rs", ".S", ".s"))}
        nc.require(expected <= indexed, "Incomplete SDK selector scan")
        print(f"Selector scan: {len(indexed)} paths including {len(expected)} SDK paths", flush=True)
        for args in (["novaOS/tests/abi_registre.py", "-v"],
                     ["novaOS/scripts/controle_api_publiques.py"],
                     ["novaOS/tests/registre_api_publiques.py", "-v"]):
            sp.run([sys.executable, "-B", *args], cwd=root, env=env, check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("history", type=Path, help="Local NovaOS repository with complete history")
    try:
        check(cli.parse_args().history)
    except (ValueError, KeyError, OSError, sp.CalledProcessError) as error:
        cli.error(str(error))
