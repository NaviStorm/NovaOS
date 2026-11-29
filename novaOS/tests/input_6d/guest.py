"""QEMU keyboard tests. The serial HID source is a report fixture, distinct from QMP keys."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import select
import socket
import statistics
import subprocess
import sys
import tempfile
import time

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "tests/ethernet_v1"))
from port_qemu import qualification


class Monitor:
    def __init__(self, proc):
        self.proc = proc
        self.read()
        self.call("qmp_capabilities")

    def read(self):
        if not select.select([self.proc.stdout], [], [], 10)[0]:
            raise TimeoutError("QMP")
        line = self.proc.stdout.readline()
        if not line:
            raise EOFError("QMP")
        return json.loads(line)

    def call(self, name, **args):
        self.proc.stdin.write((json.dumps({"execute": name, "arguments": args})+"\n").encode())
        self.proc.stdin.flush()
        while True:
            reply = self.read()
            if "return" in reply:
                return reply["return"]
            if "error" in reply:
                raise RuntimeError(reply["error"])

    def key(self, key, down):
        self.call("input-send-event", events=[{"type":"key","data":{
            "down":down,"key":{"type":"qcode","data":key}}}])

    def disk(self, device="internal6d"):
        item, = [b["stats"] for b in self.call("query-blockstats") if b.get("device")==device]
        return [item[k] for k in ("rd_operations","wr_operations","flush_operations","unmap_operations")]


CONFIG = bytes.fromhex("09 02 22 00 01 01 00 80 32 09 04 00 00 01 03 01 01 00 09 21 11 01 00 01 22 3f 00 07 05 81 03 08 00 0a")

def record(sock, data):
    sock.sendall(bytes([len(data)])+data)

def report(sock, generation, mods=0, usage=0):
    record(sock, bytes([2])+generation.to_bytes(4,"little")+bytes([mods,0,usage,0,0,0,0,0]))

def attach(sock, generation):
    record(sock, bytes([1])+generation.to_bytes(4,"little")+bytes([0])+CONFIG)

def pixels(q, wd, char):
    # RAMFB and VGA refresh their host surfaces asynchronously from serial output.
    # Observe until the actual expected cell appears; the deadline never passes a mismatch.
    end=time.monotonic()+0.4
    while True:
        try:return pixel_sample(q,wd,char)
        except ValueError:
            if time.monotonic()>=end:raise
            time.sleep(.012)

def pixel_sample(q, wd, char):
    """Read the display device independently of the guest serial and IPC outputs."""
    name="clavier.ppm"
    q.call("screendump", filename=name)
    return verify_ppm(wd/name,char)


def verify_ppm(path,char):
    with path.open("rb") as f:
        if f.readline().strip()!=b"P6":raise ValueError("PPM")
        width,height=map(int,f.readline().split())
        if f.readline().strip()!=b"255" or width<32 or height<52:raise ValueError("display geometry")
        data=f.read()
    if len(data)!=width*height*3:raise ValueError("short display")
    patterns={"a":bytes.fromhex("00001e303e336e00"),"q":bytes.fromhex("00006e33333e3078")}
    cell=bytearray()
    for y in range(16):
        for x in range(16):
            off=3*((36+y)*width+16+x)
            rgb=data[off:off+3]
            expected=(232,241,251) if patterns[char][y//2]&(1<<(x//2)) else (16,24,39)
            if rgb!=bytes(expected):raise ValueError(("display glyph",char,x,y,rgb.hex(),width,height))
            cell+=rgb
    return {"glyph":char,"width":width,"height":height,"verified_pixels":256,
            "cell_sha256":hashlib.sha256(cell).hexdigest()}

def cell(args, arch, case, output):
    ps2 = case.startswith("ps2")
    fr = case.endswith("fr")
    profile = "input-"+("ps2" if ps2 else "hid")+("-fr" if fr else "-us")
    iso = (args.images / (arch+"-"+profile+".iso")).resolve(strict=True)
    env = dict(os.environ,NOVA_ARCH=arch,NOVA_ISO=str(iso),NOVA_VCPUS=str(args.vcpus))
    with tempfile.TemporaryDirectory(dir=args.images) as d, contextlib.ExitStack() as stack:
        wd=Path(d)
        disk=wd/"interne.raw"
        disk.write_bytes(bytes(1024*1024))
        sha=lambda: hashlib.sha256(disk.read_bytes()).hexdigest()
        before=sha()
        capture=bytearray()
        stderr=stack.enter_context((wd/"qemu.err").open("w+b"))
        cmd=["sh",str(NOVA/"scripts/qemu.sh"),"-display","none","-monitor","none","-S",
             "-qmp","stdio","-serial","unix:serial,server=on,wait=off",
             "-drive","if=none,file=interne.raw,format=raw,id=internal6d",
             "-device",("ide-hd,bus=ide.1" if arch=="x86_64" else "virtio-blk-pci")+",drive=internal6d"]
        usage=resource.getrusage(resource.RUSAGE_CHILDREN)
        proc=subprocess.Popen(cmd,cwd=wd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr,bufsize=0)
        def stop():
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(5)
                except subprocess.TimeoutExpired: proc.kill();proc.wait()
        stack.callback(stop)
        def until(token, start=0, seconds=20):
            end=time.monotonic()+seconds
            while token not in capture[start:]:
                rem=end-time.monotonic()
                if rem<=0 or not select.select([s],[],[],rem)[0]:
                    raise TimeoutError((token,bytes(capture[-700:])))
                data=s.recv(65536)
                if not data: raise EOFError(bytes(capture[-700:]))
                capture.extend(data)
        try:
            q=Monitor(proc)
            s=stack.enter_context(socket.socket(socket.AF_UNIX))
            # macOS limits sockaddr_un. The QEMU end also opens the relative name.
            fromdir=os.getcwd()
            try:
                os.chdir(wd);s.connect("serial")
            finally: os.chdir(fromdir)
            q.call("cont")
            until(b"INPUT6D READY",seconds=60)
            counters=q.disk()
            t0=time.perf_counter()
            times=[]
            visual=None
            def measure(fn,ch):
                nonlocal visual
                offset=len(capture)
                t=time.perf_counter_ns()
                fn()
                until(ch.encode(),offset)
                times.append((time.perf_counter_ns()-t)/1000)
                if visual is None:visual=pixels(q,wd,ch)
            usb_evidence=None
            if case.startswith("usb-"):
                from usb_lab import source
                kq,hc=stack.enter_context(source(args.images))
                token=hc.lease
                record(s,bytes([1,1,0,0,0,hc.interface])+hc.config)
                def stroke(key,down):
                    hc.post(token,hc.interface,hc.endpoint,8)
                    kq.key(key,down)
                    record(s,bytes([2,1,0,0,0])+hc.complete(token))
                for _ in range(args.samples):
                    measure(lambda:stroke("a",True),"q" if fr else "a")
                    stroke("a",False)
                stroke("shift",True)
                measure(lambda:stroke("q",True),"A" if fr else "Q")
                stroke("q",False);stroke("shift",False)
                usb_evidence=dict(rid=hc.d.rid,port=hc.port,interface=hc.interface,
                    endpoint=hc.endpoint,domains=hc.d.verify(),retrait=hc.revoke())
                record(s,bytes([3,1,0,0,0]));record(s,bytes([4]))
            elif ps2:
                for _ in range(args.samples):
                    measure(lambda:q.key("a",True),"q" if fr else "a")
                    q.key("a",False)
                q.key("shift",True)
                measure(lambda:q.key("w",True),"Z" if fr else "W")
                q.key("w",False);q.key("shift",False)
                q.key("esc",True);q.key("esc",False)
            elif case.startswith("stale"):
                attach(s,1);record(s,b"\x03\x01\x00\x00\x00");attach(s,2);report(s,1,0,4)
            elif case.startswith("malformed"):
                attach(s,1);record(s,b"\x02\x01\x00\x00\x00\x00")
            else:
                attach(s,1)
                for _ in range(args.samples):
                    measure(lambda:report(s,1,0,4),"q" if fr else "a")
                    report(s,1)
                measure(lambda:report(s,1,2,20),"A" if fr else "Q")
                report(s,1)
                measure(lambda:report(s,1,0,31),"é" if fr else "2")
                offset=len(capture)
                until(("é" if fr else "2").encode(),offset,3)
                # Disconnect while held, then attach a new incarnation and repeat a letter.
                record(s,b"\x03\x01\x00\x00\x00");attach(s,2)
                measure(lambda:report(s,2,0,20),"a" if fr else "q")
                report(s,2);record(s,b"\x04")
            until(b"INPUT6D terminal ")
            until(b"\n",capture.index(b"INPUT6D terminal "))
            elapsed=time.perf_counter()-t0
            negative=case.startswith(("stale","malformed"))
            expected=b"Err(" if negative else b"Ok(())"
            if expected not in capture.split(b"INPUT6D terminal ")[-1]:raise ValueError(bytes(capture[-600:]))
            after=q.disk()
            if after!=counters or sha()!=before:raise ValueError("E/S disque interne")
            q.call("quit");proc.wait(10)
        except Exception:
            stderr.seek(0)
            print(stderr.read()[-800:],file=sys.stderr)
            raise
        finished=resource.getrusage(resource.RUSAGE_CHILDREN)
        log=capture[capture.find(b"INPUT6D pages"):].decode(errors="replace")
        if "Exit(0))" not in log:raise ValueError("sonde étrangère")
        return dict(architecture=arch,vcpus=args.vcpus,scenario=case,iso_sha256=hashlib.sha256(iso.read_bytes()).hexdigest(),
            qemu_cpu_seconds_including_boot=round(finished.ru_utime+finished.ru_stime-usage.ru_utime-usage.ru_stime,4),
            pixels=visual,usb=usb_evidence,interactive_seconds=round(elapsed,4),internal_before=counters,internal_after=after,
            internal_sha256=before,serial=log,latency_us=times)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("worktrees",type=Path)
    p.add_argument("images",type=Path)
    p.add_argument("result",type=Path)
    p.add_argument("--arch",choices=["x86_64","aarch64"],action="append")
    p.add_argument("--case",action="append")
    p.add_argument("--vcpus",choices=(1,2,4),type=int,default=1)
    p.add_argument("--samples",type=int,default=24)
    a=p.parse_args()
    results=[]
    lock={}
    with qualification(a.worktrees,lock):
        for arch in a.arch or ["x86_64","aarch64"]:
            for case in a.case or (["ps2-fr","ps2-us"] if arch=="x86_64" else [])+["hid-fr","hid-us","stale-us","malformed-us","usb-us","usb-fr"]:
                results.append(cell(a,arch,case,a.result))
                a.result.write_text(json.dumps(results,indent=2)+"\n")
                print(arch,case,"OK",flush=True)
if __name__=="__main__": main()
