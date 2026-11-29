"""Native 6D focus with a separate 6F volume. All media are disposable regular files."""
import argparse
import json
import os
from pathlib import Path
import shutil
import resource
import tempfile
import time
from volume import NOVA, Volume, Grant, digest, session_cli, require
import session
import arm_live
from coexist import qualification_for
from live import Handoff, Controller, machine
from observer import validate
from contextlib import contextmanager

@contextmanager
def guest(a,vol):
    profile="input-usb-nsh-6f-us"
    if a.arch=="aarch64":
        with arm_live.machine(a.tmp,vol.media,
                              token=b"INPUT6D native request",data_volume=vol) as run:
            yield run
    else:
        a.data_volume=vol
        with machine(a,profile) as (q,d,c,wd):
            before=q.disk()
            q.call("device_add",driver="usb-kbd",id="keyboard",bus="input6d.0",port="1")
            q.call("cont")
            yield q,d,Controller(d),c,wd,before

def trial(a,vol,reboot=False,*,after_admission=None):
    with guest(a,vol) as (q,d,hc,c,wd,before):
        q.call("stop")
        box=Handoff(q,d,a.elf)
        ident=vol.verify_backend(q,wd)
        focus=session.FocusExit(q,d,a.elf)
        initial_hash=digest(wd/"internal.raw")
        from_start=q.disk("data6f")
        before_other=q.disk("other6f")
        box.grant(hc,"nominal")
        q.call("cont"); c.until(b"NOVA6F demande volume"); q.call("stop")
        if a.arch=="x86_64":d.system_ram=(0,256<<20)
        g=Grant(q,d,a.elf,box.epoch)
        d.verify()
        if a.arch=="aarch64":
            from sonde import devices
            nodes=list(devices(q.call("query-pci")))
            require([(n["bus"],n["slot"],n["function"]) for n in nodes if n["qdev_id"]=="dataunit"]==[(0,5,0)] and
                    [(n["bus"],n["slot"],n["function"]) for n in nodes if n["qdev_id"]=="canary6f"]==[(0,9,0)] and
                    not any(x in (wd/"trace").read_bytes() for x in [b"virtio_iommu_attach ",b"virtio_iommu_map "]),
                    "pre-existing storage ownership")
        baseline=q.disk("data6f"); mark=(wd/"trace").stat().st_size
        g.submit(vol,a.case); q.call("cont")
        row={"execution":"functional-coexistence" if os.getenv("NOVA6F_EXTERNAL_VM_ROOT") else "exclusive","arch":a.arch,"case":a.case,"kernel_sha256":digest(a.elf),
             "boot_media_sha256":digest(vol.media if a.arch=="aarch64" else wd/"pio.fat"),"geometry":ident,"firmware_data_counters":from_start,
             "internal_before":before,"data_before":baseline}
        if a.case=="t4-recovery":
            import hashlib, struct
            row["epoch_sha256"]=hashlib.sha256(struct.pack("<2Q",*box.epoch)).hexdigest()
        if after_admission is not None:
            return after_admission(q, d, c, wd, box, g, vol, {"internal6d": before, "other6f": before_other}, baseline, mark)
        try:
            if a.arch=="x86_64" or a.case in ("foreign-rid","foreign-serial","old-epoch","novalogs","shared-irq"):
                c.until(b"INPUT6D terminal Err(",timeout=30)
                c.until(b"\n",c.log.index(b"INPUT6D terminal Err("))
                require(g.word(0)==7 and box.get(0)==7 and q.disk("data6f")==baseline and b"nsh> " not in c.log,
                        "refused admission and HID quarantine")
                row.update(refused=True,storage_state=7,keyboard_state=7)
                if a.case=="shared-irq":require(b"admission refusee Route" in c.log,"unattributed IRQ refusal")
            elif a.case in ("withdraw","isolation-lost"):
                c.until(b"nsh> ",timeout=30)
                require(g.word(0)==3,"missing mounted volume")
                q.call("stop")
                boundary=q.disk("data6f")
                g.d.qword(g.pa,4 if a.case=="withdraw" else 7)
                q.call("cont")
                c.until(b"INPUT6D terminal Err(",timeout=30)
                c.until(b"\n",c.log.index(b"INPUT6D terminal Err("))
                require(g.word(0)==(8 if a.case=="withdraw" else 7) and box.get(0)==7 and
                        boundary==q.disk("data6f"),"unexpected access after stopping")
                row["withdraw_boundary"]=boundary
                row["storage_state"]=g.word(0)
                row["keyboard_state"]=box.get(0)
                require((b"retrait=Ok(())" if a.case=="withdraw" else b"retrait=Err(Quarantine)") in c.log,
                        "missing storage outcome")
            else:
                c.until(b"nsh> ",timeout=30)
                require(g.word(0)==3,"volume not admitted")
                keys=session.Keys(q,box,"us",focus)
                from exercise import Commands
                cli=Commands(c,keys.text)
                if a.case=="console":
                    from operator_console import interact, terminal_result
                    interact(q,c,keys)
                    q.call("stop")
                    d.verify()
                    q.call("cont")
                    session.withdraw(q,d,hc,box,keys)
                    status = terminal_result(c.s)
                    require(g.word(0)==8 and q.disk()==before and q.disk("other6f")==before_other and
                            digest(wd/"internal.raw")==initial_hash and digest(vol.other)==vol.other_hash,
                            "operator session retirement or protected medium")
                    from isolation import disk_domain
                    with (wd/"trace").open("rb") as source:
                        source.seek(mark)
                        disk_domain(source.read().decode(),d,True)
                    return {"shell_status":status}
                if a.case=="t5-transaction":
                    cli.success("cat /t5mark","4MiBdone")
                elif a.case=="t4-recovery":
                    cli.success("cat /peerpub",a.recovery_text)
                elif a.case=="power-cut":
                    if reboot:
                        cli.success("wc -c /f4194304","4194304")
                        cli.success("! test -e copy")
                    else:
                        keys.text("cp /f4194304 copy")
                        previous=q.disk("data6f")
                        keys.text("\n")
                        deadline=time.monotonic()+15
                        while q.disk("data6f")[1]<previous[1]+16:
                            require(time.monotonic()<deadline,"transaction never issued its first writes")
                            time.sleep(.005)
                        q.call("stop")
                        require(g.word(0)==3 and box.get(0)==3 and q.disk()==before and q.disk("other6f")==before_other,
                                "power cut outside the live isolated transaction")
                        row.update(cut_after=q.disk("data6f"),cut_before=previous,internal_after=q.disk(),
                                   internal_sha256=digest(wd/"internal.raw"),other_before=before_other,other_after=q.disk("other6f"),
                                   other_sha256=digest(vol.other),storage_state_at_cut=g.word(0))
                        require(row["internal_sha256"]==initial_hash and row["other_sha256"]==vol.other_hash,"protected witnesses")
                        # Context manager terminates the stopped VM without guest shutdown.
                        return row
                elif a.case=="full":
                    row["saturation"]=cli.fill(vol.size,reboot)
                elif a.case=="long-command":
                    if not reboot:
                        cli.run("cp /f4194304 copy",timeout=150)
                        require(cli.status()==0,"copy failed or focus disappeared")
                    cli.run("wc -c copy","4194304",timeout=150)
                    require(cli.status()==0,"invalid long-file read")
                    cli.success("echo focus","focus")
                elif a.case=="stat-latency":
                    row["df_samples_ms"]=cli.stat_latency()
                elif a.case=="large":
                    row["large_io"]=cli.large(q,reboot)
                else:
                    cli.workload(reboot)
                row["commands"]=cli.samples
                q.call("stop")
                d.verify()
                q.call("cont")
                row["keyboard_tables_rechecked_after_commands"]=True
                keys.text("exit\n")
                c.until(b"Session closed."); session.withdraw(q,d,hc,box,keys)
                c.until(b"INPUT6D terminal Ok(())")
                require(g.word(0)==8 and b"retrait=Ok(())" in c.log,"storage revocation")
                row["keyboard_observer"]=validate((wd/"trace").read_text(),d,True)
        except BaseException:
            if a.case!="console":print(bytes(c.log[-1400:]).decode(errors="replace"),flush=True)
            raise
        row.update(internal_after=q.disk(),data_after=q.disk("data6f"),internal_sha256=digest(wd/"internal.raw"),
                   serial=bytes(c.log[c.log.index(b"NOVA6F demande volume"):]).decode(errors="replace"))
        require(row["internal_after"]==before and initial_hash==row["internal_sha256"],"internal canary I/O")
        row.update(other_before=before_other,other_after=q.disk("other6f"),other_sha256=digest(vol.other))
        require(row["other_before"]==row["other_after"] and row["other_sha256"]==vol.other_hash,"unauthorized secondary disk I/O")
        trace=(wd/"trace").read_bytes()[mark:]
        retained=[s for s in trace.splitlines() if s.startswith((b"virtio_iommu_",b"smmuv3_cmdq_opcode",b"vtd_inv_desc_"))]
        row["iommu_trace"]=[s.decode(errors="strict") for s in retained]
        if a.arch=="aarch64" and a.case in ("nominal","separate-novalogs","large","stat-latency","long-command","power-cut","full","withdraw","isolation-lost","t4-recovery","t5-transaction"):
            from isolation import disk_domain
            row["storage_domain"]=disk_domain(trace.decode(),d,a.case!="isolation-lost")
            if getattr(a,"record_storage_apertures",False):
                row["storage_apertures"]={"ram":list(d.system_ram),"keyboard_bank":d.root}
        return row

def main():
    p=argparse.ArgumentParser()
    p.add_argument("arch",choices=("aarch64","x86_64"))
    p.add_argument("case",choices=("nominal","large","long-command","stat-latency","console","separate-novalogs","full","power-cut","shared-irq","foreign-rid","foreign-serial","old-epoch","novalogs","withdraw","isolation-lost"))
    p.add_argument("sector",type=int,choices=(512,4096))
    p.add_argument("--repeat-id",type=int,help="preserve a distinct full-volume repetition")
    a=p.parse_args()
    if a.repeat_id is not None and (a.case!="full" or a.repeat_id<1):
        p.error("positive repetition number for the saturation scenario required")
    if a.case == "console" and a.arch != "aarch64":
        p.error("Conteneur de stockage et clavier conjointement qualifiés sur ArmVirt uniquement.")
    a.tmp=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    worktrees=NOVA.parents[1]
    require(a.tmp.parent==(worktrees/"tmp").resolve() and shutil.disk_usage(a.tmp).free>=30*(1<<30),"campaign scratch/reserve")
    a.base=worktrees/"diagnostic-uefi-phase5j/novaOS/build"
    target="x86_64-unknown-none" if a.arch=="x86_64" else "aarch64-unknown-none-softfloat"
    a.elf=a.tmp/"cargo"/target/"release/novaos"
    session_cli.HOST=a.tmp/"outils-hotes/aarch64-apple-darwin/release/novafs"
    with qualification_for(worktrees,a.case),tempfile.TemporaryDirectory(dir=a.tmp) as tmp:
        vol=Volume(Path(tmp),a.sector,large=a.case in ("large","long-command","power-cut"),fill=a.case=="full",
                   novalogs_witness=a.case=="separate-novalogs")
        if a.case=="shared-irq":vol.other_slot=10
        try:
            vol.freeze_boot(a.elf,a.tmp/"aarch64-input-usb-nsh-6f-us.iso" if a.arch=="aarch64" else None)
            a.elf=vol.kernel
            initial=vol.inspect()
            start=resource.getrusage(resource.RUSAGE_CHILDREN)
            row=trial(a,vol)
            if a.case=="console":
                # User input is ephemeral; no shell transcript or volume is exported.
                vol.inspect()
                print("NovaFS console closed",flush=True)
                raise SystemExit(row["shell_status"])
            end=resource.getrusage(resource.RUSAGE_CHILDREN)
            row["first_vm_and_observer_child_cpu_s"]=round(end.ru_utime+end.ru_stime-start.ru_utime-start.ru_stime,4)
            if a.arch=="aarch64" and a.case in ("nominal","separate-novalogs","large","long-command","power-cut","full"):
                expected={"/binaire":session_cli.BINARY,"/texte":"café\n".encode(),"/trace":b"persistant\n"}
                if a.case in ("large","long-command"):
                    from vi_volumes import contents
                    expected={"/f4194304":contents(4<<20),"/copy":contents(4<<20)}
                elif a.case=="power-cut":
                    from vi_volumes import contents
                    expected={"/f4194304":contents(4<<20)}
                elif a.case=="full":
                    from volume import fill_payload
                    expected={"/charge":fill_payload(),"/bloc1":fill_payload(),"/trace":b"persistant\n"}
                    if row["saturation"]["create_status"]==0:expected["/reprise"]=b""
                absent=("/copy",) if a.case=="power-cut" else ()
                after=vol.inspect(expected,absent)
                if a.case=="power-cut":
                    captured=a.tmp/("cut-aarch64-"+str(a.sector)+"-"+after["image_sha256"]+".raw")
                    if not captured.exists():
                        with vol.path.open("rb") as src,captured.open("xb") as dst:shutil.copyfileobj(src,dst)
                    require(digest(captured)==after["image_sha256"],"cut image copy")
                row["reboot"]=trial(a,vol,True)
                recovered=vol.inspect(expected,absent)
                require(initial["fs"]==after["fs"]==recovered["fs"] and initial["lv"]==after["lv"]==recovered["lv"] and
                        (initial["generation"]<=after["generation"] if a.case=="power-cut" else initial["generation"]<after["generation"]) and
                        after["generation"]<=recovered["generation"],"P9 identity and monotone generation")
                row["offline_verify"]=[initial,after,recovered]
        finally: vol.close()
    suffix="" if a.repeat_id is None else f"-trial-{a.repeat_id}"
    (a.tmp/f"native-{a.arch}-{a.case}-{a.sector}{suffix}.json").write_text(json.dumps(row,indent=2)+"\n")
if __name__=="__main__":main()
