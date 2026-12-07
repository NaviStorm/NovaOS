"""Serveurs DHCP et DNS du lien AF_UNIX privé de QEMU. Aucun socket IP hôte."""
import ipaddress
import struct
import time
from config_console import Dialogue
from pair_config import pcap, record
from pair_ipv4 import LOCAL, PEER, Pair, receive
from pair_udp import packet

def ip(s):
    return ipaddress.ip_address(s).packed

def option4(k, data):
    return bytes([k, len(data)]) + data

def option6(k, data):
    return struct.pack("!HH", k, len(data)) + data

def parse4(b):
    pos, options = 240, {}
    while b[pos] != 255:
        if b[pos] == 0:
            pos += 1
            continue
        k, size = b[pos:pos+2]
        options[k] = b[pos+2:pos+2+size]
        pos += 2+size
    return options

def parse6(b):
    result = {}
    while b:
        k, n = struct.unpack_from("!HH", b)
        if n > len(b)-4:
            raise ValueError("DHCPv6 TLV")
        result[k] = b[4:4+n]
        b = b[4+n:]
    return result

def seconds(n):
    return struct.pack("!I", n)

class AutoPeer(Pair):
    def __init__(self,*args):
        super().__init__(*args)
        self.initial = set()
        self.renewed = {}
        self.released = set()
        self.deny4 = False
        self.deny6 = False
        self.rebound=set()
        self.counts = {}

    def ipv4(self, data, inject):
        o = parse4(data)
        kind = o[53][0]
        if kind == 7:
            self.released.add(4)
            return
        if self.deny4:
            return
        address=ip("192.0.2.1" if 4 in self.released else "192.0.2.4")
        renew = data[12:16] != bytes(4)
        if kind==3 and not renew and o.get(50)!=address:raise ValueError("DHCPv4 adresse demandée")
        if renew and data[12:16]!=address:raise ValueError("DHCPv4 ciaddr")
        life = 9 if renew else 90
        b = bytearray(240)
        b[:4] = bytes([2,1,6,0])
        b[4:8] = data[4:8]
        b[10:12] = data[10:12]
        b[16:20] = address
        b[28:34] = LOCAL
        b[236:240] = bytes.fromhex("63825363")
        b += option4(53,bytes([2 if kind == 1 else 5]))
        b += option4(54,ip("192.0.2.2")) + option4(1,ip("255.255.255.248"))
        b += option4(51,seconds(life)) + option4(58,seconds(life//2)) + option4(59,seconds(life*7//8))
        b += option4(3,ip("192.0.2.3")) + option4(121, bytes([24,198,51,100])+ip("192.0.2.3"))
        b += option4(6,ip("192.0.2.2")) + bytes([255])
        dst = LOCAL if renew else b"\xff"*6
        dest = address if renew else b"\xff"*4
        def send(body):
            inject(packet(PEER,dst,ip("192.0.2.2"),dest,67,68,body))
        if kind == 1 and 4 not in self.initial:
            bad = bytearray(b)
            bad[19] = 99
            send(bad)
        if kind==3 and not renew and 4 in self.released:
            self.rebound.add(4)
        send(b)
        if kind == 3:
            self.initial.add(4)
            if renew:
                self.renewed[4] = time.monotonic()
                self.deny4 = True

    def ipv6(self, data, inject):
        kind = data[0]
        if self.deny6:return
        address=ip("2001:db8:1::1" if 6 in self.released else "2001:db8:1::4")
        o = parse6(data[4:])
        server_id=b"\x00\x02\x00\x00\x00\x09NovaOS-lab"
        if kind==8:
            if o.get(2)!=server_id:raise ValueError("RELEASE DUID")
            body=bytes([7])+data[1:4]+option6(1,o[1])+option6(2,server_id)+option6(13,b"\x00\x00")
            inject(packet(PEER,LOCAL,ip("fe80::2"),ip("fe80::5054:ff:fe12:3456"),547,546,body))
            self.released.add(6)
            return
        if kind in (3,5) and o.get(2)!=server_id:raise ValueError("DUID serveur non reflété")
        if kind!=1 and parse6(o[3][12:])[5][:16]!=address:raise ValueError("DHCPv6 IAADDR demandée")
        life=9 if kind==5 else 90
        ia = o[3][:4] + seconds(life//2) + seconds(life*7//8)
        ia += option6(5,address+seconds(life)+seconds(life))
        body = bytes([2 if kind==1 else 7])+data[1:4]
        body += option6(1,o[1]) + option6(2,server_id)
        body += option6(3,ia)+option6(23,ip("2001:db8:1::2"))
        pd=o[25][:4]+seconds(life//2)+seconds(life*7//8)
        delegation=bytes([56])+ip("2001:db8:100::")
        if kind!=1 and parse6(o[25][12:])[26][8:]!=delegation:raise ValueError("IAPREFIX demandé")
        pd+=option6(26,seconds(life)+seconds(life)+delegation)
        body+=option6(25,pd)
        def send(b):
            inject(packet(PEER,LOCAL,ip("fe80::2"),ip("fe80::5054:ff:fe12:3456"),547,546,b))
        if kind==1 and 6 not in self.initial:
            bad=bytearray(body)
            bad[1]^=1
            send(bad)
        send(body)
        if kind in (3,5,6):
            self.initial.add(6)
            if kind==3 and 6 in self.released:self.rebound.add(6)
            if kind==5:
                self.deny6=True
                self.renewed[6]=time.monotonic()

    def dns(self,sip,dip,src,dst,sport,b,inject):
        p=12
        labels=[]
        while b[p]:
            n=b[p]
            labels.append(b[p+1:p+1+n].decode("ascii"))
            p+=1+n
        name=".".join(labels)
        typ,cls=struct.unpack_from("!HH",b,p+1)
        if cls!=1 or typ not in (1,28) or p+5!=len(b):
            raise ValueError("question DNS inattendue")
        key=(name,typ,dip)
        self.counts[key]=self.counts.get(key,0)+1
        if name=="timeout.test" or (name=="failover.test" and dip==ip("192.0.2.2")):
            return
        missing=name=="missing.test"
        header=b[:2]+struct.pack("!5H",0x8183 if missing else 0x8180,1,int(not missing),0,0)
        data=ip("203.0.113.42" if typ==1 else "2001:db8:42::2a")
        result=header+b[12:]
        if not missing:
            result+=b"\xc0\x0c"+struct.pack("!HHIH",typ,1,2 if name=="short.test" else 60,len(data))+data
        if name=="alias.test":
            target=b"\x04node\x04test\x00"
            result=header+b[12:]+b"\xc0\x0c"+struct.pack("!HHIH",5,1,7,len(target))+target
        if name=="truncated.test":result=b[:2]+struct.pack("!5H",0x8380,1,0,0,0)+b[12:]
        def send(d):
            inject(packet(dst,src,dip,sip,53,sport,d))
        if name=="node.test" and self.counts[key]==1:
            wrong=bytearray(result);wrong[0]^=1;wrong[-1]^=1;send(wrong)
        send(result)

    def run(self):
        try:
            with self.sock.makefile("rb") as stream, pcap(self.out/"pair.pcap.gz") as capture:
                def inject(frame):
                    record(capture,frame)
                    self.sock.sendall(struct.pack("!I",len(frame))+frame)
                    self.rx_seul+=1
                while (f:=receive(stream)) is not None:
                    record(capture,f);self.frames+=1;self.octets+=len(f)
                    if f[12:14]==b"\x08\x00":
                        off,sip,dip=34,f[26:30],f[30:34]
                    elif f[12:14]==b"\x86\xdd":
                        off,sip,dip=54,f[22:38],f[38:54]
                    else:
                        raise ValueError("EtherType inattendu")
                    sport,dport,size,_=struct.unpack_from("!4H",f,off)
                    data=f[off+8:off+size]
                    if (sport,dport)==(68,67): self.ipv4(data,inject)
                    elif (sport,dport)==(546,547): self.ipv6(data,inject)
                    elif dport==53: self.dns(sip,dip,f[6:12],f[:6],sport,data,inject)
                    else: raise ValueError("port inattendu")
        except Exception as e:
            self.error=repr(e)

class AutoDialogue(Dialogue):
    steps=(
        ("netctl show","DHCP"),
        ("netctl lease 4","bound 192.0.2.4"),
        ("netctl lease 6","bound 2001:db8:1::4"),
        ("netctl route show","198.51.100.0/24 via 192.0.2.3"),
        ("netctl dns show","2001:db8:1::2"),
        ("netctl prefix 6","IA_PD 2001:db8:100::/56"),
        ("resolve node.test A","203.0.113.42"),
        ("netctl resolve node.test A","203.0.113.42"),
        ("netctl dns set 2001:db8:1::2","DNS static OK"),
        ("resolve node.test AAAA","2001:db8:42::2a"),
        ("resolve node.test A","203.0.113.42"),
        ("netctl dns set 192.0.2.2 2001:db8:1::2","DNS static OK"),
        ("resolve failover.test AAAA","2001:db8:42::2a"),
        ("resolve short.test A","203.0.113.42"),
        ("resolve short.test A","203.0.113.42"),
        ("resolve alias.test A","203.0.113.42 TTL"),
        ("resolve missing.test A","errno 41"),
        ("resolve truncated.test A","errno 43"),
        ("resolve timeout.test A","errno 8"),
        ("netctl dns set 203.0.113.99","errno 5"),
        ("netctl dns show","DNS static 192.0.2.2"),
        ("netctl dns auto","DNS DHCP OK"),
        ("netctl release 4","DHCPv4"),
        ("netctl release 6","DHCPv6"),
        ("netctl lease 4","static 192.0.2.1"),
        ("netctl lease 6","static 2001:db8:1::1"),
        ("netctl renew 4","DHCPv4"),
        ("netctl renew 6","DHCPv6"),
        ("netctl lease 4","bound 192.0.2.1"),
        ("netctl lease 6","bound 2001:db8:1::1"),
        ("netctl renew 6","DHCPv6"),
        ("netctl renew 4","DHCPv4"),
        ("netctl lease 4","discover 192.0.2.1"),
        ("netctl lease 6","discover 2001:db8:1::1"),
        ("netctl prefix 6","No delegated prefix"),
        ("netctl dns show","No DNS server"),
        ("resolve node.test A","errno 44"),
        ("netctl --help","netctl"),
        ("resolve --version","resolve"),
        ("export LANG=fr",""),
        ("netctl lease 4","découverte 192.0.2.1"),
        ("netctl prefix 6","Aucun préfixe délégué"),
        ("netctl dns show","Aucun serveur DNS"),
        ("resolve node.test AAAA","errno 44"),
        ("man resolve","Résoudre un nom DNS"),
        ("netctl --help","Consulter ou configurer"),
        ("exit",""),
    )
    def __init__(self,script,peer):
        super().__init__(script)
        self.peer=peer
        self.short=None
    def advance(self,console):
        if self.sent==0 and self.peer.initial!={4,6}: return
        if self.sent<len(self.steps):
            cmd=self.steps[self.sent][0]
            prev=self.steps[self.sent-1][0] if self.sent else ""
            if cmd==prev=="resolve short.test A":
                if self.short is None:self.short=time.monotonic()
                if time.monotonic()-self.short<3.2:return
            if cmd=="netctl lease 4" and prev=="netctl release 6" and self.peer.released!={4,6}:return
            if cmd=="netctl lease 4" and prev=="netctl renew 6" and self.peer.rebound!={4,6}:return
            if cmd=="netctl lease 4" and prev=="netctl renew 4":
                if self.peer.renewed.keys()!={4,6} or time.monotonic()-max(self.peer.renewed.values())<11:return
        super().advance(console)

    def check_response(self,data):
        command,expected=self.steps[self.sent-1]
        if expected and expected.startswith("errno "):
            body=data.partition(b"\n")[2].decode(errors="replace")
            code=expected.split()[1]
            if f"({code})" not in body:raise ValueError(f"{command}: {body[:200]}")
            self.seen.append(command)
        else:
            super().check_response(data)
