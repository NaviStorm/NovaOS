# SPDX-License-Identifier: MIT
"""Retain tested binaries and boot media in the private lab archive, checking guest hashes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

from proofs import ARCHES, CELLS, MODES, cell_name, mode, require


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def collect(scratch, public):
    files = {"proof/qualification-t3.zip": public}
    actor_names = ["nsh.elf", "storage-media.bin", "storage-disk.bin", "storage-relay.bin"]
    with zipfile.ZipFile(public) as z:
        manifest = json.loads(z.read("manifest.json"))
        for scenario in MODES:
            for arch in ARCHES:
                prefix = f"{scenario}/{arch}"
                frozen = scratch / "frozen" / prefix
                kernel = frozen / "novaos.elf"
                require(sha(kernel) == manifest["kernels"][scenario][arch], prefix + ": kernel")
                files[prefix + "/novaos.elf"] = kernel
                cells = [cell_name(c, a, s) for c, a, s in CELLS if a == arch and mode(c) == scenario]
                hashes = set()
                for name in cells:
                    b = json.loads(z.read(name + ".json"))["boot"]
                    hashes.add(b.get("boot_media_sha256", b.get("boot_media")))
                for h in hashes:
                    require(isinstance(h, str) and len(h) == 64, prefix + ": boot digest")
                    media = scratch / f"boot-q35-{h}.fat" if arch == "x86_64" else frozen / "boot.iso"
                    require(sha(media) == h, prefix + ": boot bytes")
                    files[prefix + "/media/" + media.name] = media
                target = "x86_64-unknown-none" if arch == "x86_64" else "aarch64-unknown-none-softfloat"
                objects = scratch / "cargo" / target / "release" / "build"
                image = kernel.read_bytes()
                for name in actor_names + (["t3-reader.elf"] if scenario not in ("baseline","historical") else []):
                    found = {}
                    for candidate in objects.glob("novaos-*/out/" + name):
                        data = candidate.read_bytes()
                        if data and data in image:
                            found[hashlib.sha256(data).hexdigest()] = candidate
                    require(len(found) == 1, prefix + ": embedded actor " + name)
                    files[prefix + "/actors/" + name] = next(iter(found.values()))
    for arch in ARCHES:
        target = arch + "-apple-darwin"
        deps = scratch / "target" / target / "release/deps"
        for name in ("transactions_t3", "transactions_t3_pressure", "transactions_t2"):
            candidates = [p for p in deps.glob(name + "-*") if p.is_file() and os.access(p, os.X_OK)]
            require(len(candidates) == 1, target + ": test binary " + name)
            files["host/" + target + "/" + name] = candidates[0]
    files["host/aarch64-apple-darwin/novafs"] = scratch / "outils-hotes/aarch64-apple-darwin/release/novafs"
    return files


def archive(scratch, public, destination):
    require(public.is_file() and not destination.exists(), "new private archive directory required")
    require(not destination.is_relative_to(scratch), "archive must survive scratch cleanup")
    files = collect(scratch, public)
    members = {n: {"bytes": p.stat().st_size, "sha256": sha(p)} for n, p in sorted(files.items())}
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".archive-t3-") as temp:
        stage = Path(temp) / destination.name
        stage.mkdir(mode=0o700)
        bundle = stage / "binaires-t3.zip"
        with zipfile.ZipFile(bundle, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for name in members:
                info = zipfile.ZipInfo(name)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o700 if os.access(files[name], os.X_OK) else 0o600) << 16
                with files[name].open("rb") as src, z.open(info, "w") as dst:
                    shutil.copyfileobj(src, dst)
        with zipfile.ZipFile(bundle) as z:
            require(z.namelist() == list(members), "private archive inventory")
            for name, expected in members.items():
                with z.open(name) as src:
                    require(hashlib.file_digest(src, "sha256").hexdigest() == expected["sha256"]
                            and z.getinfo(name).file_size == expected["bytes"], name)
        index = stage / "membres.json"
        index.write_text(json.dumps(members, indent=2, sort_keys=True) + "\n")
        sums = stage / "SHA256SUMS"
        sums.write_text(f"{sha(bundle)}  {bundle.name}\n{sha(index)}  {index.name}\n")
        stage.rename(destination)
    print(json.dumps({"archive": bundle.name, "sha256": sha(destination / bundle.name),
                      "verified_members": len(members), "bytes": (destination / bundle.name).stat().st_size}))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("scratch", "public", "destination"):
        ap.add_argument(key, type=Path)
    a = ap.parse_args()
    archive(a.scratch.resolve(strict=True), a.public.resolve(strict=True), a.destination.resolve())
