# SPDX-License-Identifier: MIT
"""Cold boot using exactly the stopped vi medium and copy the saved bytes in the guest."""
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
from cli import Terminal
from coexist import qualification_for
from volume import NOVA, require


def reboot(arch, sector, work):
    logs = work / "logs"
    case = f"t6-{arch}-{sector}"
    record = json.loads((logs / (case + ".json")).read_bytes())
    kernel = work / "frozen/meter-t5" / arch / "novaos.elf"
    require(hashlib.sha256(kernel.read_bytes()).hexdigest() == record["kernel_sha256"], "saved kernel")
    os.environ.update(NOVA_ARCH=arch, NOVA_KERNEL_ELF=str(kernel))
    dest = logs / ("cold-" + case)
    if dest.with_suffix(".json").exists():
        raise FileExistsError(dest)
    with qualification_for(NOVA.parents[1], "nominal", functional_label="cold-" + case), tempfile.TemporaryDirectory(dir=work) as folder:
        medium = Path(folder) / "restart.raw"
        with gzip.open(logs / (case + ".img.gz"), "rb") as src, medium.open("xb") as out:
            shutil.copyfileobj(src, out)
        before = hashlib.sha256(medium.read_bytes()).hexdigest()
        require(before == record["volume_sha256"], "cold boot medium differs from stopped save")
        with Terminal(arch, sector, medium, "cold-" + case, test=True) as term:
            term.until(b"nsh> ", 150, refus=b"BLOC session terminee ok=false")
            term.vm.stdin.write(b"cp /c4194304 /temoin6\n")
            term.until(b"\r\nnsh> ", 240, refus=b"BLOC session terminee ok=false")
            term.line("wc -c /temoin6", has=("4194305",))
            term.exit()
        data = medium.read_bytes()
        shutil.copyfile(term.archive, dest.with_suffix(".serial"))
        with dest.with_suffix(".img.gz").open("xb") as out:
            out.write(gzip.compress(data, compresslevel=3, mtime=0))
        result = dict(arch=arch, sector=sector, kernel_sha256=record["kernel_sha256"],
                      input_sha256=before, output_sha256=hashlib.sha256(data).hexdigest(),
                      source="/c4194304", copy="/temoin6", guest_bytes=4194305)
        dest.with_suffix(".json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("arch", choices=("aarch64", "x86_64"))
    p.add_argument("sector", type=int, choices=(512, 4096))
    args = p.parse_args()
    reboot(args.arch, args.sector, Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True))
