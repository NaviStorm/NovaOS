# SPDX-License-Identifier: MIT
"""Build private metered binaries from the selected checkout using the 6F probe."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
BASE="8ae6dd5918aa382e5c5a70bb2b3f3cecc9c9ca92"

def replace_once(s,old,new):
    if s.count(old)!=1:raise ValueError(old)
    return s.replace(old,new)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",choices=["base","candidate"])
    args=p.parse_args()
    tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    if tmp.parent!=ROOT.parent/"tmp":raise ValueError("private scratch")
    script=(ROOT/"novaOS/tests/nsh_6f/meters.sh").read_text()
    script=replace_once(script,next(l for l in script.splitlines() if l.startswith("root=")),'root="$PWD"')
    script=replace_once(script,"base=bcc84c7ea1916a2e56d7a6428666500e7f458b2b",
                         "base="+(BASE if args.source=="base" else "HEAD"))
    if args.source=="candidate":
        after='git archive "$base" components novaFS novaOS | tar -x -C "$src"'
        script=replace_once(script,after,after+'''
python3 -B - "$src" <<'OVERLAY'
import subprocess,shutil,sys
from pathlib import Path
root=Path(sys.argv[1])
scope=["--","components","novaFS","novaOS"]
files=subprocess.check_output(["git","diff","HEAD","--name-only","-z",*scope])
files+=subprocess.check_output(["git","ls-files","--others","--exclude-standard","-z",*scope])
for raw in files.split(b"\\0"):
    if not raw:continue
    p=Path(raw.decode())
    dest=root/p
    if not p.exists():
        dest.unlink(missing_ok=True)
    else:
        if not p.is_file() or p.is_symlink():raise ValueError(p)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,dest)
OVERLAY''')
    script=replace_once(script,'"$NOVAOS_TMPDIR/meters-target"',f'"$NOVAOS_TMPDIR/meter-{args.source}"')
    script=replace_once(script,"python3 -B novaOS/tests/nsh_6f/reference.py --instrumented","")
    if args.source=="candidate":
        script=replace_once(script,"git apply --no-index","git apply --no-index --exclude=components/vi/main.rs")
        after='for target in aarch64-unknown-none-softfloat x86_64-unknown-none; do'
        script=replace_once(script,after,'python3 -B novaOS/tests/novafs_t5/probes.py "$src"\n'+after)
    # The shell text is the version-controlled historical instrumentation, transformed above.
    subprocess.run(["sh","-eu","-c",script],cwd=ROOT,check=True)

if __name__=="__main__":main()
