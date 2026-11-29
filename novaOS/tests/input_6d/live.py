"""One Q35 VM. Reuse the 5J PIO firmware and an exclusive NVDIMM, no normal RAM identity map."""
import argparse
from contextlib import ExitStack,contextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import resource
import select
import re
import struct
import socket
import subprocess
import sys
import tempfile
import time
from guest import NOVA,Monitor,qualification,record
from iommu import Domain,require
from xhci import Controller
sys.path.insert(0,str(NOVA/"boot/diagnostic-5n"))
from support import volume

FIRMWARE="1f767a982e7af4702235e957763ab052f29ae0bdf9f84ee08f03379ef82a70b7"
VARS="8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def image(path,elf,scenario):
    limine=NOVA/"third_party/limine/BOOTX64.EFI"
    require(sha(limine)+"  BOOTX64.EFI" in (limine.parent/"SHA256SUMS").read_text(),"Limine digest")
    config=f"timeout: 0\nserial: yes\n/NovaOS\n    protocol: limine\n    path: boot():/NOVAOS.ELF\n    cmdline: {scenario}\n".encode()
    entries=[(b"LIMINE~1CON","limine.conf",config),(b"NOVAOS  ELF",None,elf.read_bytes())]
    blocks,_=volume(0,"NOVAOS",limine.read_bytes(),fichiers_racine=entries)
    with path.open("xb") as f:
        f.truncate(34<<20)
        for lba,data in blocks.items():f.seek(lba*512);f.write(data)

def connect(wd,name):
    s=socket.socket(socket.AF_UNIX)
    old=os.getcwd()
    try:os.chdir(wd);s.connect(name)
    finally:os.chdir(old)
    return s

class Console:
    def __init__(self,s):self.s=s;self.log=bytearray()
    def until(self,token,start=0,timeout=45):
        end=time.monotonic()+timeout
        while token not in self.log[start:]:
            rem=end-time.monotonic()
            if rem<=0 or not select.select([self.s],[],[],rem)[0]:
                raise TimeoutError((token,bytes(self.log[-600:])))
            b=self.s.recv(4096)
            if not b:raise EOFError(bytes(self.log[-600:]))
            self.log+=b

@contextmanager
def machine(a,scenario):
    fw=a.base.resolve()/"ovmf5j-b/Build/OvmfX64/RELEASE_CLANGDWARF/FV/OVMF_CODE.fd"
    var=a.base.resolve()/"qualification5j/inactif.fd"
    require(sha(fw)==FIRMWARE and sha(var)==VARS,"5J firmware identity")
    with tempfile.TemporaryDirectory(dir=a.tmp) as folder,ExitStack() as st:
        wd=Path(folder)
        image(wd/"pio.fat",a.elf,scenario)
        (wd/"ramfb.cfg").write_bytes(bytes(28))
        (wd/"epoch.bin").write_bytes(b"NOVA5J-BOOT-EPOC"+secrets.token_bytes(16))
        (wd/"internal.raw").write_bytes(bytes(1<<20))
        (wd/"other.raw").write_bytes(bytes(1<<20))
        log=st.enter_context((wd/"trace").open("w+b"))
        exe=a.base.resolve()/"modele5j/build/qemu-system-x86_64"
        require(sha(exe)=="085ed32ca433172258c779258f435cb44388e5e6f64d9d8fd816c1fd4f27791e","5J PIO model")
        cmd=[str(exe),"-machine","q35,smm=on,nvdimm=on",
             "-cpu","max","-accel","tcg","-m","256M,slots=1,maxmem=512M","-smp","1",
             "-nodefaults","-nic","none","-no-reboot","-S","-display",getattr(a,"display","none"),"-device","VGA",
             "-object","memory-backend-ram,id=bank,size=2M","-device","nvdimm,id=hidbank,memdev=bank",
             "-device","intel-iommu,aw-bits=48,device-iotlb=off","-device","qemu-xhci,id=input6d",
             "-drive","if=none,id=internal6d,file=internal.raw,format=raw","-device","ide-hd,bus=ide.0,drive=internal6d",
             "-drive","if=none,id=other6d,file=other.raw,format=raw",
             "-global","fw_cfg_io.dma_enabled=off","-global","driver=cfi.pflash01,property=secure,value=on",
             "-drive",f"if=pflash,unit=0,readonly=on,format=raw,file={fw}",
             "-drive",f"if=pflash,unit=1,snapshot=on,format=raw,file={var}",
             "-fw_cfg","name=etc/ramfb,file=ramfb.cfg","-fw_cfg","name=opt/novaos/boot.fat,file=pio.fat","-fw_cfg","name=opt/novaos/epoch,file=epoch.bin",
             "-debugcon","file:efi.log","-global","isa-debugcon.iobase=0xe9",
             "-qmp","stdio","-qtest","unix:bus,server=on,wait=off","-qtest-log","/dev/null",
             "-serial","unix:serial,server=on,wait=off","-monitor","none",
             "-trace","vtd_dmar_translate","-trace","vtd_inv_desc_cc_device","-trace","vtd_inv_desc_iotlb_domain","-trace","vtd_inv_desc_wait_sw","-trace","usb_xhci_slot_disable","-trace","vtd_reg_write","-trace","usb_xhci_xfer_start","-trace","usb_xhci_slot_enable","-trace","vtd_dmar_fault","-trace","usb_xhci_xfer_success","-trace","ide_bus_exec_cmd"]
        if getattr(a,"domain_type",None) is not None:
            idx=cmd.index("intel-iommu,aw-bits=48,device-iotlb=off")
            cmd[idx]+=",intremap=on,eim=on"
            for event in ("vtd_inv_desc","vtd_inv_desc_iec","vtd_inv_desc_cc_global","vtd_inv_desc_cc_domain",
                          "vtd_inv_desc_iotlb_global","vtd_iotlb_page_update","vtd_iotlb_page_hit","vtd_ir_irte_get","vtd_ir_remap","usb_xhci_irq_msix"):
                cmd.extend(["-trace",event])
        if getattr(a,"data_volume",None) is not None:
            cmd.extend([*a.data_volume.drive(),"-device",a.data_volume.disk(False)])
        if getattr(a,"observe_video",False) or getattr(a,"in_service",False):
            cmd+=["-gdb","unix:observateur.sock,server=on,wait=off"]
        p=subprocess.Popen(cmd,cwd=wd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,bufsize=0)
        def stop():
            if p.poll() is None:
                p.terminate()
                try:p.wait(5)
                except subprocess.TimeoutExpired:p.kill();p.wait()
        st.callback(stop)
        try:
            q=Monitor(p)
            md,=q.call("query-memory-devices")
            reserve=md["data"]["addr"]
            require(md["type"]=="nvdimm" and md["data"]["id"]=="hidbank" and reserve>=1<<32 and md["data"]["size"]==2<<20,"bank ownership")
            io=st.enter_context(st.enter_context(connect(wd,"bus")).makefile("rwb",buffering=0))
            console=Console(st.enter_context(connect(wd,"serial")))
            d=getattr(a,"domain_type",Domain)(q,io,reserve)
            if getattr(a,"domain_type",None) is not None:
                d.reset_io={k:q.disk(k) for k in ("internal6d","other6f","other6d","data6f")}
            start_trace=(wd/"trace").stat().st_size
            if getattr(a,"domain_type",None) is not None:d.guest_trace_start=start_trace
            if getattr(a,"observe_video",False):
                a.surface=limine_surface(q,wd,a.elf,st)
            q.call("cont");console.until(b"INPUT6D native request" if scenario.startswith("input-usb") else b"INPUT6D READY")
            q.call("stop");d.verify()
            history=(wd/"trace").read_bytes()[start_trace:]
            require(not any(mark in history for mark in (b"vtd_reg_write",b"vtd_dmar_translate",b"vtd_dmar_fault",
                b"usb_xhci_slot_enable",b"usb_xhci_xfer_start",b"usb_xhci_xfer_success")), "unattributed DMA or firmware VT-d write")
            require(not q.call("human-monitor-command",**{"command-line":"info usb"}).strip(),"firmware USB owner")
            d.enable({"empty_from_reset":True,"empty_usb_bus":True,"no_firmware_transfers":True})
            other_before=q.disk("other6d")
            yield q,d,console,wd
            require(q.disk("other6d")==other_before==[0,0,0,0] and
                    sha(wd/"other.raw")==hashlib.sha256(bytes(1<<20)).hexdigest(),"other medium I/O")
        except Exception:
            if "q" in locals() and p.poll() is None:
                q.call("stop")
                print(q.call("human-monitor-command",**{"command-line":"info registers"})[:720],file=sys.stderr)
            log.seek(0)
            print(log.read()[-500:],file=sys.stderr)
            if (wd/"efi.log").exists():print((wd/"efi.log").read_bytes()[-700:],file=sys.stderr)
            raise

def cell(a):
    with machine(a,"input-hid-fr") as (q,d,c,wd):
        counters=q.disk()
        q.call("device_add",driver="usb-kbd",id="keyboard",bus="input6d.0",port="1")
        q.call("cont")
        hc=Controller(d)
        record(c.s,bytes([1,1,0,0,0,hc.interface])+hc.config)
        for down in (True,False):
            hc.post(hc.lease,hc.interface,hc.endpoint,8)
            q.key("a",down)
            record(c.s,bytes([2,1,0,0,0])+hc.complete(hc.lease))
        c.until(b"q",c.log.index(b"INPUT6D READY"))
        retire=hc.revoke()
        record(c.s,b"\x03\x01\x00\x00\x00");record(c.s,b"\x04")
        c.until(b"INPUT6D terminal Ok(())")
        require(q.disk()==counters and sha(wd/"internal.raw")==hashlib.sha256(bytes(1<<20)).hexdigest(),"internal disk")
        return dict(retrait=retire,internal=counters,serial=c.log[c.log.index(b"INPUT6D pages"):].decode(errors="replace"))

class Handoff:
    def __init__(self,q,d,elf):
        symbols=subprocess.check_output(["llvm-nm","--defined-only","-S",elf],text=True)
        matches=[line.split() for line in symbols.splitlines() if line.endswith(" NOVA6D_HID_HANDOFF")]
        require(len(matches)==1 and int(matches[0][1],16)>=512,"private mailbox in exact ELF")
        va=int(matches[0][0],16)
        r=q.call("human-monitor-command",**{"command-line":f"gva2gpa {va:#x}"}).strip()
        require(re.fullmatch(r"(?:gpa: )?0x[0-9a-fA-F]+",r),"private mailbox translation")
        self.pa=int(r.split()[-1],16)
        lo, hi = getattr(d,"system_ram",(0,256<<20))
        require(lo<=self.pa and self.pa!=0 and self.pa+4096<=hi and self.pa%4096==0 and
                (self.pa+4096<=d.root or self.pa>=d.root+(2<<20)),"mailbox outside DMA grant")
        self.d=d
        self.epoch=(self.get(1),self.get(2))
        require(self.get(0)==1 and any(self.epoch),"fresh boot request")
    def get(self,word):return self.d.u64(self.pa+8*word)
    def set(self,word,value):self.d.qword(self.pa+8*word,value)
    def grant(self,hc,case):
        fields={3:1,4:self.epoch[0],5:self.epoch[1],6:self.d.root,7:self.d.reg,8:self.d.bar,
          9:self.d.rid,10:hc.port,11:hc.slot,12:hc.dci,13:hc.events,14:0,
          15:hc.endpoint,16:hc.interface,17:len(hc.config),34:int.from_bytes(b"N6DHID01","little"),35:getattr(self.d,"kind",1),36:getattr(self.d,"ecam",0)}
        if case=="novalogs":
            # A genuine, publicly archived storage receipt has a distinct domain.
            # Keep the rest of this HID grant valid, so only its type causes refusal.
            import zipfile
            with zipfile.ZipFile(NOVA/"docs/validation/live-noyau-6c/qualification-native.zip") as z:
                receipt=z.read("cpu-1/recu6c.bin")
            require(len(receipt)==840 and receipt.startswith(b"NovaOS/QEMU/xHCI"),"6C witness")
            fields[34]=int.from_bytes(receipt[:8],"little")
        if case=="epoch":fields[4]^=1
        if case=="endpoint":fields[15]^=0x80
        if case=="foreign-interface":fields[16]^=1
        for k,v in fields.items():self.set(k,v)
        self.d.write(self.pa+18*8,hc.config)
        self.set(0,2)
    def await_state(self,num,seconds=5):
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            if self.get(0)==num:return
            time.sleep(.004)
        raise TimeoutError(("mailbox state",num,self.get(0),self.get(40),self.get(41)))

def native(a,case="nominal",fr=True):
    a.observe_video=case=="video"
    with machine(a,"input-usb-fr" if fr else "input-usb-us") as (q,d,c,wd):
        baseline=q.disk()
        box=Handoff(q,d,a.elf)
        q.call("device_add",driver="usb-kbd",id="keyboard",bus="input6d.0",port="1")
        q.call("cont")
        if case=="ambiguous":
            q.call("device_add",driver="usb-storage",id="unrelated",bus="input6d.0",port="2",drive="other6d")
            try:Controller(d)
            except ValueError as e:require(str(e)=="unique connected root port","unexpected admission refusal")
            else:raise AssertionError("ambiguous USB bus admitted")
            require(d.u32(d.bar+(d.u32(d.bar)&255)+4)&1,"controller halted before any USB submission")
            d.withdraw()
            box.set(0,7)
            c.until(b"INPUT6D terminal Err(")
            require(box.get(41)==0 and q.disk()==baseline,"unexpected operation after refusal")
            return dict(case=case,submissions=0,other=q.disk("other6d"),internal_before=baseline,internal_after=q.disk())
        hc=Controller(d)
        return exercise(a,case,fr,q,d,c,wd,baseline,box,hc)

def limine_surface(q,wd,elf,stack):
    from demarrage import Debug, directory
    symbols=subprocess.check_output(["llvm-nm","--defined-only",elf],text=True).splitlines()
    def symbol(suffix):
        matches=[int(line.split()[0],16) for line in symbols if line.endswith(suffix)]
        require(len(matches)==1,"ambiguous kernel symbol")
        return matches[0]
    with directory(wd):
        dbg=Debug()
    stack.callback(dbg.sock.close)
    entry=symbol(" nova_start")
    dbg.watch(entry)
    dbg.resume()
    require(dbg.pc()==entry,"Limine handoff observation")
    dbg.remove(entry)
    def read(address,n):
        result=bytes.fromhex(dbg.command(f"m{address:x},{n:x}"))
        require(len(result)==n,"short memory read")
        return result
    def word(address):
        return int.from_bytes(read(address,8),"little")
    response=word(symbol("boot11FRAMEBUFFER")+40)
    if not response or not word(response+8):
        return None
    fb=word(word(response+16))
    address,w,h,pitch=struct.unpack("<4Q",read(fb,32))
    bpp,model,rs,red,gs,green,bs,blue=struct.unpack("<H7B",read(fb+32,9))
    require(bpp==32 and model==1 and rs==gs==bs==8 and
            len({red,green,blue})==3 and all(s in (0,8,16,24) for s in (red,green,blue)) and
            32<=w<=8192 and 52<=h<=8192 and 4*w<=pitch<=32768,"Limine RGB geometry")
    offset=word(word(symbol("boot4HHDM")+40)+8)
    physical=address-offset
    translated=q.call("human-monitor-command",**{"command-line":f"gva2gpa {address:#x}"}).strip()
    require(int(translated.split()[-1],16)==physical and physical>=0,"framebuffer translation")
    return physical,w,h,pitch,(red,green,blue)

def q35_gop_pixels(q,wd,surface,char):
    from guest import verify_ppm
    q.call("stop")
    try:
        q.call("screendump",filename="keyboard-vga.ppm")
        try:
            vga=verify_ppm(wd/"keyboard-vga.ppm",char)
        except ValueError:
            vga=None
        if surface is None:
            require(vga is None,"unexpected scanout when Limine provided no surface")
            return {"source":"nova_start","limine_surface":False,"vga_matches":False,"verified_pixels":0}
        physical,w,h,pitch,shifts=surface
        require(pitch*h<=64<<20,"bounded framebuffer snapshot")
        q.call("pmemsave",val=physical,size=pitch*h,filename="keyboard-gop.bin")
        raw=(wd/"keyboard-gop.bin").read_bytes()
        require(len(raw)==pitch*h,"short GOP capture")
        rgb=bytearray(3*w*h)
        for y in range(h):
            line=raw[y*pitch:y*pitch+4*w]
            for dest,shift in enumerate(shifts):
                rgb[3*y*w+dest:3*(y+1)*w:3]=line[shift//8::4]
        path=wd/"keyboard-gop.ppm"
        path.write_bytes(f"P6\n{w} {h}\n255\n".encode()+rgb)
        result=verify_ppm(path,char)
        result.update(source="Limine framebuffer observed at nova_start, QMP readback",limine_surface=True,vga_matches=vga is not None)
        return result
    finally:
        q.call("cont")

def emulator_cpu_seconds(q):
    # macOS ps accumulates CPU across all emulator threads (hundredths of a second).
    raw=subprocess.check_output(["ps","-p",str(q.proc.pid),"-o","time="],text=True).strip()
    value=0.0
    for part in raw.split(":"):
        value=value*60+float(part)
    return value

def exercise(a,case,fr,q,d,c,wd,baseline,box,hc):
    arm=getattr(d,"kind",1)==2
    leaf=d.root+(2 if arm else 5)*4096
    mappings=d.verify()
    q.call("stop")
    if case=="mapping":
        # Tighten permissions before any hardware request. No other domain is changed.
        d.qword(leaf+10*8,0)
    box.grant(hc,case)
    q.call("cont")
    if case in ("novalogs","epoch","endpoint","foreign-interface","mapping"):
        c.until(b"INPUT6D terminal Err(")
        require(box.get(0)==7 and box.get(41)==0,"refusal before guest doorbell")
        require(q.disk()==baseline,"internal I/O during refusal")
        return dict(case=case,quarantined=True,submissions=0,internal_before=baseline,internal_after=q.disk())
    c.until(b"INPUT6D READY")
    box.await_state(3)
    times=[]
    performance={}
    screen=None
    if case=="escape":
        q.key("esc",True)
        c.until(b"INPUT6D terminal Err(")
        box.await_state(7)
        require(q.disk()==baseline,"internal I/O on early exit")
        return dict(case=case,quarantined=True,internal_before=baseline,internal_after=q.disk())
    if case=="isolation-lost":
        q.call("stop")
        # Revoke one permission, never widen it. No key is generated after loss.
        d.qword(leaf+8*8,0)
        q.call("cont")
        c.until(b"INPUT6D terminal Err(",timeout=12)
        box.await_state(7)
        require(q.disk()==baseline,"storage I/O after isolation loss")
        return dict(case=case,quarantined=True,internal_before=baseline,internal_after=q.disk())
    if case in ("unplug","reconnect"):
        q.key("a",True)
        c.until(b"q",c.log.index(b"INPUT6D READY"))
        q.call("device_del",id="keyboard")
        c.until(b"INPUT6D terminal Err(",timeout=12)
        box.await_state(7)
        count=box.get(41)
        if case=="reconnect":
            q.call("device_add",driver="usb-kbd",id="other",bus="input6d.0",port="1")
            q.key("b",True)
            require(box.get(0)==7 and box.get(41)==count,"consumed grant after reconnect")
        require(q.disk()==baseline,"storage during removal")
        return dict(case=case,quarantined=True,completed_before_disconnect=count,
            internal_before=baseline,internal_after=q.disk())
    def completed(target):
        end=time.monotonic()+4
        seen=box.get(41)
        while seen<target and time.monotonic()<end:
            time.sleep(.001)
            seen=box.get(41)
        require(seen>=target if case=="interactive" else seen==target,
                f"completed reports {seen} expected {target}, state {box.get(0)}")
        return seen
    if case=="interactive":
        print("Touches QEMU (a, shift+q, alt_r+e, ret). :fin ferme le bail.",flush=True)
        transitions=0
        allowed=set("abcdefghijklmnopqrstuvwxyz0123456789") | {
            "shift","shift_r","ctrl","ctrl_r","alt","alt_r","spc","ret","backspace","tab",
            "minus","equal","bracket_left","bracket_right","semicolon","apostrophe","comma","dot","slash"}
        for line in sys.stdin:
            value=line.strip()
            if value==":fin":break
            keys=value.split("+")
            if not all(k in allowed for k in keys) or len(set(keys))!=len(keys):
                print("Touche inconnue",file=sys.stderr);continue
            for down,sequence in ((True,keys),(False,reversed(keys))):
                for key in sequence:
                    count=box.get(41)
                    q.key(key,down)
                    completed(count+1)
                    transitions+=1
            # Output is confined to the foreground terminal. Never retain user text.
            while select.select([c.s],[],[],.012)[0]:
                output=c.s.recv(4096)
                if not output:raise EOFError("guest terminal")
                sys.stdout.buffer.write(output);sys.stdout.buffer.flush()
    else:
        measure_cpu=getattr(a,"benchmark",False)
        if measure_cpu:
            cpu_start=emulator_cpu_seconds(q)
            wall_start=time.monotonic()
        for i in range(a.samples):
            pos=len(c.log)
            start=time.perf_counter_ns()
            q.key("a",True)
            c.until(b"q" if fr else b"a",pos)
            times.append((time.perf_counter_ns()-start)/1000)
            if i==0 and not measure_cpu and (arm or case=="video"):
                from guest import pixels
                char="q" if fr else "a"
                screen=pixels(q,wd,char) if arm else q35_gop_pixels(q,wd,a.surface,char)
            completed(2*i+1)
            q.key("a",False)
            completed(2*i+2)
        transitions=2*a.samples
        if measure_cpu:
            performance={"cpu_s":round(emulator_cpu_seconds(q)-cpu_start,4),
                         "wall_s":round(time.monotonic()-wall_start,5)}
    # Hold Shift while requesting withdrawal; its release can complete a pending IN.
    target=box.get(41)+1 if case=="interactive" else transitions+1
    q.key("shift",True)
    completed(target)
    time.sleep(.03)
    # Snapshot the counter at withdrawal. Reports arriving between a key and the
    # request still belong to the live lease. At most one IN can be outstanding.
    q.call("stop")
    wanted=box.get(41)
    box.set(0,4)
    q.call("cont")
    if case!="stalled":q.key("shift",False)
    if case=="stalled":
        c.until(b"INPUT6D terminal Err(",timeout=12)
        box.await_state(7)
        require(q.disk()==baseline,"storage during quarantine")
        return dict(case=case,quarantined=True,internal_before=baseline,internal_after=q.disk())
    box.await_state(5)
    require(box.get(41) in (wanted,wanted+1),f"retirement boundary: {wanted} -> {box.get(41)}")
    hc.events=box.get(40)
    require((d.u64(hc.ir+24)&~15)==hc.io("event")+16*(hc.events%256),"guest event consumer")
    retired=hc.revoke()
    cookie=retired["consumer"] if arm else d.u32(d.root+7*4096)
    box.set(42,cookie if case!="wrong-wait" else cookie^1);box.set(0,6)
    if case=="wrong-wait":
        c.until(b"INPUT6D terminal Err(")
        box.await_state(7)
        require(q.disk()==baseline,"storage during receipt mismatch")
        return dict(case=case,quarantined=True,hardware_completion=retired.get("sync_consumed") if arm else retired["wait_matched"],
                    guest_refused_cookie=True,internal_before=baseline,internal_after=q.disk())
    c.until(b"INPUT6D terminal Ok(())")
    box.await_state(8)
    final=q.disk()
    require(final==baseline and sha(wd/"internal.raw")==hashlib.sha256(bytes(1<<20)).hexdigest(),"storage change")
    from observer import validate
    trace=(wd/"trace").read_text()
    observation=validate(trace,d,arm)
    trace_out=getattr(a,"trace_out",None)
    if trace_out is not None:
        from observer import preserve
        preserve(trace_out,trace,d,arm)
    if not arm:
        for event in ["vtd_inv_desc_cc_device","vtd_inv_desc_iotlb_domain","vtd_inv_desc_wait_sw","usb_xhci_slot_disable"]:
            require(event in trace,"missing observed "+event)
        observation["other_medium"]=q.disk("other6d")
    if case=="interactive":
        return dict(case=case,observer=observation,completed_at_withdraw=wanted,completed_at_drain=box.get(41),transitions=transitions,retrait=retired,internal_before=baseline,internal_after=final)
    return dict(case=case,observer=observation,completed_at_withdraw=wanted,completed_at_drain=box.get(41),layout="fr" if fr else "us",submissions=box.get(41),retrait=retired,
        admission=d.admission,endpoint=hc.endpoint,interface=hc.interface,slot=hc.slot,port=hc.port,rid=d.rid,descriptor=hc.config.hex(),
        internal_before=baseline,internal_after=final,table=mappings,latency_us=times,pixels=screen,measurement=performance,
        serial=c.log[c.log.index(b"INPUT6D pages"):].decode(errors="replace"))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for v in ("worktrees","tmp","base","elf","result"):p.add_argument(v,type=Path)
    p.add_argument("--case",choices=["relay","nominal","us","video","stalled","novalogs","epoch","endpoint","mapping","unplug","reconnect","ambiguous","foreign-interface","isolation-lost","wrong-wait","escape","interactive"],action="append")
    p.add_argument("--layout",choices=("fr","us"),default="fr",help="interactive only")
    p.add_argument("--samples",type=int,default=16)
    a=p.parse_args()
    with qualification(a.worktrees,{}):
        out=[]
        for case in a.case or ["nominal","us","novalogs","epoch","endpoint","mapping","stalled","unplug","reconnect","ambiguous","foreign-interface","isolation-lost","wrong-wait","escape"]:
            cpu=resource.getrusage(resource.RUSAGE_CHILDREN)
            started=time.monotonic()
            out.append(cell(a) if case=="relay" else native(a,case,a.layout=="fr" if case=="interactive" else case!="us"))
            end=resource.getrusage(resource.RUSAGE_CHILDREN)
            out[-1]["emulator_and_helpers_cpu_s"]=round(end.ru_utime+end.ru_stime-cpu.ru_utime-cpu.ru_stime,5)
            out[-1]["wall_s_including_boot"]=round(time.monotonic()-started,5)
            a.result.write_text(json.dumps(out,indent=2)+"\n")
            print(case,"OK",flush=True)
    a.result.write_text(json.dumps(out,indent=2)+"\n")
