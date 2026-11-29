"""Run the original four-MiB durable-save witness with a private native P9 volume."""
import json
import os
from pathlib import Path
import resource
import shutil
import sys
import tempfile
from volume import NOVA, require, session_cli
sys.path.insert(0,str(NOVA/"tests"))
from guest import qualification
import vi_performance
import vi_volumes

def main():
    instrumented = sys.argv[1:]==["--instrumented"]
    require(instrumented or not sys.argv[1:],"reference mode")
    scratch=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    worktrees=NOVA.parents[1]
    require(scratch.parent==(worktrees/"tmp").resolve() and shutil.disk_usage(scratch).free>30*(1<<30),
            "campaign space")
    vi_volumes.HOST=session_cli.HOST=scratch/"outils-hotes/aarch64-apple-darwin/release/novafs"
    for arch,target in (("aarch64","aarch64-unknown-none-softfloat"),("x86_64","x86_64-unknown-none")):
        os.environ["NOVA_ARCH"]=arch
        os.environ["NOVA_KERNEL_ELF"]=str(scratch/("meters-target" if instrumented else "ordinary")/target/"release/novaos")
        with qualification(worktrees,{}),tempfile.TemporaryDirectory(dir=scratch) as directory:
            start=resource.getrusage(resource.RUSAGE_CHILDREN)
            result,=vi_performance.run(arch,(4<<20,),Path(directory))
            end=resource.getrusage(resource.RUSAGE_CHILDREN)
        result.update(architecture=arch,source="ordinary UART/P9 reference",sector=4096,
                      fs_verified_and_destination_recovered=True,
                      wall_save_ms=result["transfert_avant_oui_ms"]+result["publication_apres_oui_ms"],
                      whole_run_child_cpu_s=round(end.ru_stime+end.ru_utime-start.ru_stime-start.ru_utime,3))
        prefix="save-metered" if instrumented else "save"
        (scratch/f"{prefix}-{arch}.json").write_text(json.dumps(result,indent=2)+"\n")
        if instrumented:
            from read_meter import parse
            journal=NOVA/"build"/f"cli-{arch}-4096-vi-perf-4194304.serial"
            raw=scratch/f"save-window-{arch}.json"
            raw.write_text(json.dumps([result]))
            proof=parse(journal.read_text(),result)
            (scratch/f"save-ipc-{arch}.json").write_text(json.dumps(proof,indent=2)+"\n")
            shutil.copyfile(journal,scratch/f"save-metered-{arch}.serial")

if __name__=="__main__":main()
