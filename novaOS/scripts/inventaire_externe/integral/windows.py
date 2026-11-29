"""Public members of ECMA-335 metadata, without loading the assemblies."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import sys
from zipfile import ZipFile
import struct

from corpus import Module, digest, file_hash, key, locked, manifest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from winmd import Metadata, get, packed, uint
from cli_signatures import attributes, signature

WINRT = "db06b51c2ebb743efb544d40e3064efa49f28d38"
WINRT_URL = "https://raw.githubusercontent.com/microsoft/windows-rs/"+WINRT+"/crates/libs/bindgen/default/Windows.winmd"


class PublicMetadata(Metadata):
    def __init__(self, pe):
        super().__init__(pe)
        sizes = self.sizes
        heaps = uint(self.data,6,1)
        s,b,g = (4 if heaps & flag else 2 for flag in (1,4,2))
        def ix(t):
            return 4 if sizes[t] >= 65536 else 2
        def ci(bits,*tables):
            return 4 if max(sizes[t] for t in tables) >= 1<<(16-bits) else 2
        td = ci(2,2,1,27)
        widths = {
            8:(2,2,s),9:(ix(2),td),10:(ci(3,2,1,26,6,27),s,b),
            11:(2,ci(2,4,8,23),b),12:(ci(5,6,4,1,2,8,9,10,0,14,23,20,17,26,27,32,35,38,39,40,42,44,43),ci(3,6,10),b),
            13:(ci(1,4,8),b),14:(2,ci(2,2,6,32),b),15:(2,4,ix(2)),16:(4,ix(4)),17:(b,),
            18:(ix(2),ix(20)),20:(2,s,td),21:(ix(2),ix(23)),23:(2,s,b),
            24:(2,ix(6),ci(1,20,23)),25:(ix(2),ci(1,6,10),ci(1,6,10)),26:(s,),27:(b,),
            28:(2,ci(1,4,6),s,ix(26)),29:(4,ix(4)),32:(4,2,2,2,2,4,b,s,s),
            35:(2,2,2,2,4,b,s,s,b),41:(ix(2),ix(2)),42:(2,2,ci(1,2,6),s)}
        pos,fmt = self.tables[6]
        pos += fmt.size*sizes[6]
        for table in sorted(t for t in sizes if t>6 and sizes[t]):
            if table not in widths:
                raise ValueError("unsupported table "+str(table))
            fmt=struct.Struct("<"+"".join("I" if n==4 else "H" for n in widths[table]))
            self.tables[table]=(pos,fmt)
            pos+=fmt.size*sizes[table]
        if pos>len(self.data):
            raise ValueError("truncated metadata")
        self.parents = dict(self.row(41,i) for i in range(1,sizes[41]+1))

    @lru_cache(maxsize=64000)
    def owner(self,rid):
        flags,ni,ns,*_ = self.row(2,rid)
        name = self.string(ni)
        if rid in self.parents:
            parent = self.owner(self.parents[rid])
            return (parent[0],parent[1]+"."+name) if parent and flags&7 in (2,4,7) else None
        if flags&7==1 and ns:
            return self.string(ns),name
        return None

    def blob(self,index):
        size,pos=packed(self.blobs,index)
        return get(self.blobs,pos,size)

    def constant(self,t,raw):
        formats={2:"?",3:"H",4:"b",5:"B",6:"h",7:"H",8:"i",9:"I",10:"q",11:"Q",12:"f",13:"d"}
        if t in formats:
            return repr(struct.unpack("<"+formats[t],raw)[0])
        if t==14:
            return raw.decode("utf-16-le",errors="backslashreplace")
        return None


def scan(pe, assembly, edition, url):
    data=PublicMetadata(pe)
    mods={}
    exp=Counter()
    omitted=defaultdict(Counter)
    source=digest(pe)
    def add(ns,owner,kind,name,decl="",**facts):
        mod=mods.setdefault(ns,None)
        if mod is None:
            mod=mods[ns]=Module("Microsoft",edition,ns,"metadata",url,source)
            mod.meta["assembly"]=assembly
        ident=key("ms.cli",assembly,ns,owner,kind,name,facts.get("overload"))
        label=(owner+"." if owner else "")+name
        current=mod.records.get(ident)
        if current:
            variant=[decl,{k:v for k,v in facts.items() if v not in (None,"",[],{})}]
            primary=[current[3],{k:v for k,v in current[4].items() if k!="variants"}]
            if variant != primary and variant not in current[4].get("variants",[]):
                current[4].setdefault("variants",[]).append(variant)
            mod.repeated+=1
        else:
            mod.add(ident,label,kind,decl,**facts)
        exp[ns]+=1
    attrs=attributes(data)
    def declaration(index,kind):
        try:
            return signature(data,index,kind)
        except ValueError as exc:
            if not str(exc).startswith("unsupported signature"):
                raise
            return ""
    constants={}
    for i in range(1,data.sizes[11]+1):
        typ,parent,idx=data.row(11,i)
        if parent&3==0:
            constants[parent>>2]=data.constant(typ,data.blob(idx))
    # Include events and properties when a public accessor exists.
    public_accessors=set()
    for i in range(1,data.sizes[24]+1):
        _,mid,assoc=data.row(24,i)
        if data.row(6,mid)[2]&7==6:
            public_accessors.add((23 if assoc&1 else 20,assoc>>1))
    for mapt,kindt,kind in ((18,20,"event"),(21,23,"property")):
        for i in range(1,data.sizes[mapt]+1):
            rid,first=data.row(mapt,i)
            end=data.row(mapt,i+1)[1] if i<data.sizes[mapt] else data.sizes[kindt]+1
            owner=data.owner(rid)
            if owner:
                for j in range(first,end):
                    if (kindt,j) in public_accessors:
                        _,ni,idx=data.row(kindt,j)
                        sig=declaration(idx,kind) if kind=="property" else data.type_name(idx) if idx&3 in (0,1) else ""
                        add(*owner,kind,data.string(ni),sig,**attrs.get((kindt,j),{}))
    for rid in range(1,data.sizes[2]+1):
        owner=data.owner(rid)
        if not owner:
            continue
        ns,typ=owner
        flags,_,_,extends,fields,methods=data.row(2,rid)
        endf,endm=(data.row(2,rid+1)[-2:] if rid<data.sizes[2] else (data.sizes[4]+1,data.sizes[6]+1))
        base=data.type_name(extends) if extends and extends&3 in (0,1) else ""
        kind="interface" if flags&32 else {"System.Enum":"enum","System.ValueType":"struct","System.MulticastDelegate":"delegate"}.get(base,"class")
        add(ns,"",kind,typ,base_type=base,**attrs.get((2,rid),{}))
        for i in range(fields,endf):
            fl,ni,idx=data.row(4,i)
            if fl&7==6:
                add(ns,typ,"constant" if fl&64 else "field",data.string(ni),declaration(idx,"field"),value=constants.get(i),**attrs.get((4,i),{}))
        method_counts=Counter(data.string(data.row(6,i)[3]) for i in range(methods,endm) if data.row(6,i)[2]&7==6)
        for i in range(methods,endm):
            _,_,fl,ni,idx,first=data.row(6,i)
            if fl&7!=6:
                continue
            name=data.string(ni)
            sig=declaration(idx,"method")
            endp=data.row(6,i+1)[5] if i<data.sizes[6] else data.sizes[8]+1
            params=[(seq,data.string(k)) for _,seq,k in (data.row(8,j) for j in range(first,endp)) if seq]
            # Unsupported overloaded signatures retain an edition-local fingerprint.
            overload=(sig or (edition+":"+digest(data.blob(idx)))) if method_counts[name]>1 else ""
            add(ns,typ,"method",name,sig, parameters=[n for _,n in sorted(params)], overload=overload,**attrs.get((6,i),{}))
    data.owner.cache_clear()
    return [m.finish(exp[ns],omitted[ns]) for ns,m in mods.items()]


def run(cache):
    package=cache/"winmd-71.0.45-preview.nupkg"
    url,_=locked(package)
    allmods=[]
    with ZipFile(package) as z:
        for member in sorted(n for n in z.namelist() if n.endswith(".winmd")):
            allmods.extend(scan(z.read(member),member,"71.0.45-preview",url))
    rt=cache/"Windows.winmd"
    allmods.extend(scan(rt.read_bytes(),rt.name,"windows-rs 0.58.0",WINRT_URL))
    manifest("windows",allmods,winrt_sha256=file_hash(rt),scope="ECMA-335 public metadata; declared architecture attributes retained; missing attributes imply no verified target")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    run(parser.parse_args().cache)
