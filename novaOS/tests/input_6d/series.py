"""Three cold QEMU boots per ISA, identical physical key and French layout."""
import argparse
import json
import resource
import time
from pathlib import Path
from types import SimpleNamespace
from arm_live import machine as arm_machine
from guest import qualification
from iommu import require
from live import Handoff, exercise, native


def series(worktrees, tmp, base, rounds=3, samples=384):
    result=[]
    with qualification(worktrees,{}):
        for boot in range(1, rounds+1):
            for arch,target in (("x86_64","x86_64-unknown-none"),("aarch64","aarch64-unknown-none-softfloat")):
                args=SimpleNamespace(tmp=tmp,base=base,samples=samples,benchmark=True,
                    elf=tmp/"cargo"/target/"release/novaos",
                    trace_out=tmp/(arch+"-dma.json.gz") if boot==1 else None)
                started=time.monotonic()
                cpu=resource.getrusage(resource.RUSAGE_CHILDREN)
                if arch=="x86_64":
                    row=native(args,"nominal",True)
                else:
                    with arm_machine(tmp,tmp/"aarch64-input-usb-fr.iso",token=b"INPUT6D native request") as (q,d,hc,c,wd,baseline):
                        q.call("stop")
                        box=Handoff(q,d,args.elf)
                        row=exercise(args,"nominal",True,q,d,c,wd,baseline,box,hc)
                end=resource.getrusage(resource.RUSAGE_CHILDREN)
                require(len(row["latency_us"])==samples and row["submissions"] in (samples*2+1,samples*2+2),"sample or completion count")
                require(row["internal_before"]==row["internal_after"] and row["observer"]["confined"],"isolation")
                row.update(architecture=arch,boot=boot,wall_s_including_boot=round(time.monotonic()-started,5),
                    emulator_and_helpers_cpu_s=round(end.ru_utime+end.ru_stime-cpu.ru_utime-cpu.ru_stime,5))
                result.append(row)
                (tmp/"series.json").write_text(json.dumps(result,indent=2)+"\n")
                print(arch,boot,samples,"OK",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("worktrees","tmp","base"):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    series(a.worktrees,a.tmp.resolve(),a.base.resolve())
