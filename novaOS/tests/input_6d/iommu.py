"""Q35 fixture, exclusively in a new diskless QEMU process with a halted test ROM.
The Rust userspace driver receives bounded records. No guest controls this qtest channel.
"""
import secrets
import struct
import sys
from pathlib import Path

BOOT=Path(__file__).resolve().parents[2]/"boot"
sys.path[:0]=[str(BOOT/"diagnostic-5i"),str(BOOT/"diagnostic-5j")]
from domaines import legacy
from sonde import state, devices
from inventaire import dmar, couverture

PAGE=4096
# The sole RW page is the xHC-owned output device context (read/modify/write).
RIGHTS={"dcbaa":1,"command":1,"erst":1,"event":2,"output":3,"input":1,
        "control":1,"interrupt":1,"descriptor":2,"report":2}

def require(ok, reason):
    if not ok: raise ValueError(reason)

class TestBus:
    def ask(self,line):
        self.io.write((line+"\n").encode())
        words=self.io.readline().split()
        require(words and words[0]==b"OK","qtest "+line.split()[0])
        return words[1].decode() if len(words)>1 else None
    def read(self,addr,n):return bytes.fromhex(self.ask(f"read {addr} {n}")[2:])
    def write(self,addr,data):self.ask(f"write {addr} {len(data)} 0x{data.hex()}")
    def u32(self,addr):return int(self.ask(f"readl {addr}"),0)
    def u64(self,addr):return int(self.ask(f"readq {addr}"),0)
    def dword(self,addr,value):self.ask(f"writel {addr} {value}")
    def qword(self,addr,value):self.ask(f"writeq {addr} {value}")

    def reset_private(self,inherited_evidence):
        cap=self.u32(self.bar)
        op=self.bar+(cap&255)
        previous=(cap,self.u32(op),self.u32(op+4),self.u64(op+0x18),self.u64(op+0x30))
        require(cap>>16>=0x90 and not previous[1]&1 and previous[2]&1 and not previous[3]&8,
                "controller or command ring still running")
        retained = bool(previous[3]&~63 or previous[4])
        if retained:
            require(inherited_evidence and inherited_evidence["empty_from_reset"] and
                    inherited_evidence["empty_usb_bus"] and inherited_evidence["no_firmware_transfers"],
                    "unowned firmware queues")
        # With BME disabled and this RID still absent from VT-d, reset only the
        # dedicated controller. Its previously programmed addresses have no lease.
        self.dword(op,2)
        import time
        end=time.monotonic()+2
        while self.u32(op)&2 or self.u32(op+4)&(1<<11):
            require(time.monotonic()<end,"xHCI reset completion")
        require(self.u32(op+4)&1 and not self.u64(op+0x18)&8 and self.cfg(4)&4==0,
                "xHCI reset while unowned")
        # QEMU may retain the register image after HCRST. Scrub stale pointers
        # while the controller is halted, with all DMA still excluded.
        self.qword(op+0x18,0)
        self.qword(op+0x30,0)
        require(self.u64(op+0x18)&~63==0 and self.u64(op+0x30)==0,"stale firmware queues")
        self.admission={"retained_inert_pointers":retained,"halt_ack":True,"reset_ack":True,
                        "empty_context_before_grant":True,**(inherited_evidence or {})}


class Domain(TestBus):
    def cfg(self,off,value=None):
        self.ask(f"outl 0xcf8 {0x80000000|self.rid<<8|off}")
        if value is not None: self.ask(f"outl 0xcfc {value}")
        return int(self.ask("inl 0xcfc"),0)

    def __init__(self,q,io,reserve=None):
        self.q,self.io=q,io
        pci=list(devices(q.call("query-pci")))
        hc,=[p for p in pci if p["qdev_id"]=="input6d"]
        require(hc["bus"]==0 and hc["class_info"]["class"]==0x0c03,"PCI USB")
        self.rid=hc["slot"]*8+hc["function"]
        units=state(q)["unites"]
        require(len(units)==1 and all(p["bus"]==0 for p in pci),"exclusive Q35 root/VT-d unit")
        self.reg=int(next(iter(units)),16)
        couverture(dmar(io),self.reg,{p["slot"]*8+p["function"] for p in pci})
        # A stopped test ROM owns the low fixture bank. The live kernel profile
        # instead requires a dedicated QEMU NVDIMM outside guest system RAM.
        self.root=reserve if reserve is not None else 0x600000
        self.pages={k:(i*PAGE,self.root+0x10000+i*PAGE,v) for i,(k,v) in enumerate(RIGHTS.items(),1)}
        self.bar=0xf0000000
        self.revoked=False
        self.granted=False
        if reserve is None:
            self.cfg(0x10,self.bar);self.cfg(0x14,0)
        require((reserve is not None or self.cfg(0x10)&~15==self.bar) and self.cfg(8)>>8==0x0c0330,"USB xHCI BAR/class")
        require(self.cfg(4)&7==0,"bus mastering present at admission")
        if reserve is None:self.cfg(4,2)
        require(self.u32(self.reg+0x1c)==0 and self.u64(self.reg+0x20)==0,"active VT-d root")
        for i in range(8):
            require(self.read(self.root+i*PAGE,PAGE)==bytes(PAGE),"VT-d page owner")
        for _,p,_ in self.pages.values():
            require(self.read(p,PAGE)==bytes(PAGE),"USB page owner")
        self.qword(self.root,self.root+PAGE|1)
        for i in (2,3,4): self.qword(self.root+i*PAGE,self.root+(i+1)*PAGE|3)
        for iova,p,rights in self.pages.values():self.qword(self.root+5*PAGE+iova//PAGE*8,p|rights)
        self.qword(self.reg+0x20,self.root)
        self.dword(self.reg+0x18,1<<30)
        require(self.u32(self.reg+0x1c)==1<<30,"root acknowledgement")
        self.qword(self.reg+0x90,self.root+6*PAGE)
        self.dword(self.reg+0x18,1<<26)
        self.dword(self.reg+0x18,(1<<26)|(1<<31))
        self.verify()
        if reserve is None:self.enable()

    def enable(self, inherited_evidence=None):
        require(self.cfg(4)&4==0,"controller already bus-mastering")
        self.bar=(self.cfg(0x10)&~15)|(self.cfg(0x14)<<32)
        require(self.bar!=0,"BAR not assigned")
        require(not self.granted and not self.revoked,"lease consumed")
        self.verify()
        self.cfg(4,2)
        self.reset_private(inherited_evidence)
        require(self.u64(self.reg+8)&128==0,"negative translation cache requires a different admission")
        ctx=self.root+PAGE+16*self.rid
        require(self.u64(ctx)==self.u64(ctx+8)==0,"pre-existing requester context")
        self.qword(ctx+8,0x602);self.qword(ctx,self.root+2*PAGE|1)
        self.granted=True
        self.verify()
        self.cfg(4,6)
        require(self.cfg(4)&7==6,"xHCI enable")

    def verify(self):
        was=self.q.call("query-status")["running"]
        if was:self.q.call("stop")
        try:
            unit=state(self.q)["unites"][hex(self.reg)]
            require(unit["gsts"]==0xc4000000 and unit["rtaddr"]==self.root,"VT-d not owned")
            count=6 if self.granted and not self.revoked else 2
            tables={self.root+i*PAGE:self.read(self.root+i*PAGE,PAGE) for i in range(count)}
            got=legacy(unit,tables,{v[1] for v in self.pages.values()})
            expected={self.rid:dict(did=6,mappings=[dict(iova=i,cadre=p,droits=r) for i,p,r in self.pages.values()])}
            require(got==(expected if self.granted and not self.revoked else {}),"independent VT-d walk")
            require(self.u32(self.reg+0x34)==0,"VT-d fault")
            return got
        finally:
            if was:self.q.call("cont")
    def withdraw(self):
        self.verify()
        self.cfg(4,2)
        ctx=self.root+PAGE+16*self.rid
        self.qword(ctx,0);self.qword(ctx+8,0)
        for iova,_,_ in self.pages.values():self.qword(self.root+5*PAGE+iova//PAGE*8,0)
        cookie=secrets.randbelow(0xfffffffe)+1
        iq=self.root+6*PAGE
        status=self.root+7*PAGE
        require(self.u64(self.reg+0x80)==self.u64(self.reg+0x88)==self.u32(status)==0,"QI ownership")
        # Device-selective context, domain IOTLB with drain reads/writes, status WAIT.
        self.write(iq,struct.pack("<6Q",(self.rid<<32)|(6<<16)|0x31,0,(6<<16)|0xe2,0,(cookie<<32)|0x25,status))
        self.qword(self.reg+0x88,48)
        require(self.u64(self.reg+0x80)==self.u64(self.reg+0x88)==48 and self.u32(status)==cookie,"QI WAIT")
        self.revoked=True
        self.verify()
        return {"wait_matched":True,"head":48,"tail":48,"remaining_contexts":0}
