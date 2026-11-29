"""Exercise the actual 6F operator frontend using a foreground pseudoterminal."""
import json
import os
from pathlib import Path
import sys

from volume import digest
from operator_test import trial

if __name__ == "__main__":
    work=Path(os.environ["NOVAOS_TMPDIR"])
    entry=[sys.executable,"-B",str(Path(__file__).with_name("native.py")),"aarch64","console","4096"]
    commands=[("cat /documents/exemple.txt",b"NovaOS"),("cp /marque temoin",None),
              ("cat temoin",b"persistant"),("df",b"Available_blocks")]
    row=trial("aarch64","us",0,entry=entry,commands=commands,closed=b"NovaFS console closed")
    row.update(commands=[cmd for cmd,_ in commands],kernel_sha256=digest(work/"cargo/aarch64-unknown-none-softfloat/release/novaos"),
               execution="functional-coexistence" if os.getenv("NOVA6F_EXTERNAL_VM_ROOT") else "exclusive")
    (work/"console-aarch64.json").write_text(json.dumps(row,indent=2)+"\n")
