# SPDX-License-Identifier: MIT
"""Stop only the disposable guest's file service at its selected durable-write boundary."""
import argparse
from contextlib import closing
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS / "nsh_6f"), str(TESTS)]
from volume import NOVA, Volume, digest, require, session_cli
from coexist import qualification_for
import vi_volumes

MARKS = {1:"grouped dependencies 512", 2:"F1 completed", 3:"anchor completed", 4:"F2 completed"}


def observer(stage):
    def watch(q, domain, console, work, box, grant, volume, witnesses, before, offset):
        mark = ("T5 cut " + MARKS[stage]).encode()
        console.until(mark,timeout=90)
        console.until(f"sortie={92+stage}".encode(),console.log.index(mark),timeout=30)
        q.call("stop")
        log=bytes(console.log)
        event=re.search(rb"DEBUG pid=(\d+) "+mark,log)
        require(event is not None,"missing service witness")
        require(re.search(rb"PROC pid="+event[1]+rb" niveau=\S+ pc=0x[0-9a-f]+ sortie="
                          +str(92+stage).encode(),log[event.end():]),"wrong process exit")
        require(b"T5 explicit bytes=" not in log,"confirmed large commit after injected death")
        after={key:q.disk(key) for key in witnesses}
        require(witnesses==after and all(x==[0]*4 for x in after.values()),"protected backend I/O")
        hashes={"internal":digest(work/"internal.raw"),"other":digest(volume.other)}
        require(hashes["other"]==volume.other_hash and hashes["internal"]==
                hashlib.sha256(bytes((work/"internal.raw").stat().st_size)).hexdigest(),"witness hashes")
        if "other6d" in after:
            hashes["usb"]=digest(work/"other.raw")
            require(hashes["usb"]==hashlib.sha256(bytes((work/"other.raw").stat().st_size)).hexdigest(),
                    "protected USB witness")
        disk=q.disk("data6f")
        require(disk[1]>=before[1]+512,"group writes did not reach the backend")
        medium=work/"pio.fat" if (work/"pio.fat").exists() else volume.media
        return dict(serial=log.decode(errors="replace"),stage=stage,service_pid=int(event[1]),
                    exit=92+stage,boot_media_sha256=digest(medium),data_before=before,data_after=disk,
                    witnesses_before=witnesses,witnesses_after=after,witness_hashes=hashes)
    return watch


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("arch",choices=("aarch64","x86_64"))
    parser.add_argument("sector",type=int,choices=(512,4096))
    parser.add_argument("stage",type=int,choices=MARKS)
    args=parser.parse_args()
    tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees=NOVA.parents[1]
    require(tmp.parent==trees/"tmp","private workspace")
    label=f"cut-{args.arch}-{args.sector}-{args.stage}"
    args.tmp=tmp
    args.case="t5-transaction"
    args.label=label
    args.in_service=False
    args.base=trees/"diagnostic-uefi-phase5j/novaOS/build"
    if args.arch=="x86_64":
        sys.path.insert(0,str(TESTS/"nsh_6f1"))
        from run import boot, SharedDomain
        args.domain_type=SharedDomain
    else:
        from native import trial as boot
    session_cli.HOST=tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    with qualification_for(trees,"nominal",functional_label=label), tempfile.TemporaryDirectory(dir=tmp) as d, closing(
        Volume(Path(d),args.sector,large=True,novalogs_witness=args.arch=="x86_64",
               extra_files=[("/t5cut",bytes([args.stage])),("/marque",b"persistant\n")])) as volume:
        source=vi_volumes.contents(4<<20)
        before=volume.inspect({"/f4194304":source},absent=("/t5out","/t5mark"))
        frozen=tmp/"frozen/cuts"/args.arch
        volume.freeze_boot(frozen/"novaos.elf",frozen/"boot.iso" if args.arch=="aarch64" else None)
        args.elf=volume.kernel
        bootlog=boot(args,volume,False,after_admission=observer(args.stage))
        # After QEMU exits only the old reader inspects the image. Observed anchor
        # persistence before F2 is specific to this backend. The caller got no ACK.
        pair={}
        for committed in ([False,True] if args.stage==3 else [args.stage==4]):
            expected={"/f4194304":source,"/t5out":source if committed else b"",
                      "/t5mark":b"4MiBdone" if committed else b""}
            try:
                pair=volume.inspect(expected)
            except ValueError as error:
                if args.stage==3 and not committed and str(error).startswith("independent content"):continue
                raise
            break
        require(pair and len(pair["anchors"])==2, "partial or unmountable volume")
        result=dict(arch=args.arch,sector=args.sector,kernel_sha256=digest(args.elf),
                    stage=args.stage, observed_pair="new" if committed else "old",boot=bootlog,
                    before=before,after=pair)
        (tmp/"logs"/(label+".json")).write_text(json.dumps(result,indent=2)+"\n")
        (tmp/(label+".img.gz")).write_bytes(gzip.compress(volume.path.read_bytes(),mtime=0))
        print(label,result["observed_pair"],pair["generation"],flush=True)


if __name__=="__main__":main()
