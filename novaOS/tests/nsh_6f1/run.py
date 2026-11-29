"""Functional Q35 6F.1 qualification in a fresh regular-file fixture."""
import argparse
import gzip
import hashlib
import struct
import shutil
import time
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"nsh_6f"))
from volume import NOVA, Volume, Grant, digest, require, session_cli
import session
from live import machine, Handoff, Controller
from authority import TAG, SharedDomain
from oracle import inspect_trace
from coexist import qualification_for
from exercise import Commands

def retire_keyboard(q,d,hc,box,keys,at_irq=None):
    evidence=None
    if at_irq:
        before=box.get(41)
        evidence=at_irq(lambda: box.set(0,4))
    else:
        if not keys.focus.left():keys.edge("shift",True)
        q.call("stop")
        before=box.get(41);box.set(0,4);q.call("cont")
        if keys.focus.left():q.key("shift",True)
        q.key("shift",False)
    box.await_state(5)
    last=box.get(41)
    require(last in (before,before+1),"in-flight IN during retirement")
    hc.events=box.get(40)
    require(d.u64(hc.ir+24)&~15==hc.io("event")+16*(hc.events%256),"HID consumer")
    receipt=hc.revoke()
    require(receipt["controller_halted"],"no controller halt")
    box.set(0,9);box.await_state(8)
    return dict(boundary=before,completed=last,hardware_halt=True,consumed=True,in_service=evidence)

def boot(a,vol,reboot,*,after_admission=None):
    a.data_volume=vol
    with machine(a,"input-usb-nsh-6f1-us") as (q,d,c,wd):
        media=wd/"pio.fat"
        frozen=a.tmp/("boot-q35-"+digest(media)+".fat")
        if not frozen.exists():
            with media.open("rb") as src, frozen.open("xb") as dst:shutil.copyfileobj(src,dst)
        require(digest(frozen)==digest(media),"frozen boot medium")
        box=Handoff(q,d,a.elf)
        focus=session.FocusExit(q,d,a.elf)
        identity=vol.verify_backend(q,wd)
        witnesses={k:q.disk(k) for k in ("internal6d","other6f","other6d")}
        hashes={str(k):digest(p) for k,p in (("internal",wd/"internal.raw"),("other",vol.other),("usb",wd/"other.raw"))}
        q.call("device_add",driver="usb-kbd",id="keyboard",bus="input6d.0",port="1")
        q.call("cont")
        hc=Controller(d)
        q.call("stop");box.grant(hc,"nominal");box.set(37,TAG);q.call("cont")
        c.until(b"NOVA6F demande volume",timeout=15)
        q.call("stop");g=Grant(q,d,a.elf,box.epoch)
        pre=d.snapshot(True,False,True,False)
        data_before=q.disk("data6f") if after_admission is not None else None
        g.submit(vol,"nominal");q.call("cont")
        if after_admission is not None:
            return after_admission(q, d, c, wd, box, g, vol, witnesses, data_before, d.guest_trace_start)
        c.until(b"nsh> ",timeout=30)
        q.call("stop")
        mounted=d.snapshot(True,True,True,True)
        mounted["sources"]={k:d.source(k,True) for k in ("hid","disk")}
        q.call("cont")
        keys=session.Keys(q,box,"us",focus)
        cli=Commands(c,keys.text)
        if a.case=="console":
            # Never retain an operator's commands, output or volume.
            from operator_console import interact, terminal_result
            interact(q,c,keys)
            retire_keyboard(q,d,hc,box,keys)
            status=terminal_result(c.s)
            q.call("stop")
            d.snapshot(False,False,False,False)
            d.lapic_without(0x51,0x54)
            require(g.word(0)==8 and all(q.disk(k)==v==d.reset_io[k] for k,v in witnesses.items()),
                    "operator partition or lease retirement")
            require(hashes=={"internal":digest(wd/"internal.raw"),"other":digest(vol.other),"usb":digest(wd/"other.raw")},
                    "operator protected medium changed")
            return dict(shell_status=status)
        independent={}
        saturation={}
        large_io=[]
        at_entry=None
        retired=None
        offset=None
        if a.case=="hid-first":
            # A foreground cp has many separate P9 requests and one slot in the
            # block queue. Its publication and final FLUSH must follow HID retirement.
            keys.text("cp /f4194304 after")
            start_disk=q.disk("data6f")
            keys.text("\n")
            deadline=time.monotonic()+15
            while q.disk("data6f")[1]<start_disk[1]+32:
                require(time.monotonic()<deadline,"foreground read not in flight")
                time.sleep(.005)
            if a.in_service:
                from irq_boundary import withdraw_at_handler
                at_entry=lambda publish:withdraw_at_handler(q,d,wd,a.elf,"hid",publish)
            receipt=retire_keyboard(q,d,hc,box,keys,at_entry)
            q.call("stop")
            offset=(wd/"trace").stat().st_size;retired=d.rid
            peer=d.snapshot(False,True,False,True)
            peer["sources"]={k:d.source(k,k=="disk") for k in ("hid","disk")}
            require(peer["disk_pages"]==mounted["disk_pages"] and g.word(0)==3,"peer ownership after HID retirement")
            independent=dict(peer=peer,before=q.disk("data6f"),lapic=d.lapic_without(0x54))
            q.call("cont")
            # The independent offline reader checks the destination after teardown.
        else:
            if a.case=="t5-transaction":
                cli.success("cat /t5mark","4MiBdone")
            elif a.case=="t4-recovery":
                cli.success("cat /peerpub",a.recovery_text)
            elif a.case=="disk-first":
                cli.success("cat /marque","persistant")
                if a.in_service:
                    from irq_boundary import withdraw_at_handler
                    keys.text("cat /marque")
                    at_entry=withdraw_at_handler(q,d,wd,a.elf,"disk",lambda:g.d.qword(g.pa,4))
                else:
                    q.call("stop");g.d.qword(g.pa,4);q.call("cont")
                c.until(b"NOVA6F fin acteurs",timeout=30)
                q.call("stop")
                offset=(wd/"trace").stat().st_size;retired=48
                peer=d.snapshot(True,False,True,False)
                peer["sources"]={k:d.source(k,k=="hid") for k in ("hid","disk")}
                require(g.word(0)==8 and box.get(0)==3 and peer["hid_pages"]==pre["hid_pages"],
                        "active keyboard during storage retirement")
                independent=dict(peer=peer,before=q.disk("data6f"),lapic=d.lapic_without(0x51),hid_before=box.get(41),in_service=at_entry)
                q.call("cont")
                cli.run("cat /marque")
                denied=cli.status()
                require(denied==11,"revoked storage capability status")
                independent["denied_status"]=denied
                cli.success("echo SURVIVANT","SURVIVANT")
                independent.update(hid_after=box.get(41),after=q.disk("data6f"))
                require(independent["hid_after"]>independent["hid_before"] and independent["before"]==independent["after"],
                        "keyboard progress or retired volume")
            elif a.case=="large":
                large_io=cli.large(q,reboot)
            elif a.case=="full":
                saturation=cli.fill(vol.size,reboot)
            elif a.case=="smoke":
                cli.success("echo usb","usb")
            else:
                cli.workload(reboot)
            keys.text("exit\n")
            c.until(b"Session closed.")
            receipt=retire_keyboard(q,d,hc,box,keys)
        terminal=b"INPUT6D terminal Err(5)" if a.case=="disk-first" else b"INPUT6D terminal Ok(())"
        c.until(terminal,timeout=300 if a.case=="hid-first" else 45)
        q.call("stop")
        end=d.snapshot(False,False,False,False)
        end["sources"]={k:d.source(k,False) for k in ("hid","disk")}
        require(g.word(0)==8,"storage release")
        final_lapic=d.lapic_without(0x51,0x54)
        if a.case=="hid-first":
            independent["after"]=q.disk("data6f")
            require(all(independent["after"][i]>independent["before"][i] for i in (0,1,2)),
                    "new read/write/FLUSH after keyboard retirement")
        after={k:q.disk(k) for k in witnesses}
        after_hashes={str(k):digest(p) for k,p in (("internal",wd/"internal.raw"),("other",vol.other),("usb",wd/"other.raw"))}
        require(after==witnesses and after_hashes==hashes,"protected media operations or content")
        reset={k:d.reset_io[k] for k in witnesses}
        require(all(v==[0,0,0,0] for v in reset.values()) and reset==witnesses,"firmware operations on protected media before the shell")
        raw_trace=(wd/"trace").read_bytes()[d.guest_trace_start:]
        boundary=offset-d.guest_trace_start if offset is not None else None
        hardware,trace=inspect_trace(raw_trace,mounted,end,retired,boundary)
        require(re.search(rb"NOVA6F1 HID retired irq=\d+ wait=\d+ stray=0",c.log),"stray HID IRQ")
        trace_file=a.tmp/f"trace-{a.label}-{vol.sector}-{int(reboot)}.txt.gz"
        trace_file.write_bytes(gzip.compress(("\n".join(trace)+"\n").encode(),mtime=0))
        return dict(arch="x86_64",sector=vol.sector,case=a.case,reboot=reboot,identity=identity,
                    boot_media=digest(wd/"pio.fat"),kernel=digest(a.elf),epoch_sha256=hashlib.sha256(struct.pack("<2Q",*box.epoch)).hexdigest(),pre=pre,mounted=mounted,end=end,
                    commands=[r["command"] for r in cli.samples],receipt=receipt,reset=reset,witnesses=witnesses,after=after,
                    final_lapic=final_lapic,independent=independent,terminal=terminal.decode(),
                    witness_hashes=hashes,after_hashes=after_hashes,serial=c.log.decode(errors="replace"),
                    hardware=hardware,**({"large_io":large_io} if large_io else {}),**({"saturation":saturation} if saturation else {}),trace_file=trace_file.name,trace_sha256=digest(trace_file))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("case",choices=("smoke","nominal","disk-first","hid-first","console"));p.add_argument("sector",type=int,choices=(512,4096))
    p.add_argument("--in-service",action="store_true",help="withdraw at the first instruction of the real IRQ handler")
    a=p.parse_args();a.arch="x86_64";a.domain_type=SharedDomain
    if a.in_service and a.case not in ("hid-first","disk-first"):p.error("withdrawal case required")
    a.label=("irq-" if a.in_service else "")+a.case
    a.tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees=NOVA.parents[1];require(a.tmp.parent==trees/"tmp","scratch")
    a.base=trees/"diagnostic-uefi-phase5j/novaOS/build"
    a.elf=a.tmp/"cargo/x86_64-unknown-none/release/novaos"
    session_cli.HOST=a.tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    with qualification_for(trees,"nominal",functional_label=f"6F1/{a.label}/{a.sector}"),tempfile.TemporaryDirectory(dir=a.tmp) as tmp,ExitStack() as stack:
        vol=Volume(Path(tmp),a.sector,large=a.case=="hid-first",novalogs_witness=True);stack.callback(vol.close)
        vol.freeze_boot(a.elf);a.elf=vol.kernel
        initial=vol.inspect()
        rows=[boot(a,vol,False)]
        if a.case=="console":
            vol.inspect()
            print("NovaFS console closed",flush=True)
            raise SystemExit(rows[0]["shell_status"])
        if a.case=="hid-first":
            from vi_volumes import contents
            rows.append(dict(offline=[initial,vol.inspect({"/after":contents(4<<20),"/f4194304":contents(4<<20)})]))
        if a.case=="nominal":
            files={"/binaire":session_cli.BINARY,"/texte":"café\n".encode(),"/trace":b"persistant\n"}
            after=vol.inspect(files)
            rows.append(boot(a,vol,True))
            recovered=vol.inspect(files)
            require(initial["fs"]==after["fs"]==recovered["fs"] and initial["generation"]<after["generation"]<=recovered["generation"],"P9 generation")
            rows.append(dict(offline=[initial,after,recovered]))
        output=a.tmp/f"q35-{a.label}-{a.sector}.json"
        output.write_text(json.dumps(rows,indent=2)+"\n");print(output.name,"OK")
if __name__=="__main__":main()
