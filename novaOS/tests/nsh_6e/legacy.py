"""Exercise the ordinary UART/P9 shell using the original test functions and disposable media."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTS))
import cli
import nsh
import nsh_scripts
import nsh_terminal
import session_cli
sys.path.insert(0, str(TESTS / "ethernet_v1"))
from port_qemu import qualification

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arch", choices=("aarch64","x86_64"))
    args = parser.parse_args()
    folder = Path(os.environ["NOVAOS_TMPDIR"])
    worktrees = TESTS.parents[2]
    host = folder / "outils-hotes/aarch64-apple-darwin/release/novafs"
    for module in (session_cli,cli,nsh,nsh_scripts,nsh_terminal):
        module.HOST = host.resolve(strict=True)
    out = folder / ("uart-" + args.arch + ".json")
    rows = []
    with qualification(worktrees, {}):
        for sector in (512,4096):
            for name, test in (("terminal", nsh_terminal.trial), ("shell", nsh.check), ("scripts", nsh_scripts.trial)):
                with tempfile.TemporaryDirectory(dir=folder) as scratch:
                    evidence = test(args.arch, sector, Path(scratch))
                rows.append({"suite":name, "sector":sector, "arch":args.arch, "result":"pass", "evidence":evidence})
                out.write_text(json.dumps(rows, indent=2, ensure_ascii=False)+"\n")
                print(name,sector,"OK",flush=True)
if __name__=="__main__":
    main()
