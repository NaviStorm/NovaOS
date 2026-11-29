# SPDX-License-Identifier: MIT
"""Run prebuilt host measurements in the same exclusive slot as the 6F family."""
import os
from pathlib import Path
import subprocess
import sys

def main():
    tests=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(tests/"nsh_6f"))
    from volume import NOVA
    from coexist import qualification_for
    tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    with qualification_for(NOVA.parents[1],"stat-latency"):
        for target in ("aarch64-apple-darwin","x86_64-apple-darwin"):
            files=[p for p in (tmp/"target"/target/"release/deps").glob("transactions_t3-*") if p.is_file() and os.access(p,os.X_OK)]
            if len(files)!=1:raise RuntimeError("ambiguous/missing prebuilt host test")
            subprocess.run([files[0],"--ignored","--exact","measure::exclusive_costs","--test-threads=1"],check=True)
if __name__=="__main__":main()
