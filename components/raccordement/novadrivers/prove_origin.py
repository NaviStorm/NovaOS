#!/usr/bin/env python3
# SPDX-License-Identifier: MIT

# Adapted from the NovaOS 04B object-store proof (MIT).
"""Positive provenance control using a disposable, deliberately incomplete object store."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc


def prove(args, scratch):
    # No refs, checkout, alternates, transport, synthetic commit or source removal.
    revision = nc.git(ROOT, "rev-parse", "--verify", args.revision + "^{commit}").decode().strip()
    repo = scratch / "fixture"
    sp.check_call(["git", "init", "--quiet", "--template=", repo], env=nc.ENV)
    files = nc.drivers.pin()["files"]
    omitted = {row["blob"].encode() for row in files.values()}
    sdk = nc.sdk.pin()["files"]
    retained = {}
    keep = {revision.encode(), nc.git(ROOT, "rev-parse", revision + "^{tree}").strip()}
    for entry in nc.git(ROOT, "ls-tree", "-rtz", revision).split(b"\0"):
        if not entry:
            continue
        spec, name = entry.split(b"\t", 1)
        if name.decode() not in files:
            keep.add(spec.split()[2])
            if spec.split()[1] == b"blob" and name.decode() not in sdk:
                retained[name.decode()] = spec.split()
    omitted -= keep  # a blob with a second, non-Drivers path must stay accessible
    nc.require(len(omitted) == len(files), "a historical blob is still available")
    with tempfile.TemporaryFile(dir=scratch) as stream:
        sp.run(["git", "-C", ROOT, "pack-objects", "--stdout", "--window=0", "--no-reuse-delta"],
               input=b"\n".join(sorted(keep)) + b"\n", stdout=stream, env=nc.ENV, check=True)
        stream.seek(0)
        sp.run(["git", "-C", repo, "index-pack", "--stdin"], stdin=stream, stdout=sp.DEVNULL,
               env=nc.ENV, check=True)
    names = sorted(omitted)
    missing = sp.check_output(["git", "-C", repo, "cat-file", "--batch-check"],
                              input=b"\n".join(names) + b"\n", env=nc.ENV).splitlines()
    nc.require(missing == [n + b" missing" for n in names], "historical blob available")
    tools = repo / "components"
    tools.mkdir()
    for path in (nc.LOCK, nc.fs.LOCK, nc.sdk.LOCK, nc.kernel.LOCK, nc.drivers.LOCK):
        (tools / path.name).write_bytes(nc.git(ROOT, "show", revision + ":components/" + path.name))
    for module in (nc, nc.fs, nc.sdk, nc.kernel, nc.drivers, nc.projection):
        name = Path(module.__file__).name
        (tools / name).write_bytes(nc.git(ROOT, "show", revision + ":components/" + name))
    out = scratch / "assembly"
    process = sp.run([sys.executable, "-B", tools / "novacoreutils.py", "assemble", args.utils, out,
            "--revision", revision, "--novafs-repo", args.fs, "--novasdk-repo", args.sdk,
            "--novakernel-repo", args.kernel, "--novadrivers-repo", args.drivers], env=nc.ENV, check=True, stdout=sp.DEVNULL, stderr=sp.PIPE)
    nc.verify(out / "components")
    diagnostics = process.stderr.decode().splitlines()
    for line in diagnostics:
        nc.require(line.startswith("error: invalid object ") and line.split()[4].encode() in omitted,
                   "unexpected fixture diagnostic: " + line)
    for name, (mode, _, blob) in retained.items():
        path = out / name
        nc.require(path.resolve(strict=True) == path and path.is_file(), name)
        data = path.read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest().encode()
        nc.require(blob == actual and (mode == b"100755") == bool(path.stat().st_mode & 0o111), name)
    print(json.dumps(dict(revision=revision, imported=len(files), absent_blobs=len(names),
                          fixture_diagnostics=diagnostics, retained_checked=len(retained),
                          absent_paths=sorted(n for n, r in files.items() if r["blob"].encode() in omitted)),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--revision", default="HEAD")
    for name in ("utils", "fs", "sdk", "kernel", "drivers", "scratch"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=args.scratch) as root:
        prove(args, Path(root))
