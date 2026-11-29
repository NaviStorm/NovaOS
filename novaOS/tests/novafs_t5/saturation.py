# SPDX-License-Identifier: MIT
"""Retain every independent full-volume boot, including a regression if admission fails."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ARCHES = ("aarch64", "x86_64")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--boots", type=int, default=3)
    args = parser.parse_args()
    if args.boots < 1:
        parser.error("positive boot count")
    work = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    for number in range(1, args.boots + 1):
        out = work / "saturation" / str(number)
        out.mkdir(parents=True, exist_ok=True)
        for arch in ARCHES:
            for sector in (512, 4096):
                stem = f"t3-full-{arch}-{sector}"
                with (out / (stem + ".run")).open("x") as log:
                    subprocess.run([sys.executable, "-B", HERE.parent / "novafs_t3/guest.py",
                                    arch, str(sector), "--case", "full"], stdout=log,
                                   stderr=subprocess.STDOUT, check=True)
                for suffix in (".json", ".img.gz"):
                    shutil.copyfile(work / (stem + suffix), out / (stem + suffix))
                row = json.loads((out / (stem + ".json")).read_bytes())
                if arch == "x86_64":
                    trace = row["boot"]["trace_file"]
                    if Path(trace).name != trace:
                        raise ValueError("trace path")
                    shutil.copyfile(work / trace, out / trace)
                outcome = row["boot"]["saturation"]
                if outcome["status"] != 23 or not outcome["space_recovered"]:
                    raise ValueError((stem, number, outcome))
                print(number, stem, outcome, flush=True)


if __name__ == "__main__":
    main()
