#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Use the production assembler with no historical NovaAuth blobs or fallback checkout."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc


def prove(args, fixture):
    revision = nc.git(ROOT, "rev-parse", "--verify", args.revision + "^{commit}").decode().strip()
    lock = nc.auth.pin()
    omitted = {row["blob"] for row in lock["files"].values()}
    keep = {revision, nc.git(ROOT, "rev-parse", revision + "^{tree}").decode().strip()}
    for line in nc.git(ROOT, "ls-tree", "-rtz", revision).split(b"\0"):
        if line:
            spec, path = line.decode().split("\t", 1)
            if path not in lock["files"]:
                keep.add(spec.split()[2])
    nc.require(len(omitted) == 113 and not omitted & keep, "aliased historical blob")
    nc.git(fixture, "init", "-q", "--template=")
    with tempfile.TemporaryFile(dir=fixture) as pack:
        sp.run(["git", "-C", ROOT, "pack-objects", "--stdout", "--window=0", "--no-reuse-delta"],
               input=("\n".join(sorted(keep)) + "\n").encode(), stdout=pack, env=nc.ENV, check=True)
        pack.seek(0)
        sp.run(["git", "-C", fixture, "index-pack", "--stdin"], stdin=pack, env=nc.ENV,
               stdout=sp.DEVNULL, check=True)
    nc.require(not (fixture / ".git/objects/info/alternates").exists(), "unexpected alternate")
    missing = sp.check_output(["git", "-C", fixture, "cat-file", "--batch-check"],
                              input=("\n".join(sorted(omitted)) + "\n").encode(), env=nc.ENV)
    nc.require(missing.decode().splitlines() == [n + " missing" for n in sorted(omitted)], "fallback")
    nc.require(not nc.git(fixture, "remote").strip(), "unexpected remote")
    nc.require(not (fixture / "novaOS").exists(), "unexpected checkout")
    # Only the reviewed entry point, helpers and locks are present in the fixture checkout.
    files = ("novacoreutils", "novafs_source", "novasdk_source", "novakernel_source",
             "novadrivers_source", "novashell_source", "novanet_source", "novaauth_source", "projection_source", "integrator_source")
    paths = [name + ".py" for name in files]
    paths.extend("nova" + name + ".lock.json" for name in ("coreutils", "fs", "sdk", "kernel", "drivers", "shell", "net", "auth"))
    directory = fixture / "components"
    directory.mkdir()
    for name in paths:
        (directory / name).write_bytes(nc.git(fixture, "show", revision + ":components/" + name))
    cmd = [sys.executable, "-B", directory / "novacoreutils.py", "assemble", args.utils, args.output,
           "--revision", revision, "--novafs-repo", args.fs, "--novasdk-repo", args.sdk,
           "--novakernel-repo", args.kernel, "--novadrivers-repo", args.drivers, "--novashell-repo", args.shell,
           "--novanet-repo", args.net, "--novaauth-repo", args.auth]
    result = sp.run(cmd, env=nc.ENV, capture_output=True)
    nc.require(result.returncode == 0 and not result.stderr, result.stderr.decode(errors="replace"))
    gate = args.output / "components/novacoreutils.py"
    sp.run([sys.executable, "-B", gate, "check"], env=nc.ENV, check=True)
    receipt = (gate.parent / ".novacoreutils.json").read_bytes()
    for path, row in lock["files"].items():
        nc.projection.match(path, row, (args.output / path).read_bytes())
    nc.require(not (fixture / "novaOS").exists(), "historical checkout appeared")
    recorded = json.loads(receipt, object_pairs_hook=nc.projection.unique)
    nc.auth.check_history(fixture, revision, lock, recorded["novaAuth"], nc.git)
    nc.require(len(recorded["novaAuth"]["mixed"]) == 193, "Auth, neighbours and notice")
    again = sp.check_output(["git", "-C", fixture, "cat-file", "--batch-check"],
                            input=("\n".join(sorted(omitted)) + "\n").encode(), env=nc.ENV)
    nc.require(again == missing, "historical objects appeared")
    print(json.dumps(dict(revision=revision, omitted=sorted(omitted), stderr_bytes=0,
                          receipt_sha256=nc.projection.digest(receipt)), indent=2, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--revision", default="HEAD")
    for arg in ("utils", "fs", "sdk", "kernel", "drivers", "shell", "net", "auth", "scratch", "output"):
        cli.add_argument("--" + arg, required=True, type=lambda s: Path(s).absolute())
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        prove(args, Path(root))
