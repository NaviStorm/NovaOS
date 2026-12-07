"""Real guest P9/DMA path with synthetic HID reports on UART. No USB keyboard lease in this cell."""
from contextlib import ExitStack
import json
import os
import resource
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from volume import Grant, NOVA, Volume, digest, require, session_cli
from exercise import Commands
from guest import attach, Monitor, report
from coexist import qualification_for
from iommu import TestBus
from live import Console, connect

class Typist:
    def __init__(self,sock):
        self.sock=sock
    def text(self,text):
        for char in text:
            if char.isascii() and char.isalpha():
                mod,key=(2 if char.isupper() else 0),4+ord(char.lower())-ord("a")
            elif char.isdigit():
                mod,key=0,(39 if char=="0" else 29+int(char))
            else:
                mod,key={" ":(0,44),"/":(0,56),".":(0,55),"-":(0,45),"_":(2,45),
                      "=":(0,46),"$":(2,33),"?":(2,56),"!":(2,30),"|":(2,49),">":(2,55),
                      "\n":(0,40),"\t":(0,43)}[char]
            report(self.sock,1,mod,key)
            report(self.sock,1)

def trial(scratch,arch,vol,elf,reboot,case="nominal"):
    arm=arch=="aarch64"
    with tempfile.TemporaryDirectory(dir=scratch) as prefix,ExitStack() as st:
        wd=Path(prefix)
        canary=wd/"internal.raw"
        canary.write_bytes(bytes(1<<20))
        original=digest(canary)
        traces=st.enter_context((wd/"trace").open("w+b"))
        device=("virtio-blk-pci,id=canary6f,bus=pcie.0,addr=9" if arm else "ide-hd,id=canary6f,bus=ide.1")
        cmd=["sh",str(NOVA/"scripts/qemu.sh"),"-S","-display","none","-monitor","none","-qmp","stdio",
             "-qtest","unix:bus,server=on,wait=off","-qtest-log","/dev/null","-serial","unix:serial,server=on,wait=off",
             "-drive","if=none,id=internal6d,file=internal.raw,format=raw","-device",device+",drive=internal6d"]
        if arm:
            cmd.extend(vol.arm_args())
        else:
            cmd.extend(["-device","intel-iommu,id=dataunit,intremap=on,eim=on,aw-bits=48,caching-mode=on,device-iotlb=off",
                        *vol.drive(),"-device",vol.disk(False)])
            for event in ("vtd_inv_desc_cc_device","vtd_inv_desc_iotlb_domain","vtd_inv_desc_wait_sw","vtd_dmar_fault"):
                cmd.extend(["-trace",event])
        env=dict(os.environ,NOVA_ARCH=arch,NOVA_ISO=str(vol.media),NOVA_VCPUS="1")
        p=subprocess.Popen(cmd,cwd=wd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=traces,bufsize=0)
        def stop():
            if p.poll() is None:
                p.terminate()
                try:p.wait(5)
                except subprocess.TimeoutExpired:p.kill();p.wait()
        st.callback(stop)
        q=Monitor(p)
        sock=st.enter_context(connect(wd,"serial")); c=Console(sock)
        d=TestBus()
        d.io=st.enter_context(st.enter_context(connect(wd,"bus")).makefile("rwb",buffering=0))
        d.system_ram=(0x40000000,0x50000000) if arm else (0,256<<20)
        q.call("cont");c.until(b"NOVA6F demande volume",timeout=60);q.call("stop")
        ident=vol.verify_backend(q,wd)
        before=q.disk(); start=q.disk("data6f"); grant=Grant(q,d,elf)
        other=q.disk("other6f")
        grant.submit(vol,case);q.call("cont")
        if case not in ("nominal","large","separate-novalogs","manuals","stat-latency"):
            c.until(b"INPUT6D terminal Err(",timeout=30)
            c.until(b"\n",c.log.index(b"INPUT6D terminal Err("))
            require(grant.word(0)==7 and q.disk("data6f")==start and b"nsh> " not in c.log,
                    "storage refusal before data LBA")
            require(q.disk()==before and q.disk("other6f")==other and digest(canary)==original and digest(vol.other)==vol.other_hash,
                    "I/O to a protected witness")
            return dict(execution="functional-coexistence" if os.getenv("NOVA6F_EXTERNAL_VM_ROOT") else "exclusive",
                        kernel_sha256=digest(elf),boot_media_sha256=digest(Path(env["NOVA_ISO"])),case=case,arch=arch,sector=vol.sector,geometry=ident,storage_state=7,
                        counters=dict(data=start,internal=before,other=other),canaries_unchanged=True,
                        serial=bytes(c.log[c.log.index(b"NOVA6F demande volume"):]).decode())
        try:
            c.until(b"nsh> ",timeout=35)
            if not arm:
                from q35_domain import snapshot
                active_disk_domain=snapshot(q,d)
            attach(sock,1)
            typist=Typist(sock)
            commands=Commands(c,typist.text)
            io=commands.large(q,reboot) if case=="large" else []
            samples = commands.stat_latency() if case=="stat-latency" else []
            if case=="manuals":
                commands.manuals()
            elif not io and not samples:
                commands.workload(reboot)
            typist.text("exit\n")
            c.until(b"INPUT6D terminal Ok(())")
        except BaseException:
            print(bytes(c.log[-1200:]).decode(errors="replace"),flush=True)
            raise
        after=q.disk()
        require(after==before and digest(canary)==original and q.disk("other6f")==other and digest(vol.other)==vol.other_hash,"protected canary changed")
        require(b"retrait=Ok(())" in c.log and grant.word(0)==8,"retirement")
        retirement={} if arm else {"vtd_active":active_disk_domain,"vtd_retired":snapshot(q,d,active_disk_domain)}
        return {**retirement,"execution":"functional-coexistence" if os.getenv("NOVA6F_EXTERNAL_VM_ROOT") else "exclusive","kernel_sha256":digest(elf),"boot_media_sha256":digest(Path(env["NOVA_ISO"])),"source":"synthetic HID report over UART","arch":arch,"sector":vol.sector,
                "data_before":start,"data_after":q.disk("data6f"),"internal_before":before,"internal_after":after,
                "canary_sha256":original,"other_before":other,"other_after":q.disk("other6f"),"other_sha256":digest(vol.other),"geometry":ident,"commands":commands.samples,"large_io":io,"df_samples_ms":samples,
                "serial":bytes(c.log[c.log.index(b"NOVA6F demande volume"):]).decode(errors="replace")}

def collect():
    arch=sys.argv[1];sector=int(sys.argv[2])
    require(arch in ("aarch64","x86_64") and sector in (512,4096),"profile")
    worktrees=NOVA.parents[1]
    scratch=Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    require(scratch.parent==(worktrees/"tmp").resolve() and shutil.disk_usage(scratch).free>=30*(1<<30),"scratch/reserve")
    session_cli.HOST=scratch/"outils-hotes/aarch64-apple-darwin/release/novafs"
    target="x86_64-unknown-none" if arch=="x86_64" else "aarch64-unknown-none-softfloat"
    case=sys.argv[3] if len(sys.argv)==4 else "nominal"
    with qualification_for(worktrees,case), tempfile.TemporaryDirectory(dir=scratch) as tmp:
        vol=Volume(Path(tmp),sector,large=case=="large",novalogs_witness=case=="separate-novalogs")
        try:
            initial=vol.inspect()
            rows=[]
            vol.freeze_boot(scratch/"cargo"/target/"release/novaos",scratch/(arch+"-input-hid-nsh-6f-us.iso"))
            elf=vol.kernel
            if case in ("manuals","stat-latency"):
                row=trial(scratch,arch,vol,elf,False,case)
                row["offline"]=vol.inspect()
                return scratch/f"framed-{arch}-{case}-{sector}.json",row
            if case not in ("nominal","large","separate-novalogs"):
                require(case in ("foreign-serial","foreign-rid","geometry"),"unsupported negative cell")
                row=trial(scratch,arch,vol,elf,False,case)
                require(vol.inspect()==initial,"unadmitted volume was modified")
                return scratch/f"framed-{arch}-{case}-{sector}.json",row
            for reboot in (False,True):
                before=resource.getrusage(resource.RUSAGE_CHILDREN)
                row=trial(scratch,arch,vol,elf,reboot,case)
                if case=="large":
                    after=resource.getrusage(resource.RUSAGE_CHILDREN)
                    row["vm_and_observer_child_cpu_s"]=round(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,4)
                expected={"/binaire":session_cli.BINARY,"/texte":"café\n".encode(),"/trace":b"persistant\n"}
                if case=="large":
                    from vi_volumes import contents
                    expected={"/f4194304":contents(4<<20),"/copy":contents(4<<20)}
                row["offline"]=vol.inspect(expected)
                require(row["offline"]["fs"]==initial["fs"] and row["offline"]["lv"]==initial["lv"],"volume identity")
                rows.append(row)
        finally:vol.close()
        suffix="" if case=="nominal" else "-"+case
        return scratch/f"framed-{arch}{suffix}-{sector}.json",rows

if __name__=="__main__":
    path,rows=collect()
    path.write_text(json.dumps(rows,indent=2)+"\n")
