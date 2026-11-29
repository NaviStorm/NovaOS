"""QEMU virt: one SMMUv3 dedicated to the xHCI PCI root. All other roots stay untouched."""
import re
import struct
from iommu import PAGE, RIGHTS, TestBus, require
from sonde import devices, windows, hmp


class ArmDomain(TestBus):
    def __init__(self, q, io, trace):
        self.q, self.io = q, io
        require(not q.call("query-status")["running"], "stop guest for admission")
        pci = list(devices(q.call("query-pci")))
        def device(name):
            found = [p for p in pci if p["qdev_id"] == name]
            require(len(found) == 1, "device identity")
            return found[0]
        hc, bank, bridge = (device(n) for n in ("input6d", "inputbank", "hidport"))
        require(hc["class_info"]["class"]==0x0c03 and
                [p["qdev_id"] for p in bridge["pci_bridge"]["devices"]]==["input6d"] and
                len([p for p in pci if p["bus"]==bridge["bus"]])==1 and
                q.call("qom-get",path="/machine/peripheral/hidsmmu",property="primary-bus").endswith("/hidroot"),
                "isolated downstream root and StreamID")
        require(not q.call("human-monitor-command",**{"command-line":"info usb"}).strip() and
                not any(x in trace for x in (b"usb_xhci_slot_enable",b"usb_xhci_xfer_start")),
                "USB firmware ownership")
        tree=hmp(q,"info mtree -f")
        (self.reg,_),=windows(tree,"arm-smmuv3")
        apertures=set(re.findall(r"(?m)^\s*([0-9a-f]+)-([0-9a-f]+) \(prio \d+, container\): pcie-mmcfg-mmio$",tree.replace("\r","")))
        require(len(apertures)==1,"unique PCI ECAM aperture")
        ecam,ecam_end=(int(x,16) for x in apertures.pop())
        rid=lambda p: p["bus"]<<8 | p["slot"]<<3 | p["function"]
        self.rid=rid(hc)
        self.kind=2
        self.ecam=ecam
        ram={(int(x,16),int(y,16)) for x,y in re.findall(r"(?m)^\s*([0-9a-f]+)-([0-9a-f]+) \(prio -?\d+, ram\): mach-virt.ram\s*$",tree)}
        require(len(ram)==1,"unique system RAM bank in this profile")
        low,high=ram.pop()
        self.system_ram=(low,high+1)
        self.pci=ecam+PAGE*self.rid
        bank_cfg=ecam+PAGE*rid(bank)
        require(max(self.pci,bank_cfg)+PAGE-1<=ecam_end and self.cfg(8)>>8==0x0c0330,f"ECAM/class rid={self.rid:#x} class={self.cfg(8):#x} root-port={rid(bridge):#x}")
        # The bank is a QEMU-created BAR backed by RAM. No main memory is borrowed.
        self.root=(self.u32(bank_cfg+24)&~15)|(self.u32(bank_cfg+28)<<32)
        size=next(r["size"] for r in bank["regions"] if r["bar"]==2)
        require(size==2<<20 and self.root%size==0 and self.root>0 and
                self.u32(bank_cfg+4)&7==0,"service bank ownership")
        initial=[hex(self.u32(self.reg+o)) for o in (0,0x14,0x20,0x24,0x80,0x84,0x90,0x94)]
        require(self.u32(self.reg+0x20)==self.u32(self.reg+0x24)==0 and
                self.u64(self.reg+0x80)==0 and self.u64(self.reg+0x90)&~31==0 and
                self.u32(self.reg+0x98)==self.u32(self.reg+0x9c)==0 and
                self.u32(self.reg)&1 and self.u32(self.reg+0x14)&16,f"cold SMMUv3, stage 2, 4 KiB: {initial}")
        require(self.cfg(4)&7==0 and not trace.count(b"smmuv3_cmdq_opcode"),"inherited DMA authority")
        self.ask(f"writew {bank_cfg+4} 2")
        bank_now=next(p for p in devices(q.call("query-pci")) if p["qdev_id"]=="inputbank")
        require(next(r["address"] for r in bank_now["regions"] if r["bar"]==2)==self.root,"RAM BAR aperture")
        require(self.cfg(0x10)&~15==self.cfg(0x14)==0,"new xHCI has a preassigned BAR")
        parent=ecam+PAGE*rid(bridge)
        window=self.u32(parent+0x20)
        aperture=(window&0xfff0)<<16
        limit=(window&0xfff00000)|0xfffff
        region,=[r for r in hc["regions"] if r["bar"]==0]
        span=region["size"]
        require(span>0 and span&(span-1)==0 and aperture>0 and
                aperture%span==0 and aperture+span-1<=limit and self.u32(parent+4)&2,
                "exclusive bridge forwarding window")
        require(self.u32(self.reg+0x44)&(1<<20),"GBPA abort missing")
        self.bar=aperture
        self.dword(self.pci+16,self.bar)
        self.dword(self.pci+20,0)
        self.cfg(4,2)
        self.stream=self.root+0x100000
        self.bits=max(1,self.rid.bit_length())
        self.st_size=64<<self.bits
        require(self.st_size<=size-0x100000,"stream table exceeds the reserved bank")
        self.pages={k:(i*PAGE,self.root+0x10000+i*PAGE,r) for i,(k,r) in enumerate(RIGHTS.items(),1)}
        self.ste=bytearray(64)
        self.vmid=6
        self.granted=False
        self.revoked=False
        self.producer=0
        self.ps=min(self.u32(self.reg+0x14)&7,5)
        require(self.ps>=2 and self.root+size <= 1 << [32,36,40,42,44,48][self.ps],"output address size")
        for coord in [self.root+i*PAGE for i in range(8)]+[p for _,p,_ in self.pages.values()]:
            require(self.read(coord,PAGE)==bytes(PAGE),"owned pristine page")
        require(self.stream_bytes()==bytes(self.st_size),"stream table owner")
        # Install an empty stream table first. This SMMU covers only the dedicated root.
        self.qword(self.reg+0x80,self.stream)
        self.dword(self.reg+0x88,self.bits)
        self.qword(self.reg+0x90,self.root+6*PAGE|4)
        self.dword(self.reg+0x20,9)
        require(self.u32(self.reg+0x24)==9,"SMMU and command queue enabled")
        self.reset_private({"empty_from_reset":True,"gbpa_abort_before_first_vcpu":True,"controller_created_after_firmware":True,"empty_usb_bus":True,"no_firmware_transfers":True,
                            "exclusive_empty_before_device_attach":True})
        self.qword(self.root,self.root+PAGE|3)
        self.qword(self.root+PAGE,self.root+2*PAGE|3)
        for ioaddr,pa,rights in self.pages.values():
            self.qword(self.root+2*PAGE+ioaddr//PAGE*8,self.leaf(pa,rights))
        struct.pack_into("<I",self.ste,0,13) # valid, stage-2 translation
        struct.pack_into("<IIQ",self.ste,16,self.vmid,25|1<<6|self.ps<<16|1<<19|1<<26,self.root)
        self.write(self.stream+self.rid*64,self.ste)
        self.sync()
        self.granted=True
        self.verify()
        self.cfg(4,6)

    def cfg(self,off,value=None):
        if value is not None:self.ask(f"writew {self.pci+off} {value}")
        return self.u32(self.pci+off)

    @staticmethod
    def leaf(pa,rights):
        return pa|3|15<<2|rights<<6|3<<8|1<<10

    def stream_bytes(self):
        return b"".join(self.read(self.stream+i,min(PAGE,self.st_size-i)) for i in range(0,self.st_size,PAGE))

    def verify(self):
        require(self.u32(self.reg+0x20)==self.u32(self.reg+0x24)==9 and
                self.u64(self.reg+0x80)==self.stream and self.u32(self.reg+0x88)==self.bits and
                self.u32(self.reg+0x60)==self.u32(self.reg+0x64)==0,"SMMU state")
        live=self.granted and not self.revoked
        expected=bytearray(self.st_size)
        if live:expected[self.rid*64:self.rid*64+64]=self.ste
        require(self.stream_bytes()==expected,"independent stream table walk")
        for level in range(3):
            table=bytearray(PAGE)
            if level<2:struct.pack_into("<Q",table,0,self.root+(level+1)*PAGE|3)
            elif live:
                for ioaddr,pa,r in self.pages.values():
                    struct.pack_into("<Q",table,(ioaddr//PAGE)*8,self.leaf(pa,r))
            require(self.read(self.root+level*PAGE,PAGE)==table,"independent stage-2 permissions")
        return {self.rid:{"vmid":self.vmid,"pages":len(self.pages),"rights":RIGHTS}} if live else {}

    def sync(self):
        # CFGI_STE(leaf), TLBI_S12_VMALL(our VMID), CMD_SYNC. QEMU completes
        # commands synchronously. Check actual consumption and the error register.
        for a,b in [(self.rid<<32|3,1),(self.vmid<<32|0x28,0),(0x46,0)]:
            self.write(self.root+6*PAGE+(self.producer%16)*16,struct.pack("<QQ",a,b))
            self.producer+=1
        self.dword(self.reg+0x98,self.producer)
        require(self.u32(self.reg+0x9c)==self.producer and self.u32(self.reg+0x60)==0,"CMD_SYNC")

    def withdraw(self):
        self.verify()
        self.cfg(4,2)
        self.write(self.stream+self.rid*64,bytes(64))
        self.write(self.root+2*PAGE,bytes(PAGE))
        self.sync()
        self.revoked=True
        self.verify()
        return {"sync_consumed":True,"producer":self.producer,"consumer":self.u32(self.reg+0x9c),"remaining_streams":0}
