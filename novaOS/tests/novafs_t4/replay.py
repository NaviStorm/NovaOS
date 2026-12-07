# SPDX-License-Identifier: MIT
"""Replay the first boot's actual application receipt against a colliding ID on the second boot."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from reboot import TESTS
from volume import NOVA, Volume, digest, require, session_cli
from coexist import qualification_for


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("arch",choices=("aarch64","x86_64"))
    p.add_argument("sector",type=int,choices=(512,4096))
    args=p.parse_args()
    tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees=NOVA.parents[1]
    require(tmp.parent==trees/"tmp","private workspace")
    name=f"t4-replay-{args.arch}-{args.sector}"
    a=SimpleNamespace(arch=args.arch,tmp=tmp,case="t4-recovery",in_service=False,label=name,
                      recovery_text="afterF1",base=trees/"diagnostic-uefi-phase5j/novaOS/build")
    if args.arch=="aarch64":
        from native import trial as boot
    else:
        sys.path.insert(0,str(TESTS/"nsh_6f1"))
        from run import boot,SharedDomain
        a.domain_type=SharedDomain
    session_cli.HOST=tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    with qualification_for(trees,"nominal",functional_label=name),tempfile.TemporaryDirectory(dir=tmp) as private:
        vol=Volume(Path(private),args.sector,novalogs_witness=args.arch=="x86_64",extra_files=[("/peerpub",b"initial")])
        try:
            frozen=tmp/"frozen/novafs-t4-replay"/args.arch
            vol.freeze_boot(frozen/"novaos.elf",frozen/"boot.iso" if args.arch=="aarch64" else None)
            a.elf=vol.kernel
            before=vol.inspect({"/peerpub":b"initial"},absent=("/saved-reply",))
            first=boot(a,vol,False)
            require("T4 application saved exact confirmed reply" in first["serial"],"no live confirmation")
            mid=vol.inspect({"/peerpub":b"afterF1"})
            slot=max(mid["anchors"],key=mid["anchors"].get)
            with vol.path.open("rb") as f:
                saved=subprocess.check_output([session_cli.HOST,"salvage",str(vol.size//4096),str(args.sector),
                            before["fs"],before["lv"],slot,"/saved-reply"],stdin=f)
            require(len(saved)==128 and saved[3]==0 and saved[4:6]==bytes((48,0)) and saved[24]==7,
                    "invalid saved application frame")
            second=boot(a,vol,True)
            require("T4 stale QUERY COMMIT ABORT ACK history=33 current colliding ticket intact" in second["serial"]
                    and first["epoch_sha256"]!=second["epoch_sha256"],"missing independent incarnation")
            after=vol.inspect({"/saved-reply":saved,"/peerpub":b"afterF1"})
            require(before["fs"]==after["fs"] and before["lv"]==after["lv"],"volume substitution")
            (tmp/(name+".img.gz")).write_bytes(gzip.compress(vol.path.read_bytes(),mtime=0))
            (tmp/(name+".json")).write_text(json.dumps(dict(arch=args.arch,sector=args.sector,
                before=before,mid=mid,after=after,boots=[first,second],kernel=digest(a.elf),
                recorded_receipt_sha256=hashlib.sha256(saved).hexdigest()),indent=2)+"\n")
            print(name,"OK",flush=True)
        finally:
            vol.close()


if __name__=="__main__":
    main()
