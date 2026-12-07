# SPDX-License-Identifier: MIT
"""Measure incremental heap and CPU in the exact prepared host binaries, under the common lock."""
import os
from pathlib import Path
import subprocess
import sys

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTS / "nsh_6f"))
from volume import NOVA, require
from coexist import qualification_for


def main():
    tmp = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    require(tmp.parent == NOVA.parents[1] / "tmp", "private workspace")
    require(not os.getenv("NOVA6F_EXTERNAL_VM_ROOT"), "exclusive slot required")
    with qualification_for(NOVA.parents[1], "stat-latency"):
        for isa in ("aarch64", "x86_64"):
            exe = tmp / "target" / (isa + "-apple-darwin") / "release/examples/t5-measure"
            with (tmp / "logs" / ("heap-" + isa + ".jsonl")).open("x") as out:
                for _ in range(5):
                    subprocess.run([exe], stdout=out, check=True)


if __name__ == "__main__":
    main()
