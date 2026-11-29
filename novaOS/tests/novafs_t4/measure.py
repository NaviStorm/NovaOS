# SPDX-License-Identifier: MIT
"""Run only the prebuilt recovery benchmark while holding the shared exclusive slot."""
import os
from pathlib import Path
import subprocess
import sys

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TESTS/"nsh_6f"))
from volume import NOVA, require
from coexist import qualification_for


def main():
    tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    require(tmp.parent==NOVA.parents[1]/"tmp","private scratch")
    require(not os.getenv("NOVA6F_EXTERNAL_VM_ROOT"),"official host measurements require an exclusive slot")
    with qualification_for(NOVA.parents[1],"stat-latency"):
        for arch in ("aarch64","x86_64"):
            deps=tmp/"target"/(arch+"-apple-darwin")/"release/deps"
            binary,=[p for p in deps.glob("transactions_t4-*") if p.is_file() and os.access(p,os.X_OK)]
            subprocess.run([binary,"--ignored","--exact","measure::recovery_costs","--test-threads=1"],
                           env=dict(os.environ,T4_EVIDENCE=str(tmp/"host"/arch)),check=True)


if __name__=="__main__":
    main()
