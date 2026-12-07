# SPDX-License-Identifier: MIT
"""Restore the exact T5 test inputs into a fresh T6 campaign directory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
HISTORY = ROOT / "novaFS/docs/transactions-natives"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare(work, archive):
    if work.parent.resolve(strict=True) != ROOT.parent / "tmp" or work.exists():
        raise ValueError("a fresh direct child of the shared tmp directory is required")
    if shutil.disk_usage(work.parent).free < 30 * 2**30:
        raise ValueError("disk reserve")
    artifact = json.loads((HISTORY / "t5/evidence/artefacts.json").read_bytes())
    if digest(archive.read_bytes()) != artifact["sha256"]:
        raise ValueError("unqualified binary archive")
    history = {}
    for phase in ("t1", "t2", "t3", "t4", "t5"):
        folder = HISTORY / phase / "evidence"
        manifest = folder / "SHA256SUMS"
        for line in manifest.read_text().splitlines():
            sha, filename = line.split(maxsplit=1)
            if Path(filename).name != filename or digest((folder / filename).read_bytes()) != sha:
                raise ValueError((phase, filename))
        history[phase] = digest(manifest.read_bytes())
    work.mkdir(mode=0o700)
    logs = work / "logs"
    logs.mkdir()
    files = {"host/fixture-reader": "outils-hotes/aarch64-apple-darwin/release/novafs",
             "nominal/aarch64/boot.iso": "frozen/nominal/aarch64/boot.iso"}
    for arch in ("aarch64", "x86_64"):
        for profile in ("nominal", "meter-t5"):
            src = f"{profile}/{arch}/novaos.elf"
            files[src] = "frozen/" + src
        files[f"host/{arch}/p9-t4-reader"] = "p9-t4-" + arch
    extracted = {}
    with ZipFile(archive) as z:
        for name, dest in files.items():
            data = z.read(name)
            path = work / dest
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(0o500 if name.startswith("host/") else 0o400)
            extracted[name] = digest(path.read_bytes())
    provenance = dict(history=history, binary_archive=artifact, inputs=extracted)
    (logs / "inputs.json").write_text(json.dumps(provenance, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("archive", type=Path)
    args = p.parse_args()
    prepare(args.work.absolute(), args.archive)
