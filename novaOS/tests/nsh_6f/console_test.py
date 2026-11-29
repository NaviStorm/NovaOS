"""Exercise the actual 6F operator frontend using a foreground pseudoterminal."""
import json
import os
from pathlib import Path
import sys

from volume import digest
from operator_test import trial

if __name__ == "__main__":
    work=Path(os.environ["NOVAOS_TMPDIR"])
    arch=sys.argv[1] if len(sys.argv)==2 else "aarch64"
    if arch not in ("x86_64","aarch64") or len(sys.argv)>2:raise SystemExit("aarch64 | x86_64")
    if arch=="x86_64":
        entry=[sys.executable,"-B",str(Path(__file__).resolve().parents[1]/"nsh_6f1/run.py"),"console","4096"]
    else:
        entry=[sys.executable,"-B",str(Path(__file__).with_name("native.py")),arch,"console","4096"]
    commands=[("cat /documents/exemple.txt",b"NovaOS"),("cp /marque temoin",None),
              ("cat temoin",b"persistant"),("df",b"Available_blocks")]
    row=trial(arch,"us",0,entry=entry,commands=commands,closed=b"NovaFS console closed")
    target="aarch64-unknown-none-softfloat" if arch=="aarch64" else "x86_64-unknown-none"
    row.update(commands=[cmd for cmd,_ in commands],kernel_sha256=digest(work/"cargo"/target/"release/novaos"),
               execution="functional-coexistence" if os.getenv("NOVA6F_EXTERNAL_VM_ROOT") else "exclusive")
    (work/f"console-{arch}.json").write_text(json.dumps(row,indent=2)+"\n")
