# SPDX-License-Identifier: MIT
"""Paired, cold QEMU boots. Keep every completed observation, including missed targets."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "nsh_6f"), str(HERE.parent)]
from read_meter import parse

TARGETS = {"aarch64": "aarch64-unknown-none-softfloat", "x86_64": "x86_64-unknown-none"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--boots", type=int, default=5)
    parser.add_argument("--first-index", type=int, default=1)
    args = parser.parse_args()
    if min(args.boots, args.first_index) < 1:
        parser.error("positive sample count required")
    logs = Path(os.environ["NOVAOS_TMPDIR"]) / "logs"
    for index in range(args.first_index, args.first_index + args.boots):
        builds = [("base", args.baseline), ("t5", args.candidate)]
        if index % 2 == 0:
            builds.reverse()
        for arch, target in TARGETS.items():
            for sector in (512, 4096):
                for name, folder in builds:
                    label = f"series-{index:02}-{name}"
                    case = f"{label}-{arch}-{sector}"
                    kernel = folder / target / "release/novaos"
                    output = logs / (case + ".result.json")
                    if output.exists():
                        raise FileExistsError(output)
                    with (logs / (case + ".run")).open("x") as transcript:
                        subprocess.run([sys.executable, "-B", HERE / "save.py", label, arch,
                                        str(sector), kernel], stdout=transcript,
                                       stderr=subprocess.STDOUT, check=True)
                    raw=json.loads((logs / (case + ".json")).read_text())
                    result=parse((logs / (case + ".serial")).read_text(),raw)
                    result.update(arch=arch, sector=sector, build=name, boot=index,
                                  kernel_sha256=raw["kernel_sha256"],
                                  editor_resident_kib=raw["resident_vi_kio"])
                    output.write_text(json.dumps(result,indent=2)+"\n")
                    print(case, result["total_with_acknowledged_gifts"],
                          result["wall_save_ms"],flush=True)


if __name__ == "__main__":
    main()
