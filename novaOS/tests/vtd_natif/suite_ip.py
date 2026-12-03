# SPDX-License-Identifier: MIT
"""Pair privé et relecture du PCAP sans codecs Rust. Aucun socket IP hôte."""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ethernet_v1"))
from pair_ipv4 import LOCAL, PEER, checksum
from pair_socle import discover, echo
from pair_tcp import addresses, parse, packet as tcp
from pair_udp import packet as udp
from pair_auto import ip, option4, option6, parse4, parse6, seconds

ETAPES = ("arp", "ndp", "echo6", "socket4", "socket6") + tuple(
    op+v for v in ("4", "6") for op in ("offre", "bail", "dns", "syn", "donnees", "fin"))


def verifier(ok, motif):
    if not ok:
        raise ValueError(motif)


def datagramme(f, v):
    if v == 4:
        verifier(f[12:15] == bytes.fromhex("080045") and f[23] == 17 and
                 not checksum(f[14:34]) and not int.from_bytes(f[20:22], "big") & ~0x4000, "IPv4")
        src, dst = f[26:30], f[30:34]
        fin = 14 + int.from_bytes(f[16:18], "big")
        u = f[34:fin]
    else:
        verifier(f[12:14] == bytes.fromhex("86dd") and f[14] >> 4 == 6 and f[20] == 17, "IPv6")
        src, dst = f[22:38], f[38:54]
        fin = 54 + int.from_bytes(f[18:20], "big")
        u = f[54:fin]
    a,b,n,s = struct.unpack_from("!4H", u)
    verifier(fin <= len(f) and not any(f[fin:]) and n == len(u) and s and
             not checksum(src+dst+struct.pack("!BBH",0,17,n)+u), "UDP")
    return src,dst,a,b,u[8:]


def bail(v, b, offre):
    local, distant = addresses(v)
    if v == 4:
        o = parse4(b)
        verifier(b[:3] == bytes([1,1,6]) and b[10:12]==bytes(2) and b[28:34] == LOCAL and
                 b[236:240] == bytes.fromhex("63825363") and o[53] == bytes([1 if offre else 3])
                 and (offre or (o[50],o[54]) == (local,distant)), "choix DHCP4")
        r=bytearray(240)
        r[:3]=bytes([2,1,6])
        r[4:8]=b[4:8]
        r[16:20]=local
        r[28:34]=LOCAL
        r[236:240]=b[236:240]
        r+=option4(53,bytes([2 if offre else 5]))+option4(54,distant)
        r+=option4(1,ip("255.255.255.248"))+option4(51,seconds(120))
        r+=option4(58,seconds(60))+option4(59,seconds(100))+option4(6,distant)+bytes([255])
        return udp(PEER,LOCAL,distant,local,67,68,bytes(r))
    o=parse6(b[4:])
    serveur=bytes.fromhex("000200000009")+b"NovaOS-lab"
    verifier(b[0]==(1 if offre else 3) and (offre or (o[2]==serveur and
             parse6(o[3][12:])[5][:16]==local)), "choix DHCP6")
    timers=seconds(60)+seconds(100)
    durees=seconds(120)*2
    r=bytes([2 if offre else 7])+b[1:4]+option6(1,o[1])+option6(2,serveur)
    r+=option6(3,o[3][:4]+timers+option6(5,local+durees))+option6(23,distant)
    r+=option6(25,o[25][:4]+timers+option6(26,durees+bytes([56])+ip("2001:db8:100::")))
    return udp(PEER,LOCAL,ip("fe80::2"),ip("fe80::5054:ff:fe12:3456"),547,546,r)


def repondre(f, precedentes):
    e=ETAPES[len(precedentes)]
    v=4 if e=="arp" or e.endswith("4") else 6
    a,b=addresses(v)
    verifier(f[6:12]==LOCAL, "source Ethernet")
    if e in ("arp","ndp"):
        verifier(f==discover(LOCAL,PEER,a,b,False),e)
        return discover(PEER,LOCAL,b,a,True)
    if e=="echo6":
        verifier(len(f)==66 and f==echo(LOCAL,PEER,a,b,False,0x4e56,1,f[62:]),e)
        return echo(PEER,LOCAL,b,a,True,0x4e56,1,f[62:])
    if e.startswith(("syn","donnees","fin")):
        famille,port,seq,ack,flags,_,data=parse(f)
        verifier((famille,port)==(v,42101), "tuple TCP")
        isn=0x57400000+v
        if e.startswith("syn"):
            verifier(flags==2 and not data and ack==0,"SYN")
            return tcp(v,port,isn,seq+1,18)
        debut=parse(precedentes[-1 if e.startswith("donnees") else -2])[2]
        if e.startswith("donnees"):
            verifier(seq==(debut+1)&0xffffffff and ack==isn+1 and flags in (16,24) and len(data)==4,"flux TCP")
            return tcp(v,port,isn+1,seq+4,17,data)
        verifier(seq==(debut+5)&0xffffffff and ack==isn+6 and flags==17 and not data,"FIN")
        return tcp(v,port,isn+6,seq+1,16)
    src,dst,sport,dport,data=datagramme(f,v)
    if e.startswith(("offre","bail")):
        attendu=(bytes(4),bytes([255])*4,68,67,bytes([255])*6) if v==4 else (
            ip("fe80::5054:ff:fe12:3456"),ip("ff02::1:2"),546,547,bytes.fromhex("333300010002"))
        verifier((src,dst,sport,dport,f[:6])==attendu,"tuple DHCP")
        if e.startswith("bail"):
            dernier=datagramme(precedentes[-1],v)[-1]
            xid=slice(4,8) if v==4 else slice(1,4)
            verifier(data[xid]==dernier[xid],"transaction DHCP")
        return bail(v,data,e.startswith("offre"))
    verifier((src,dst,f[:6])==(a,b,PEER),"adresses du pair")
    if e.startswith("socket"):
        verifier((sport,dport,data)==(42001,43000,("NovaOS socket IPv%d"%v).encode()),"socket SDK")
    else:
        q=bytes.fromhex("0470656572047465737400")+struct.pack("!HH",1 if v==4 else 28,1)
        verifier((sport,dport)==(49168,53) and data[4:12]==bytes.fromhex("0001000000000000") and data[12:]==q,"DNS")
        data=data[:2]+bytes.fromhex("81800001000100000000")+q+bytes.fromhex("c00c")+q[-4:]+struct.pack("!IH",60,len(b))+b
    return udp(PEER,LOCAL,b,a,dport,sport,data)


def verifier_echange(capture):
    verifier(len(capture)==2*len(ETAPES),"nombre de trames")
    for i,e in enumerate(ETAPES):
        verifier(repondre(capture[2*i],capture[:2*i:2])==capture[2*i+1],e)
