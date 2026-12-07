# SPDX-License-Identifier: MPL-2.0
"""Compile the pinned old engine and the candidate in separate target directories."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

if not __debug__:
    raise RuntimeError("Qualification requires Python assertions")

BASE = "898ca9a7001d01b699c9e45a355e49267a0ccb06"
ROOT = Path(__file__).resolve().parents[3]
ARCHES = ("aarch64", "x86_64")


def call(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def build(root, targets, isa, feature):
    target = isa + "-apple-darwin"
    args = ["rustup", "run", "stable", "cargo", "build", "--locked", "--offline",
            "--release", "--target", target, "--example", "t2-compat"]
    if feature:
        args.extend(["--features", "experimental-transactions"])
    env = {**os.environ, "CARGO_TARGET_DIR": str(targets)}
    for tool in ("rustc", "rustdoc"):
        env[tool.upper()] = subprocess.check_output(
            ["rustup", "which", "--toolchain", "stable", tool], text=True).strip()
    call(args, cwd=root, env=env)
    return targets / target / "release/examples/t2-compat"


def run(binary, op, sector, data=None):
    return subprocess.check_output([binary, op, str(sector)], input=data)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(work):
    work.mkdir(parents=True, exist_ok=False)
    historical = work / "source"
    historical.mkdir()
    with subprocess.Popen(["git", "archive", BASE, "novaFS"], cwd=ROOT,
                          stdout=subprocess.PIPE) as archive:
        with tarfile.open(fileobj=archive.stdout, mode="r|") as contents:
            contents.extractall(historical, filter="data")
        if archive.wait():
            raise RuntimeError("git archive")
    witness = Path(__file__).with_name("compat.rs")
    examples = historical / "novaFS/examples"
    examples.mkdir(exist_ok=True)
    shutil.copyfile(witness, examples / "t2-compat.rs")
    old = {a: build(historical / "novaFS", work / "old-target", a, False) for a in ARCHES}
    new = {a: build(ROOT / "novaFS", Path(os.environ["CARGO_TARGET_DIR"]).resolve(), a, True)
           for a in ARCHES}
    exchange(old, new, work / "evidence", witness)


def exchange(old, new, evidence, witness):
    evidence.mkdir()
    report = {"base": BASE, "witness_sha256": sha(witness.read_bytes()), "cases": [],
              "implicit_writers": {},
              "binaries": {name: {a: sha(exe.read_bytes()) for a, exe in group.items()}
                           for name, group in [("T1", old), ("T2", new)]}}
    for sector in [512, 4096]:
        source = run(old[ARCHES[0]], "emit", sector)
        produced = {}
        for revision, writers in [("T1", old), ("T2", new)]:
            for arch, writer in writers.items():
                legacy = run(writer, "emit", sector)
                assert legacy == source
                produced[f"{revision}/{arch}"] = sha(legacy)
        report["implicit_writers"][str(sector)] = produced
        applied = run(new[ARCHES[0]], "apply", sector, source)
        assert applied != source and applied == run(new[ARCHES[1]], "apply", sector, source)
        for label, data in [("old", source), ("new", applied)]:
            filename = f"{label}-{sector}.img.gz"
            # Fixed header, including the OS marker, independent of machine name and date.
            buf = io.BytesIO()
            with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as stream:
                stream.write(data)
            packed = buf.getvalue()
            assert gzip.decompress(packed) == data
            (evidence / filename).write_bytes(packed)
            checks = {}
            for revision, readers in [("T1", old), ("T2", new)]:
                for arch, reader in readers.items():
                    checks[f"{revision}/{arch}"] = json.loads(run(reader, label, sector, data))
            expected = list(checks.values())[0]
            assert all(c == expected and c["both_slots_verified"] for c in checks.values())
            if label == "old":
                old_generation = expected["generation"]
            else:
                assert expected["generation"] == old_generation + 1
            report["cases"].append({"file": filename, "bytes": len(data),
                                    "image_sha256": sha(data), "gzip_sha256": sha(packed),
                                    "sector": sector, "readers": checks})
    (evidence / "interop.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
