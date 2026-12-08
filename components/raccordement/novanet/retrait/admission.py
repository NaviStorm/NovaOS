#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run the unchanged 07B refusals and retain observed reasons after withdrawal."""
import argparse
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
from types import SimpleNamespace

import_path = Path(__file__).resolve().parent
sys.path[:0] = [str(import_path), str(import_path.parent)]
import review as r
import test_assembly as bench


def run(args, temp):
    lock = bench.nc.net.pin()
    tracked = r.tracked(bench.ROOT, r.git(bench.ROOT, "rev-parse", "HEAD").decode().strip())
    r.require(all(n not in tracked and not os.path.lexists(bench.ROOT / n) for n in lock["files"]),
              "07C must run without the copies")
    paths = [(str(temp), "$TEMP"), (str(bench.ROOT), "$OS"), (sys.executable, "$PY")]
    paths.extend((str(v), "$" + k.upper()) for k, v in vars(args).items())
    paths.append((str(Path.home()), "$HOME"))

    def normalize(s):
        for src, name in sorted(paths, key=lambda x: -len(x[0])):
            s = s.replace(src, name)
        return s

    runs = []

    def observe(*a, **kw):
        # Forward the original invocation and its exit status unmodified.
        result = sp.run(*a, **kw)
        marker = temp / "called"
        calls = marker.read_text().splitlines() if marker.exists() else []
        diagnostics = [normalize(line.strip()) for line in result.stdout.splitlines()
                       if re.search(r"^NovaOS assembly:|error:|fatal:|Error:|^Linked |^Missing |^Invalid |^Wrong |^No prepared "
                                    r"|^Nova(Net|Drivers|SDK|Shell):|^Unexpected |^Destination |^duplicate "
                                    r"|^content |^mode |^wrong |^linked |^type |^source mismatch", line, re.I)
                       and not line.startswith("make")]
        if result.returncode and not calls and not diagnostics:
            diagnostics = [normalize(result.stdout.strip()[-1200:])]
        runs.append(dict(status=result.returncode, tools=sorted({s.split()[1] for s in calls}),
                         diagnostics=diagnostics if result.returncode and not calls else []))
        return result

    original = bench.sp
    try:
        bench.sp = SimpleNamespace(run=observe, PIPE=sp.PIPE, STDOUT=sp.STDOUT, check_output=sp.check_output)
        results = bench.exercise(args, temp)
    finally:
        bench.sp = original
    r.require(results == r.c.read(import_path.parent / "evidence/admission.json"), "07B outcome parity")
    ordered = iter(runs)
    for row in results:
        if row["expected"] == "reject unit":
            other = row["case"].removeprefix("ownership ")
            sdk = bench.nc.sdk.pin()
            sdk["files"][other] = {}
            try:
                bench.nc.net.owners(lock, sdk, bench.nc.kernel.pin(), bench.nc.drivers.pin(), bench.nc.shell.pin())
            except ValueError as exc:
                row["diagnostics"] = [str(exc)]
            else:
                raise ValueError(other)
        else:
            row.update(next(ordered))
            r.require(bool(row["tools"]) == row["invoked"], row["case"])
    r.require(next(ordered, None) is None, "additional dispatch")
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("utils", "fs", "sdk", "kernel", "drivers", "shell", "net", "scratch"):
        cli.add_argument("--" + key, type=lambda s: Path(s).resolve(strict=True), required=True)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        records = run(args, Path(root))
        print(r.encoded(records), end="")
        r.require(all(row["diagnostics"] for row in records if row["expected"].startswith("reject")),
                  "missing refusal diagnostic")
