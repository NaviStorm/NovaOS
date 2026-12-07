# SPDX-License-Identifier: MIT
"""One disposable 6F/6F.1 cell with an independent P9 reader."""
from contextlib import ExitStack
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from types import SimpleNamespace

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("arch",choices=("aarch64","x86_64"))
    ap.add_argument("sector",type=int,choices=(512,4096))
    ap.add_argument("--case",choices=("nominal","disk-first","hid-first","withdraw","publication-death","prepare-death","full","baseline","historical"),default="nominal")
    args=ap.parse_args()
    if args.case in ("hid-first","disk-first") and args.arch!="x86_64":ap.error("Q35 scenario")
    if args.case=="withdraw" and args.arch!="aarch64":ap.error("ArmVirt scenario")
    tests=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(tests/"nsh_6f"))
    if args.arch=="x86_64":
        sys.path.insert(0,str(tests/"nsh_6f1"))
        from run import boot, SharedDomain
    else:
        from native import trial
    from volume import NOVA,Volume,require,session_cli,digest
    from coexist import qualification_for
    trees=NOVA.parents[1]
    tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    require(tmp.parent==trees/"tmp","private scratch")
    variant = args.case if args.case in ("baseline","historical","prepare-death","publication-death") else "nominal"
    frozen = tmp / "frozen" / variant / args.arch
    elf = frozen / "novaos.elf"
    a=SimpleNamespace(arch=args.arch,sector=args.sector,elf=elf,tmp=tmp,
                      base=trees/"diagnostic-uefi-phase5j/novaOS/build",
                      case="nominal",label="t3",in_service=False,record_storage_apertures=True)
    if args.case in ("hid-first","disk-first","withdraw","full"):a.case=args.case
    a.label="t3-"+args.case
    death=args.case=="publication-death"
    extra=[("/peerpub",b"initial")] if death else []
    if args.case=="hid-first":extra.append(("/marque",b"persistant\n"))
    if args.arch=="x86_64":a.domain_type=SharedDomain
    session_cli.HOST=tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    with qualification_for(trees,"nominal",functional_label="T3/"+args.case+"/"+args.arch+"/"+str(args.sector)),tempfile.TemporaryDirectory(dir=tmp) as wd,ExitStack() as protect:
        volume=Volume(Path(wd),args.sector,large=args.case=="hid-first",fill=args.case=="full",novalogs_witness=args.arch=="x86_64",extra_files=extra)
        protect.callback(volume.close)
        before=volume.inspect(absent=("/t3a","/t3b"))
        iso=None if args.arch=="x86_64" else frozen/"boot.iso"
        volume.freeze_boot(elf,iso)
        a.elf=volume.kernel
        row=boot(a,volume,False) if args.arch=="x86_64" else trial(a,volume,False)
        baseline=args.case in ("baseline","historical")
        expected={"/trace":b"persistant\n"} if baseline else {"/t3a":b"alphaT3","/t3b":b"bravoT3"}
        if args.case=="full":
            require(row["saturation"]["status"]==23,"physical allocation of the disposable file")
            expected["/trace"]=b"persistant\n"
        if args.case=="hid-first":
            from vi_volumes import contents
            expected["/after"]=contents(4<<20)
        if death:expected["/peerpub"]=b"afterF1"
        after=volume.inspect(expected,absent=("/t3a","/t3b","/t3-private") if baseline else ("/t3-private",))
        import gzip
        name=f"t3-{args.case}-{args.arch}-{args.sector}"
        (tmp/(name+".img.gz")).write_bytes(gzip.compress(volume.path.read_bytes(),mtime=0))
        serial=row["serial"]
        if baseline:
            require("T3 PUBLICATION" not in serial and after["generation"]>before["generation"],"legacy file-v2 workload")
            proof={"arch":args.arch,"sector":args.sector,"kernel":digest(elf),"before":before,"after":after,
                   "marker":"file-v2","commit_costs":[],"boot":row,"exclusive_timing":False}
            (tmp/(name+".json")).write_text(json.dumps(proof,indent=2)+"\n")
            return
        if death:
            words=["T3 F1 confirmed","T3 CLIENT exit after F1","T3 F2 confirmed peer revoked","T3 writer stale retry"]
            require(all(x in serial for x in words) and [serial.index(x) for x in words]==sorted(serial.index(x) for x in words),"client lifetime at F1/F2")
        elif args.case=="prepare-death":
            words=["T3 PREPARE first disk read","T3 CLIENT exit during PREPARE","T3 PREPARE returned peer revoked"]
            require(all(x in serial for x in words) and [serial.index(x) for x in words]==sorted(serial.index(x) for x in words),"client lifetime during PREPARE")
        else:require("T3 PEER C11 C++20 READY exit" in serial,"read-only SDK client did not reach READY")
        commit_costs=[list(map(int,v)) for v in re.findall(r"T3 COMMIT status=(\d+) read_blocks=(\d+) written_blocks=(\d+) flush=(\d+) block_ipc=(\d+)",serial)]
        require(len(commit_costs)==(2 if death else 1) and all(status==0 and reads>=0 and writes>=3 and flush==2 and ipc>=reads+writes+flush for status,reads,writes,flush,ipc in commit_costs),"block service traffic for real publication")
        require("T3 root subtree verified metadata BUSY private name aborted" in serial,"subtree gate")
        mark=re.search(r"T3 PUBLICATION before=(\d+) after=(\d+) transaction_requests=(\d+) keys=2 legacy_busy=1 replay=1 private_read=1 peer_sdk=1 queued=1 death_wakeup=1 pending_replies=8 commits_without_wait=10 delegated_alias=1 clients=3 shared_pair=1 legacy_stage=1",serial)
        require(mark and int(mark[2])==int(mark[1])+1,"missing one-generation decision")
        require(before["fs"]==after["fs"] and before["lv"]==after["lv"] and after["generation"]>=int(mark[2]),"lineage or generation")
        proof={"arch":args.arch,"sector":args.sector,"kernel":digest(elf),"before":before,"after":after,
               "marker":mark.group(0),"commit_costs":commit_costs,"boot":row,"exclusive_timing":False}
        path=tmp/(name+".json")
        path.write_text(json.dumps(proof,indent=2)+"\n")
        print(path.name,proof["marker"],flush=True)
if __name__=="__main__":main()
