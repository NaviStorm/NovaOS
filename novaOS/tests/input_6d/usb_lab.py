"""Live USB keyboard source under a separate Q35 memory/PCI authority. No media or networking."""
from contextlib import contextmanager, ExitStack
from pathlib import Path
import argparse
import json
import os
import socket
import subprocess
import tempfile
from guest import Monitor, qualification
from iommu import Domain,require
from xhci import Controller,Control

def denied(fn):
    try:fn()
    except ValueError:return True
    raise AssertionError("out-of-scope request accepted")

@contextmanager
def source(tmp,model="qemu-xhci"):
    require(model in ("qemu-xhci","nec-usb-xhci"),"controller model")
    with tempfile.TemporaryDirectory(dir=tmp) as folder,ExitStack() as st:
        wd=Path(folder)
        rom=bytearray(65536)
        rom[-16:-12]=bytes.fromhex("fa f4 eb fd") # CLI, HLT, JMP HLT. No firmware device driver.
        (wd/"fixture.rom").write_bytes(rom)
        log=st.enter_context((wd/"trace").open("w+b"))
        cmd=["qemu-system-x86_64","-machine","q35,sata=off","-accel","tcg","-nodefaults",
             "-m","32M","-nic","none","-no-reboot","-bios","fixture.rom","-display","none",
             "-serial","none","-monitor","none","-qmp","stdio","-qtest","unix:bus,server=on,wait=off",
             "-qtest-log","/dev/null","-S","-device","intel-iommu,aw-bits=48,caching-mode=off",
             "-device",model+",id=input6d","-device","usb-kbd,bus=input6d.0,id=keyboard,pcap=usb.pcap",
             "-trace","usb_xhci_xfer_success","-trace","usb_xhci_ep_disable","-trace","vtd_dmar_fault"]
        p=subprocess.Popen(cmd,cwd=wd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,bufsize=0)
        def stop():
            if p.poll() is None:
                p.terminate()
                try:p.wait(5)
                except subprocess.TimeoutExpired:p.kill();p.wait()
        st.callback(stop)
        try:
            q=Monitor(p)
            sock=st.enter_context(socket.socket(socket.AF_UNIX))
            old=os.getcwd()
            try:os.chdir(wd);sock.connect("bus")
            finally:os.chdir(old)
            io=st.enter_context(sock.makefile("rwb",buffering=0))
            d=Domain(q,io)
            q.call("cont")
            hc=Controller(d)
            yield q,hc
        except Exception:
            log.seek(0)
            print(log.read()[-900:])
            raise

def qualify(tmp,model):
    with source(tmp,model) as (q,hc):
        token=hc.lease
        out={"model":model,"descriptor":hc.config.hex(),"interface":hc.interface,"endpoint":hc.endpoint,"port":hc.port,
             "slot":hc.slot,"rid":hc.d.rid,"mappings":hc.d.verify(),"refus":{}}
        for name,params in (("foreign_owner",(object(),hc.interface,hc.endpoint,8)),
                            ("other_interface",(token,hc.interface+1,hc.endpoint,8)),
                            ("out",(token,hc.interface,hc.endpoint&15,8)),
                            ("other_endpoint",(token,hc.interface,hc.endpoint+1,8)),
                            ("oversize",(token,hc.interface,hc.endpoint,9))):
            out["refus"][name]=denied(lambda:hc.post(*params))
        out["refus"]["control_after_grant"]=denied(lambda:hc.control(Control.DEVICE,18))
        reports=[]
        for key,down,expected in (("a",True,"0000040000000000"),("a",False,"0000000000000000"),
                                  ("shift",True,"0200000000000000"),("q",True,"0200140000000000"),
                                  ("q",False,"0200000000000000"),("shift",False,"0000000000000000")):
            hc.post(token,hc.interface,hc.endpoint,8)
            q.key(key,down)
            data=hc.complete(token)
            require(data.hex()==expected,f"HID report {data.hex()}")
            reports.append(data.hex())
        out["reports"]=reports
        out["retrait"]=hc.revoke()
        out["refus"]["stale"]=denied(lambda:hc.post(token,hc.interface,hc.endpoint,8))
        return out

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("worktrees",type=Path);p.add_argument("tmp",type=Path);p.add_argument("result",type=Path)
    a=p.parse_args()
    with qualification(a.worktrees,{}):
        result=[qualify(a.tmp,m) for m in ("qemu-xhci","nec-usb-xhci")]
    a.result.write_text(json.dumps(result,indent=2)+"\n")
