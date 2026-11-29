# SPDX-License-Identifier: MIT
"""Retain each UART test boot medium and independently verify its embedded ELF."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]


def retain(stage, arch, sector, work):
    path = ROOT / f"novaOS/build/cli-test-{arch}.iso"
    binary = work / f"frozen/meter-t5/{arch}/novaos.elf"
    with tempfile.TemporaryDirectory(dir=work) as wd:
        elf = Path(wd) / "kernel"
        subprocess.run(["xorriso", "-osirrox", "on", "-indev", path, "-extract", "/boot/novaos.elf", elf],
                       check=True, capture_output=True)
        if elf.read_bytes() != binary.read_bytes():
            raise ValueError("unexpected boot kernel")
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    folder = work / "media"
    folder.mkdir(exist_ok=True)
    dest = folder / (sha + ".iso")
    if not dest.exists():
        shutil.copyfile(path, dest)
    if dest.read_bytes() != data:
        raise ValueError("boot medium copy")
    record = dict(stage=stage, arch=arch, sector=sector, media_sha256=sha,
                  kernel_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
    with (work / "logs" / f"boot-{stage}-{arch}-{sector}.json").open("x") as out:
        json.dump(record, out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("save", "reboot"))
    parser.add_argument("arch", choices=("x86_64", "aarch64"))
    parser.add_argument("sector", type=int, choices=(512, 4096))
    args = parser.parse_args()
    retain(args.stage, args.arch, args.sector, Path(os.environ["NOVAOS_TMPDIR"]))
