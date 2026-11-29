"""Independent bootstrap and read-only observer of the 6F.1 Q35 remapper."""
import struct
from iommu import Domain, PAGE, require
from oracle import checked_queue
from sonde import devices, state

DISK_RID=48
DISK_IOVA=0x8000000
DISK_RIGHTS=(1,1,3,1,2,2,1)
HID_VECTOR, DISK_VECTOR=0x54,0x51
TAG=int.from_bytes(b"N6F1Q35A","little")
GSTS=0xc7000000

class SharedDomain(Domain):
    system_ram=(0,256<<20)

    def __init__(self,q,io,reserve):
        self.installed=False
        super().__init__(q,io,reserve)
        require(self.rid!=DISK_RID and self.u64(self.reg+0x10)&0x1a==0x1a,"QI, IR and EIM")
        for page in range(8,13):
            require(self.read(self.root+page*PAGE,PAGE)==bytes(PAGE),"unowned remapping page")
        # Keep TE and QIE enabled while installing IRTA. A nonzero compatibility
        # interrupt status or a failed acknowledgement is an admission failure.
        self.qword(self.reg+0xb8,self.root+8*PAGE|0x803)
        self.dword(self.reg+0x18,0x85000000)
        require(self.u32(self.reg+0x1c)==0xc5000000,"SIRTP acknowledgement")
        self.dword(self.reg+0x18,0x86000000)
        self.installed=True
        self.verify()

    def verify(self):
        if not self.installed:return super().verify()
        return self.snapshot(self.granted and not self.revoked,False,False,False,prepared=not self.granted and not self.revoked)

    def snapshot(self,hid,disk,hid_irq,disk_irq,prepared=False):
        require(self.u32(self.reg+0x1c)==GSTS and self.u64(self.reg+0x20)==self.root and
                self.u64(self.reg+0x90)==self.root+6*PAGE and
                self.u64(self.reg+0xb8)==self.root+8*PAGE|0x803 and self.u32(self.reg+0x34)==0,
                "common authority registers")
        memory=[struct.unpack("<512Q",self.read(self.root+i*PAGE,PAGE)) for i in range(13)]
        def words(page):return memory[page]
        def equal(page,expected):
            require({i:v for i,v in enumerate(words(page)) if v}==expected,f"page {page} differs")
        def pa(n):return self.root+n*PAGE
        equal(0,{0:pa(1)|1})
        ctx={}
        if hid:ctx.update({2*self.rid:pa(2)|1,2*self.rid+1:0x602})
        if disk:ctx.update({2*DISK_RID:pa(9)|1,2*DISK_RID+1:0x102})
        equal(1,ctx)
        for i in (2,3,4):equal(i,{0:pa(i+1)|3})
        equal(5,{i//PAGE:p|r for i,p,r in self.pages.values()} if hid or prepared else {})
        for page,shift in ((9,39),(10,30),(11,21)):
            equal(page,{DISK_IOVA>>shift&511:pa(page+1)|3} if disk else {})
        leaves=words(12)
        disk_pages=[]
        if disk:
            for i,rights in enumerate(DISK_RIGHTS):
                v=leaves[((DISK_IOVA//PAGE)&511)+i]
                require(v&4095==rights and 1<<20<=v&~4095<256<<20,"disk permissions/frames")
                disk_pages.append(v&~4095)
            require(len(set(disk_pages))==7,"aliased disk frames")
        equal(12,{((DISK_IOVA//PAGE)&511)+i:p|r for i,(p,r) in enumerate(zip(disk_pages,DISK_RIGHTS))})
        irq={}
        if disk_irq:irq.update({8:(DISK_VECTOR<<16)|1,9:(1<<18)|DISK_RID})
        if hid_irq:irq.update({10:(HID_VECTOR<<16)|1,11:(1<<18)|self.rid})
        equal(8,irq)
        head,tail=self.u64(self.reg+0x80),self.u64(self.reg+0x88)
        last=self.u32(self.root+7*PAGE)
        batches=checked_queue(words(6),head,tail,last,pa(7),self.rid,DISK_RID)
        dump=[{i:v for i,v in enumerate(page) if v} for page in memory]
        registers={hex(reg):self.u64(self.reg+reg) for reg in (0x20,0x80,0x88,0x90,0xb8)}
        registers.update({"0x1c":self.u32(self.reg+0x1c),"0x34":self.u32(self.reg+0x34)})
        return dict(nonzero_qwords=dump,registers=registers,batches=batches,root=self.root,hid_rid=self.rid,disk_rid=DISK_RID,hid_present=hid,disk_present=disk,
                    hid_irq=hid_irq,disk_irq=disk_irq,disk_pages=disk_pages,hid_pages=self.pages,
                    disk_rights=list(DISK_RIGHTS) if disk else [],irte=irq,head=head,tail=tail,wait=last)

    def source(self, label, enabled):
        """Read the actual requester config, table and PBA while its vCPU is stopped."""
        require(not self.q.call("query-status")["running"],"unstable PCI snapshot")
        names={"hid":("input6d", self.rid, 5), "disk":("disk6f", DISK_RID, 4)}
        name, rid, handle=names[label]
        dev,=[p for p in devices(self.q.call("query-pci")) if p["qdev_id"]==name]
        require(rid==dev["bus"]<<8|dev["slot"]<<3|dev["function"],"PCI source identity")
        apertures=state(self.q)["ecam"]
        previous=None if apertures else int(self.ask("inl 0xcf8"),0)
        def cfg(offset,size):
            require(size in (1,2,4) and 0<=offset<=256-size and offset%size==0,"PCI field bounds")
            if apertures:
                start,end=apertures[0]
                addr=start+(rid<<12)+(offset&~3)
                require(addr+3<=end,"ECAM bounds")
                v=self.u32(addr)
            else:
                self.ask(f"outl 0xcf8 {0x80000000|rid<<8|(offset&~3)}")
                v=int(self.ask("inl 0xcfc"),0)
            return (v>>(8*(offset&3)))&((1<<(size*8))-1)
        try:
            command=cfg(4,2)
            caps={}
            at=cfg(0x34,1)
            visited=set()
            while at:
                require(at not in visited and 64<=at<=252 and at%4==0,"PCI cap list")
                visited.add(at)
                kind=cfg(at,1)
                if kind in (5,0x11):
                    require(kind not in caps,"ambiguous MSI/MSI-X")
                    caps[kind]=at
                at=cfg(at+1,1)
            cap=caps[0x11]
            require(cap+12<=256,"MSI-X extent")
            require(5 not in caps or cfg(caps[5]+2,2)&1==0,"alternate MSI")
            ctl=cfg(cap+2,2)
            n=(ctl&0x7ff)+1
            require(command&2,"memory decoding")
            bars={b["bar"]:b for b in dev["regions"]}
            def locate(value,length):
                bar=bars[value&7]
                off=value&~7
                require(bar["type"]=="memory" and bar["address"]>0 and off+length<=bar["size"],"MSI-X window")
                return bar["address"]+off
            table=locate(cfg(cap+4,4),16*n)
            pba=locate(cfg(cap+8,4),8*((n+63)//64))
        finally:
            if previous is not None:self.ask(f"outl 0xcf8 {previous}")
        entries=[struct.unpack("<4I",self.read(table+i*16,16)) for i in range(n)]
        pending=[self.u64(pba+8*i) for i in range((n+63)//64)]
        require(not any(pending) and all(entry[3]&1 for entry in entries[1:]),"PBA or secondary vector")
        if enabled:
            require(command&0x406==0x406 and ctl&0xc000==0x8000 and
                    entries[0]==(0xfee00010|handle<<5,0,0,0),"active requester route")
        else:
            require(command&4==0 and ctl&0xc000!=0x8000 and entries[0][3]&1,"retired requester mask")
        return dict(rid=rid,command=command,msix_control=ctl,table0=entries[0],vectors=n,
                    pending=pending,config="ECAM" if apertures else "CF8 restored")

    def lapic_without(self,*vectors):
        text=self.q.call("human-monitor-command",**{"command-line":"info lapic"})
        import re
        rows={}
        for name in ("IRR","ISR"):
            matches=re.findall(r"^"+name+r"[ \t]+([^\r\n]+)",text,re.M)
            require(len(matches)==1,"missing or ambiguous LAPIC "+name)
            values=matches[0].strip()
            present=[]
            if values!="(none)":
                for token in values.split():
                    item=re.fullmatch(r"(\d{1,3})(?:\(level\))?",token)
                    require(item is not None and int(item[1])<256,"unknown LAPIC vector")
                    present.append(int(item[1]))
            require(not set(vectors).intersection(present),"retired interrupt pending")
            rows[name]=present
        return rows

    def withdraw(self):
        # Called by Controller.revoke only after Stop Endpoint, Disable Slot and HCHalted.
        # The guest verifies these device facts and owns all QI/IRTE writes.
        return {"controller_halted":True}
