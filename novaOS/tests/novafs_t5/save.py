# SPDX-License-Identifier: MIT
"""Exclusive UART reference. The independent reader compares both complete files."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS / "nsh_6f"), str(TESTS)]
from volume import NOVA, require, session_cli
from guest import qualification
from coexist import observe
import vi_performance
import vi_volumes

def main():
    p = argparse.ArgumentParser()
    p.add_argument("label")
    p.add_argument("arch", choices=["x86_64", "aarch64"])
    p.add_argument("sector", type=int, choices=[512,4096])
    p.add_argument("kernel", type=Path)
    args = p.parse_args()
    tmp = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees = NOVA.parents[1]
    require(tmp.parent == trees / "tmp", "private scratch")
    vi_volumes.HOST = session_cli.HOST = tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    os.environ.update(NOVA_ARCH=args.arch, NOVA_KERNEL_ELF=str(args.kernel.resolve(strict=True)))
    case = f"{args.label}-{args.arch}-{args.sector}"
    guard = lambda: observe(trees, case, exclusive=True)
    with qualification(trees, {}, functional_guard=guard), tempfile.TemporaryDirectory(dir=tmp) as d:
        row, = vi_performance.run(args.arch, (4<<20,), Path(d), sector=args.sector)
        # Capture the stopped data medium after the timed window and bytewise verification.
        data = (Path(d) / "p9.raw").read_bytes()
        row["volume_sha256"] = hashlib.sha256(data).hexdigest()
        with (tmp / "logs" / (case + ".img.gz")).open("xb") as output:
            output.write(gzip.compress(data, compresslevel=3, mtime=0))
    row.update(arch=args.arch,sector=args.sector,kernel_sha256=hashlib.sha256(args.kernel.read_bytes()).hexdigest(),
               source_and_destination_verified=True,wall_save_ms=round(row["transfert_avant_oui_ms"]+row["publication_apres_oui_ms"],3))
    (tmp/"logs"/(case+".json")).write_text(json.dumps(row,indent=2)+"\n")
    shutil.copyfile(NOVA/"build"/f"cli-{args.arch}-{args.sector}-vi-perf-4194304.serial",tmp/"logs"/(case+".serial"))

if __name__ == "__main__":
    main()
