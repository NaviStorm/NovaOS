# SPDX-License-Identifier: MIT
"""A 4 MiB explicit transaction through the real T3 service and isolated 6F lease."""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
from contextlib import closing

def main():
    p=argparse.ArgumentParser()
    p.add_argument("arch",choices=["aarch64","x86_64"])
    p.add_argument("sector",type=int,choices=[512,4096])
    p.add_argument("--hid-copy", action="store_true", help="time the existing HID cp workload independently")
    p.add_argument("--costs", action="store_true", help="measure ID_NEW through first confirmed COMMIT")
    args=p.parse_args()
    if args.costs and args.hid_copy: p.error("select one workload")
    tests=Path(__file__).resolve().parents[1]
    sys.path[:0]=[str(tests/"nsh_6f"),str(tests)]
    if args.arch=="x86_64":
        sys.path.insert(0,str(tests/"nsh_6f1"))
        from run import boot,SharedDomain
    else:
        from native import trial as boot
    from volume import NOVA,Volume,digest,require,session_cli
    from coexist import qualification_for
    import vi_volumes
    tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees=NOVA.parents[1]
    require(tmp.parent==trees/"tmp","private workspace")
    frozen=tmp/"frozen"/("costs" if args.costs else "nominal")/args.arch
    a=SimpleNamespace(arch=args.arch,sector=args.sector,tmp=tmp,elf=frozen/"novaos.elf",label="t5",
        case="t5-transaction",in_service=False,record_storage_apertures=True,
        base=trees/"diagnostic-uefi-phase5j/novaOS/build")
    if a.arch=="x86_64":a.domain_type=SharedDomain
    session_cli.HOST=tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    label=f"t5-tx-{a.arch}-{a.sector}"
    if args.costs:
        a.label="tx-cost"
        label=f"tx-cost-{a.arch}-{a.sector}"
    if args.hid_copy:
        a.case="large"
        a.label="hid-copy"
        label=f"hid-copy-{a.arch}-{a.sector}"
    guard = qualification_for(trees,"large") if args.hid_copy else qualification_for(trees,"nominal",functional_label=label)
    with guard, tempfile.TemporaryDirectory(dir=tmp) as d, closing(
        Volume(Path(d),a.sector,large=True,novalogs_witness=a.arch=="x86_64",extra_files=[("/marque",b"persistant\n")])) as vol:
        source=vi_volumes.contents(4<<20)
        before=vol.inspect({"/f4194304":source},absent=("/t5out","/t5mark"))
        vol.freeze_boot(a.elf,frozen/"boot.iso" if a.arch=="aarch64" else None)
        a.elf=vol.kernel
        row=boot(a,vol,False)
        expected={"/f4194304":source,"/t5out":source,"/t5mark":b"4MiBdone","/t3a":b"alphaT3","/t3b":b"bravoT3"}
        if args.hid_copy:
            expected["/copy"]=source
        after=vol.inspect(expected)
        marker=re.search(r"T5 explicit bytes=4194304 objects=2 before=(\d+) generation=(\d+) commit_replay=1",row["serial"])
        require(marker and int(marker[2])==int(marker[1])+1,"single-generation transaction")
        costs=[list(map(int,r)) for r in re.findall(r"T3 COMMIT status=(\d+) read_blocks=(\d+) written_blocks=(\d+) flush=(\d+) block_ipc=(\d+)",row["serial"])]
        require(len(costs)==2 and costs[-1][0]==0 and costs[-1][2]>=1025 and costs[-1][3]==2,"actual commit counters")
        result=dict(arch=a.arch,sector=a.sector,kernel_sha256=digest(a.elf),marker=marker.group(0),
                    before=before,after=after,commit_costs=costs,boot=row)
        if args.costs:
            import ast
            counter,=re.findall(r"T5 window calls=(\d+) io=(\[[^\]]+\]) phases=(\[[^\]]+\])",row["serial"])
            calls=int(counter[0])
            io,phases=map(ast.literal_eval,counter[1:])
            require(calls==11 and sum(phases)==io[3] and phases[2]==costs[-1][4] and io[2]==2,"full service window")
            result["window"]=dict(application_rounds=calls,io=io,block_phases=phases)
        (tmp/"logs"/(label+".json")).write_text(json.dumps(result,indent=2)+"\n")
        (tmp/(label+".img.gz")).write_bytes(gzip.compress(vol.path.read_bytes(),mtime=0))
        print(label,marker.group(0),costs[-1])

if __name__=="__main__":main()
