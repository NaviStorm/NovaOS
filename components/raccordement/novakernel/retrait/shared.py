#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise shared readers with compiler sentinels in a disposable, offline assembly."""
import argparse
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

from navigation import ROOT, check

sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc


def exercise(args, temp):
    out = temp / "assembly"
    from contextlib import redirect_stdout
    with redirect_stdout(sys.stderr):
        nc.assemble(args.utils, out, "HEAD", False, args.fs, args.sdk, args.kernel)
    marker = temp / "called"
    for tool in ("cargo", "rustc", "rustup"):
        p = temp / tool
        p.write_text('#!/bin/sh\nprintf "%s\\n" "$0" >> "$MARKER"\nexit 91\n')
        p.chmod(0o700)
    env = dict(nc.ENV, PATH=str(temp) + os.pathsep + os.environ["PATH"], MARKER=str(marker),
               LC_ALL="C", TMPDIR=str(temp), NOVAOS_TMPDIR=str(temp), MAKEFLAGS="", MAKEFILES="",
               PYTHONDONTWRITEBYTECODE="1")
    run = [sys.executable, "-B", "components/novacoreutils.py", "run", "--"]
    scripts = "novaOS/boot/diagnostic-"
    commands = {
        "make": ["make", "-j8", "-C", "novaOS", "kernel"],
        "5E": ["sh", scripts + "5e/construire.sh"],
        "5E-tests": ["sh", scripts + "5e/regression.sh", str(temp / "unused")],
        "5I": run + ["rustup", "run", "stable", "rustc", "--edition", "2024", scripts + "5i/relire.rs"],
        "5U": run + ["sh", scripts + "5u/qualifier.sh"],
        "5W": ["sh", scripts + "5w/construire.sh"],
    }
    rows = []

    def probe(label, error, cwd=out):
        for name, cmd in commands.items():
            marker.unlink(missing_ok=True)
            result = sp.run(cmd, cwd=cwd, env=env, stdout=sp.PIPE, stderr=sp.STDOUT)
            text = result.stdout.decode(errors="replace")
            check(result.returncode != 0 and marker.exists() == (error is None)
                  and (error is None or error in text), (label, name, text[-500:]))
            rows.append(dict(case=label, entry=name, tool_called=marker.exists(), expected_error=error))

    probe("unassembled", "No prepared sources", ROOT)
    receipt = out / "components/.novacoreutils.json"
    original = receipt.read_bytes()
    receipt.unlink()
    probe("missing-receipt", "No prepared sources")
    receipt.write_text(json.dumps(dict(json.loads(original), novaOS="1" * 40)))
    probe("substituted-revision", "receipt digest")
    receipt.write_bytes(original)
    shared = out / nc.kernel.SHARED
    old = shared.read_bytes()
    shared.write_bytes(old + b"\n")
    probe("altered-shared", "content " + nc.kernel.SHARED)
    shared.write_bytes(old)
    probe("restored-stop-at-sentinel", None)
    nc.verify(out / "components")
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("utils", "fs", "sdk", "kernel", "scratch"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        print(json.dumps(exercise(args, Path(root)), indent=2, sort_keys=True))
