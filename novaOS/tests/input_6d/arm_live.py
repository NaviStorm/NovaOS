"""AArch64, actual keyboard/controller and focused EL0 session in the same QEMU virt process."""
import argparse
from contextlib import contextmanager, ExitStack
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from guest import NOVA, Monitor, qualification, pixels, record
from live import Console, connect, exercise, Handoff
from smmu import ArmDomain
from iommu import TestBus, require
from sonde import windows, hmp
from xhci import Controller


@contextmanager
def machine(folder, iso, inherited=False, token=b"INPUT6D READY", display="none", data_volume=None):
    with tempfile.TemporaryDirectory(dir=folder) as prefix, ExitStack() as st:
        wd=Path(prefix)
        disk=wd/"internal.raw"
        disk.write_bytes(bytes(1<<20))
        trace=st.enter_context((wd/"trace").open("wb"))
        cmd=["sh",str(NOVA/"scripts/qemu.sh"),"-S","-display",display,"-monitor","none","-qmp","stdio",
             "-qtest","unix:bus,server=on,wait=off","-qtest-log","/dev/null","-serial","unix:serial,server=on,wait=off",
             "-device","pxb-pcie,bus=pcie.0,id=hidroot,bus_nr=8",
             "-device","pcie-root-port,id=hidport,bus=hidroot,chassis=1,mem-reserve=2M,bus-reserve=1,power_controller_present=off",
             "-device","pci-testdev,bus=pcie.0,id=inputbank,membar=2M,membar-backed=on",
             "-device","arm-smmuv3,id=hidsmmu,primary-bus=hidroot,stage=2",
             "-drive","if=none,id=internal6d,format=raw,file=internal.raw",
             "-device","virtio-blk-pci,bus=pcie.0,drive=internal6d",
             "-trace","smmuv3_cmdq_opcode","-trace","smmuv3_write_mmio","-trace","smmuv3_translate_success","-trace","smmuv3_translate_abort","-trace","usb_xhci_xfer_start","-trace","usb_xhci_slot_enable"]
        if data_volume is not None:
            # The 6F machine reserves explicit root slots. Existing profiles retain their topology.
            index=cmd.index("virtio-blk-pci,bus=pcie.0,drive=internal6d")
            cmd[index]+=",addr=9,id=canary6f"
            cmd.extend(data_volume.arm_args())
        if inherited:cmd.extend(["-device","qemu-xhci,id=input6d,bus=hidport"])
        proc=subprocess.Popen(cmd,cwd=wd,env=dict(os.environ,NOVA_ARCH="aarch64",NOVA_VCPUS="1",NOVA_ISO=str(iso)),
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=trace,bufsize=0)
        def stop():
            if proc.poll() is None:
                proc.terminate()
                try:proc.wait(5)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
        st.callback(stop)
        q=Monitor(proc)
        s=st.enter_context(connect(wd,"serial"));console=Console(s)
        io=st.enter_context(st.enter_context(connect(wd,"bus")).makefile("rwb",buffering=0))
        try:
            (reg,_),=windows(hmp(q,"info mtree -f"),"arm-smmuv3")
            require(q.call("qom-get",path="/machine/peripheral/hidsmmu",property="primary-bus").endswith("/hidroot"),"SMMU owner")
            observer=TestBus();observer.io=io
            require(observer.u32(reg+0x20)==observer.u32(reg+0x24)==0,"unowned SMMU at reset")
            # Disabled translations default to bypass. Disable bypass on the
            # keyboard's exclusive root before the very first vCPU instruction.
            observer.dword(reg+0x44,(observer.u32(reg+0x44)|1<<20|1<<31))
            require(observer.u32(reg+0x44)&((1<<31)|(1<<20))==1<<20,"GBPA abort acknowledgement")
            mark=(wd/"trace").stat().st_size
            q.call("cont");console.until(token,timeout=90);q.call("stop")
            baseline=q.disk()
            history=(wd/"trace").read_bytes()[mark:]
            if inherited:
                faults=history.count(b"smmuv3_translate_abort")
                require(faults>0 and not any(t in history for t in (b"smmuv3_write_mmio",b"smmuv3_translate_success",
                    b"usb_xhci_xfer_start",b"usb_xhci_slot_enable")),"ambiguous firmware history")
                yield {"case":"inherited-denied","blocked_firmware_dma":faults,"lease":False,
                       "internal_before":baseline,"internal_after":q.disk()}
                return
            require(not any(t in history for t in (b"smmuv3_write_mmio",b"smmuv3_translate_success",
                b"smmuv3_translate_abort",b"usb_xhci_xfer_start",b"usb_xhci_slot_enable")),
                "firmware changed protection or requested a transfer")
            from sonde import devices
            nodes=list(devices(q.call("query-pci")))
            port,=[p for p in nodes if p["qdev_id"]=="hidport"]
            require(not port["pci_bridge"].get("devices") and not any(p["qdev_id"]=="input6d" for p in nodes),
                    "reserved empty PCI root port")
            q.call("device_add",driver="qemu-xhci",id="input6d",bus="hidport")
            d=ArmDomain(q,io,history)
            q.call("device_add",driver="usb-kbd",id="keyboard",bus="input6d.0",port="1")
            q.call("cont")
            hc=Controller(d)
            yield q,d,hc,console,wd,baseline
            require(q.disk()==baseline and disk.read_bytes()==bytes(1<<20),"internal medium changed")
        except Exception:
            print((wd/"trace").read_bytes()[-500:].decode(errors="replace"))
            raise


def qualify(folder,fr):
    import time
    layout="fr" if fr else "us"
    iso=(folder/("aarch64-input-hid-"+layout+".iso")).resolve()
    with machine(folder,iso) as (q,d,hc,c,wd,before):
        record(c.s,bytes([1,1,0,0,0,hc.interface])+hc.config)
        readings=d.verify()
        times=[]
        for i in range(24):
            for down in (True,False):
                pos=len(c.log)
                start=time.perf_counter_ns()
                hc.post(hc.lease,hc.interface,hc.endpoint,8)
                q.key("a",down)
                raw=hc.complete(hc.lease)
                require(raw==(bytes([0,0,4,0,0,0,0,0]) if down else bytes(8)),"HID report")
                record(c.s,bytes([2,1,0,0,0])+raw)
                if down:
                    char="q" if fr else "a"
                    c.until(char.encode(),pos)
                    times.append((time.perf_counter_ns()-start)/1000)
                    if i==0:screen=pixels(q,wd,char)
        retired=hc.revoke()
        record(c.s,bytes([3,1,0,0,0]));record(c.s,bytes([4]))
        c.until(b"INPUT6D terminal Ok(())")
        trace=(wd/"trace").read_text()
        require(trace.count("SMMU_CMD_SYNC")>=2,"independent command trace")
        return dict(layout=layout,architecture="aarch64",controller="qemu-xhci",mediator="supervisor",
                    admission=d.admission,table=readings,retirement=retired,streamid=d.rid,endpoint=hc.endpoint,
                    internal_before=before,internal_after=q.disk(),pixels=screen,latency_us=times,
                    serial=c.log[c.log.index(b"INPUT6D pages"):].decode(errors="replace"))


def window(folder, elf, layout, display, witness=False):
    """Keep input in the emulated screen. Host Enter requests bounded retirement."""
    import select
    import sys
    import time
    name=f"aarch64-input-usb-{layout}.iso"
    with machine(folder,folder/name,token=b"INPUT6D native request",display=display) as (q,d,hc,c,wd,before):
        q.call("stop")
        box=Handoff(q,d,elf)
        box.grant(hc,"nominal")
        q.call("cont")
        c.until(b"INPUT6D READY")
        box.await_state(3)
        screen=None
        if witness:
            pos=len(c.log)
            q.key("a",True)
            char="q" if layout=="fr" else "a"
            c.until(char.encode(),pos)
            screen=pixels(q,wd,char)
            q.key("a",False)
        else:
            print("Saisie dans la fenêtre QEMU. Relâcher les touches puis appuyer sur Entrée dans ce terminal pour fermer le bail.",flush=True)
            # Do not echo or record typed text. Only the focused guest sees it.
            while True:
                if box.get(0)!=3:
                    raise RuntimeError("bail interrompu, ressources en quarantaine")
                ready,_,_=select.select([sys.stdin,c.s],[],[],1)
                if c.s in ready and not c.s.recv(4096):
                    raise EOFError("arrêt du diagnostic")
                if sys.stdin in ready:
                    sys.stdin.readline()
                    break
        # A modifier does not add text. Its release completes an outstanding IN.
        count=box.get(41)
        q.key("shift",True)
        end=time.monotonic()+2
        while box.get(41)<=count and time.monotonic()<end:
            time.sleep(.005)
        require(box.get(41)>count,"modifier completion missing; quarantine")
        time.sleep(.03)
        q.call("stop")
        before_withdraw=box.get(41)
        box.set(0,4)
        q.call("cont")
        q.key("shift",False)
        box.await_state(5)
        require(box.get(41) in (before_withdraw,before_withdraw+1),"retirement boundary")
        hc.events=box.get(40)
        require((d.u64(hc.ir+24)&~15)==hc.io("event")+16*(hc.events%256),"event consumer")
        receipt=hc.revoke()
        box.set(42,receipt["consumer"])
        box.set(0,6)
        c.until(b"INPUT6D terminal Ok(())")
        box.await_state(8)
        from observer import validate
        return {"case":"window-scripted" if witness else "window","layout":layout,
                "pixels":screen,"retirement":receipt,"observer":validate((wd/"trace").read_text(),d,True),
                "internal_before":before,"internal_after":q.disk()}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("worktrees","tmp","result"):p.add_argument(arg,type=Path)
    p.add_argument("--elf",type=Path,required=True)
    p.add_argument("--samples",type=int,default=16)
    p.add_argument("--case",action="append")
    p.add_argument("--window",choices=["fr","us"])
    p.add_argument("--witness",action="store_true",help="scripted headless window-path test")
    a=p.parse_args()
    with qualification(a.worktrees,{}):
        if a.window:
            row=window(a.tmp,a.elf,a.window,"none" if a.witness else "cocoa",a.witness)
            a.result.write_text(json.dumps([row],indent=2)+"\n")
            print("Bail retiré, invalidation confirmée.",flush=True)
            raise SystemExit(0)
        import resource, time
        out=[]
        for case in a.case or ["inherited","relay-fr","relay-us","fr","us","novalogs","epoch","endpoint","foreign-interface","mapping","isolation-lost","wrong-wait","stalled","reconnect"]:
            cpu=resource.getrusage(resource.RUSAGE_CHILDREN)
            t0=time.monotonic()
            fr=case!="us"
            if case=="inherited":
                with machine(a.tmp,(a.tmp/"aarch64-input-hid-us.iso").resolve(),inherited=True) as refused:
                    row=refused
            elif case.startswith("relay-"):
                row=qualify(a.tmp,case.endswith("fr"))
            else:
                iso=a.tmp/("aarch64-input-usb-"+("fr" if fr else "us")+".iso")
                with machine(a.tmp,iso,token=b"INPUT6D native request") as (q,d,hc,c,wd,baseline):
                    q.call("stop")
                    box=Handoff(q,d,a.elf)
                    row=exercise(a,case,fr,q,d,c,wd,baseline,box,hc)
                    row["mediator"]="kernel"
                    trace=(wd/"trace").read_text()
                    row["smmu_sync_traced"]=trace.count("SMMU_CMD_SYNC")
                    row["dma_translations_traced"]=trace.count("smmuv3_translate_success")
                    if case in ("fr","us"):
                        require(row["smmu_sync_traced"]>=2 and row["dma_translations_traced"]>0,"independent SMMU trace")
            end=resource.getrusage(resource.RUSAGE_CHILDREN)
            row.update(case=case,architecture="aarch64",wall_s_including_boot=round(time.monotonic()-t0,5),
                emulator_and_helpers_cpu_s=round(end.ru_utime+end.ru_stime-cpu.ru_utime-cpu.ru_stime,5))
            out.append(row)
            a.result.write_text(json.dumps(out,indent=2)+"\n")
            print(case,"OK",flush=True)
