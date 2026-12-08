#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the real cross-repository imports without replacing ordinary Darwin products."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from compare import nc, sha

TESTS = [
    ("transactions_t3", "subtree_rename_receipts_held_handles_and_revoked_rights"),
    ("transactions_t3", "uncertain_publication_quarantines_all_mutators"),
    ("transactions_t4", "retained_proof_survives_later_failure_and_exact_replay_is_io_free"),
]


def check(root, scratch):
    nc.verify(root / "components")
    nc.require(not scratch.is_relative_to(root), "Use fresh external scratch")
    nc.require(shutil.disk_usage(scratch.parent).free > 34 * 2**30, "Insufficient reserve")
    scratch.mkdir(mode=0o700)
    fs = root / "novaFS"
    results = {}
    for isa in ("aarch64-apple-darwin", "x86_64-apple-darwin"):
        def ordinary():
            return {name: sha(fs / "target" / isa / "release" / name)
                    for name in ("novafs", "novafs-bench")}

        before = ordinary()
        env = dict(os.environ, NOVAFS_TARGET=isa, CARGO_NET_OFFLINE="true", CARGO_INCREMENTAL="0",
                   CARGO_TARGET_DIR=str(scratch / "experimental"), TMPDIR=str(scratch))
        start = time.monotonic()
        passed = []
        for suite, name in TESTS:
            log = subprocess.check_output(
                ["./lab/run", "test", "--offline", "--features", "experimental-transactions",
                 "--test", suite, "--", "--exact", name], cwd=fs, env=env, text=True)
            nc.require("test result: ok. 1 passed; 0 failed;" in log, log)
            passed.append([suite, name])
        env["CARGO_TARGET_DIR"] = str(scratch / "replay")
        subprocess.run(["./lab/run", "build", "--offline", "--example", "t5-replay"],
                       cwd=fs, env=env, check=True)
        nc.require(before == ordinary(), "Ordinary artifacts changed")
        results[isa] = dict(passed=passed, replay="compiled only", unchanged=before,
                            seconds=round(time.monotonic()-start, 3))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assembly", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.assembly.resolve(), args.scratch.resolve()), indent=2))
