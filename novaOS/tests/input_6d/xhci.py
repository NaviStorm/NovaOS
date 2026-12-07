"""Restricted xHCI Boot Keyboard mediator. Only a cold root-port device on a private bus.
The external caller cannot supply TRBs, DMA addresses, USB requests or an output endpoint.
"""
import enum
import secrets
import struct
import time
from iommu import require


class Control(enum.Enum):
    DEVICE = (0x80,6,0x0100)
    CONFIGURATION = (0x80,6,0x0200)
    CONFIGURE = (0x00,9,None)
    BOOT_PROTOCOL = (0x21,11,0)


class Controller:
    def __init__(self,d):
        self.d=d
        self.slot=0
        self.lease=None
        self.inflight=None
        self.closed=False
        self.quarantined=True
        self.positions={}
        self.events=0
        cap=d.u32(d.bar)
        self.op=d.bar+(cap&255)
        require(0x0090<=cap>>16<=0x0120,"xHCI version")
        self.stride=64 if d.u32(d.bar+0x10)&4 else 32
        require(d.u32(d.bar+8)>>21==0 and d.u32(self.op+8)&1,"scratchpads / page size")
        self.door=d.bar+(d.u32(d.bar+0x14)&~3)
        self.ir=d.bar+(d.u32(d.bar+0x18)&~31)+32
        require(d.u32(self.op+4)&1 and not d.u32(self.op)&1,"controller must be halted")
        require(d.admission["reset_ack"],"missing isolated reset")
        count=d.u32(d.bar+4)>>24
        ports=[(n,d.u32(self.op+0x400+16*(n-1))) for n in range(1,count+1)]
        self.port,portsc=self.only([(n,s) for n,s in ports if s&1],"unique connected root port")
        self.pr=self.op+0x400+16*(self.port-1)
        d.dword(self.pr,(portsc&0x200)|0x10)
        self.wait(lambda:d.u32(self.pr)&3==3,"port reset")
        self.speed=(d.u32(self.pr)>>10)&15
        require(self.speed in (1,2,3),"USB 2 root port")
        self.dci=0
        self.setup_registers()
        self.slot=self.command(9,0,0)>>24
        require(1<=self.slot<=d.u32(self.op+0x38)&255,"slot allocation")
        self.store("dcbaa",8*self.slot,struct.pack("<Q",self.io("output")))
        self.input_context(3,1)
        self.ep_context(1,4,64 if self.speed==3 else 8,0,"control")
        self.command(11,self.io("input"),self.slot<<24)
        dev=self.control(Control.DEVICE,18)
        require(len(dev)==18 and dev[:2]==bytes([18,1]) and dev[17]==1,"one USB configuration")
        if self.speed!=3 and dev[7]!=8:
            raise ValueError("unsupported EP0 maximum packet size")
        first=self.control(Control.CONFIGURATION,9)
        require(len(first)==9,"configuration header")
        length=int.from_bytes(first[2:4],"little")
        require(9<=length<=122,"descriptor transfer exceeds private envelope")
        self.config=self.control(Control.CONFIGURATION,length)
        self.interface,ep,packet,period=self.descriptors(self.config)
        self.control(Control.CONFIGURE,0)
        self.control(Control.BOOT_PROTOCOL,0)
        self.dci=(ep&15)*2+1
        self.input_context(1|(1<<self.dci),self.dci)
        interval=period-1 if self.speed==3 else (period*8).bit_length()-1
        self.ep_context(self.dci,7,packet,interval,"interrupt")
        self.command(12,self.io("input"),self.slot<<24)
        self.initial_port=d.u32(self.pr)
        d.dword(self.pr,(self.initial_port&0x200)|(self.initial_port&0xfe0000))
        self.epoch=secrets.token_bytes(32)
        self.lease=object()
        self.endpoint=ep
        self.d.verify()
        self.quarantined=False

    @staticmethod
    def only(xs,label):
        require(len(xs)==1,label)
        return xs[0]

    @staticmethod
    def descriptors(b):
        require(len(b)>=9 and b[:2]==b"\x09\x02" and int.from_bytes(b[2:4],"little")==len(b) and b[4]==1,"exclusive configuration")
        iface=ep=hid=None
        i=9
        while i<len(b):
            size=b[i]
            require(size>=2 and i+size<=len(b),"descriptor length")
            x=b[i:i+size];i+=size
            if x[1]==4:
                require(iface is None and size==9 and x[3:8]==bytes([0,1,3,1,1]),"exclusive Boot Keyboard interface")
                iface=x[2]
            elif x[1]==0x21:
                require(iface is not None and hid is None and size>=9 and x[5:7]==bytes([1,0x22]) and int.from_bytes(x[7:9],"little")>0,"HID class descriptor")
                hid=True
            elif x[1]==5:
                require(iface is not None and ep is None and size==7 and x[2]&0xf0==0x80 and x[2]&15 and x[3]==3,"exclusive interrupt IN")
                packet=int.from_bytes(x[4:6],"little")
                require(8<=packet<=64 and 1<=x[6]<=16,"interrupt packet")
                ep=(x[2],packet,x[6])
        require(iface is not None and ep and hid,"missing interface")
        return (iface,*ep)

    def wait(self,test,reason):
        end=time.monotonic()+2
        while time.monotonic()<end:
            if test():return
            time.sleep(.001)
        raise TimeoutError(reason)

    def io(self,name):return self.d.pages[name][0]
    def store(self,name,off,data):
        require(0<=off and off+len(data)<=4096,"page boundary")
        self.d.write(self.d.pages[name][1]+off,data)
    def read(self,name,off,n):
        require(0<=off and off+n<=4096,"page boundary")
        return self.d.read(self.d.pages[name][1]+off,n)

    def setup_registers(self):
        d=self.d
        self.store("erst",0,struct.pack("<QII",self.io("event"),256,0))
        d.dword(self.op+0x38,d.u32(d.bar+4)&255)
        d.qword(self.op+0x30,self.io("dcbaa"))
        d.qword(self.op+0x18,self.io("command")|1)
        d.dword(self.ir+8,1);d.qword(self.ir+0x10,self.io("erst"));d.qword(self.ir+0x18,self.io("event"))
        d.dword(self.op,1)
        self.wait(lambda:not d.u32(self.op+4)&1,"controller run")

    def trb(self,name,param,status,ctl):
        i=self.positions.get(name,0)
        slot=i%255
        cycle=1^((i//255)&1)
        if slot==254:
            self.store(name,255*16,struct.pack("<QII",self.io(name),0,(6<<10)|2|cycle))
        self.store(name,slot*16,struct.pack("<QII",param,status,ctl|cycle))
        self.positions[name]=i+1
        return self.io(name)+slot*16

    def event(self,kind,ptr):
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:
            n=self.events%256
            p,status,ctl=struct.unpack("<QII",self.read("event",n*16,16))
            if ctl&1 != (1^(self.events//256&1)):
                time.sleep(.001);continue
            self.events+=1
            self.d.qword(self.ir+0x18,self.io("event")+16*(self.events%256)|8)
            if ctl>>10&63==34:continue
            require(ctl>>10&63==kind and p==ptr,f"event association {ctl:#x} {p:#x}/{ptr:#x}")
            require(status>>24==1,f"completion {status>>24}, type {kind}, TRB {ptr:#x}")
            return ctl,status&0xffffff
        raise TimeoutError(f"xHCI event type {kind} pointer {ptr:#x}")

    def command(self,kind,p,flags):
        ptr=self.trb("command",p,0,(kind<<10)|flags)
        self.d.dword(self.door,0)
        return self.event(33,ptr)[0]

    def input_context(self,add,entries):
        self.store("input",0,bytes(4096))
        self.store("input",4,struct.pack("<I",add))
        self.store("input",self.stride,struct.pack("<4I",(self.speed<<20)|(entries<<27),self.port<<16,0,0))
    def ep_context(self,dci,kind,packet,interval,ring):
        self.store("input",(dci+1)*self.stride,struct.pack("<IIQI",interval<<16,(packet<<16)|(kind<<3)|(3<<1),self.io(ring)|1,
            (packet<<16|8) if kind==7 else 8))
    def control(self,op,n):
        # This method runs only during discovery, before giving out a lease.
        require(self.lease is None and isinstance(op,Control),"EP0 inaccessible to active leases")
        bm,req,val=op.value
        idx=0
        if op==Control.CONFIGURE:val=self.config[5]
        if op==Control.BOOT_PROTOCOL:idx=self.interface
        require((op==Control.DEVICE and n==18) or (op==Control.CONFIGURATION and 9<=n<=122) or (op in (Control.CONFIGURE,Control.BOOT_PROTOCOL) and n==0),"control scope")
        reqdata=struct.pack("<BBHHH",bm,req,val,idx,n)
        self.trb("control",int.from_bytes(reqdata,"little"),8,(2<<10)|(1<<6)|((3 if n else 0)<<16))
        if n:self.trb("control",self.io("descriptor"),n,(3<<10)|(1<<16))
        ptr=self.trb("control",0,0,(4<<10)|(1<<5)|(0 if n else 1<<16))
        self.d.dword(self.door+4*self.slot,1)
        ctl,left=self.event(32,ptr)
        require(ctl>>24==self.slot and ctl>>16&31==1 and left==0,"control completion")
        return self.read("descriptor",0,n) if n else b""

    def validate(self,lease,interface,endpoint,n):
        require(self.lease is not None and self.lease is lease and not self.closed and not self.quarantined,"revoked or foreign lease")
        require(interface==self.interface and endpoint==self.endpoint and n==8,"interface/endpoint/length")
        ps=self.d.u32(self.pr)
        require(ps&3==3 and not ps&(1<<17) and (ps>>10)&15==self.speed,"port incarnation")
    def post(self,lease,interface,endpoint,n):
        self.validate(lease,interface,endpoint,n)
        require(self.inflight is None,"report already pending")
        self.inflight=self.trb("interrupt",self.io("report"),8,(1<<10)|(1<<5))
        self.d.dword(self.door+4*self.slot,self.dci)
    def complete(self,lease):
        self.validate(lease,self.interface,self.endpoint,8)
        require(self.inflight is not None,"no request")
        ctl,left=self.event(32,self.inflight)
        require(ctl>>24==self.slot and ctl>>16&31==self.dci and not ctl&4 and left==0,"interrupt completion")
        self.inflight=None
        return self.read("report",0,8)
    def revoke(self):
        self.closed=True
        self.quarantined=True
        require(self.inflight is None,"in-flight report quarantined")
        self.command(15,0,(self.slot<<24)|(self.dci<<16))
        self.command(10,0,self.slot<<24)
        self.d.dword(self.op,0)
        self.wait(lambda:self.d.u32(self.op+4)&1,"halt acknowledgement")
        evidence=self.d.withdraw()
        self.lease=None
        self.quarantined=False
        return evidence
