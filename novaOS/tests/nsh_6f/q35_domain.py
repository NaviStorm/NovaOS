"""Independent read-only walk of the 6F Q35 disk-only profile while vCPUs are stopped."""
import struct
from domaines import legacy
from sonde import state
from volume import require

PAGE = 4096
IOVA = 0x08000000
RID = 48
RIGHTS = (1, 1, 3, 1, 2, 2, 1)
RUN = (1 << 31) | (1 << 26) | (1 << 25)


def snapshot(q, bus, active=None):
    q.call("stop")
    try:
        machine = state(q)
        (mmio, unit), = machine["unites"].items()
        require(unit["gsts"] & RUN == RUN, "VT-d translation, queued invalidation and IRQ remapping")
        tables = {}

        def get_page(address):
            require(1 << 20 <= address <= (256 << 20) - PAGE and address % PAGE == 0,
                    "table outside the Q35 test RAM")
            require(address not in tables and len(tables)<7, "aliased or unexpected table")
            data=bus.read(address,PAGE)
            require(len(data)==PAGE,"short table")
            tables[address]=data
            return struct.unpack("<512Q",data)

        root=unit["rtaddr"]
        words=get_page(root)
        require(words[0]&4095==1 and not any(words[1:]),"unknown root entry")
        context=words[0]&~4095
        words=get_page(context)
        irq_table=bus.u64(int(mmio,16)+0xb8)
        require(irq_table&4095==0x803,"IRQ table geometry")
        if active is None:
            ptr=words[2*RID]&~4095
            for shift in (39,30,21):
                words=get_page(ptr)
                ptr=words[(IOVA>>shift)&511]&~4095
            words=get_page(ptr)
            frames=[words[((IOVA>>12)&511)+i]&~4095 for i in range(len(RIGHTS))]
            require(len(set(frames))==7 and all(1<<20<=pa<256<<20 for pa in frames),
                    "disk frames not distinct guest RAM")
            decoded=legacy(unit,tables,set(frames))
            expected={RID:dict(did=1,mappings=[dict(iova=IOVA+PAGE*i,cadre=pa,droits=right)
                        for i,(pa,right) in enumerate(zip(frames,RIGHTS,strict=True))])}
            require(decoded==expected,"unexpected SID, domain or DMA permission")
        else:
            require((root,context,irq_table)==(active["root"],active["context"],active["irta"]),
                    "changed remapping authority")
            require(all(word==0 for i,word in enumerate(words) if i!=2*RID+1) and
                    words[2*RID+1] in (0,0x102),"present context after retirement")
            decoded={}
            frames=[]
        irq=get_page(irq_table&~4095)
        require(not set(tables).intersection(frames),"device access to a translation table")
        lo=irq[8]
        require(all(word==0 for i,word in enumerate(irq) if i not in (8,9)) and
                lo==((0x51<<16)|1 if active is None else 0) and irq[9]==(1<<18)|RID,
                "unattributed remapped IRQ")
        return dict(root=root,context=context,irta=irq_table,gsts=unit["gsts"],
                    domains=decoded,vector=0x51 if lo else None,route_present=bool(lo))
    finally:
        q.call("cont")
