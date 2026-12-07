"""Read WinMD facts from published Microsoft metadata (ECMA-335 II.22–24).

Inspect public top-level types and public methods. No assembly is loaded or executed.
"""
from collections import Counter, defaultdict
from pathlib import Path
import struct
from zipfile import ZipFile


def get(data, offset, size):
    if offset < 0 or size < 0 or offset+size > len(data):
        raise ValueError("WinMD range outside input")
    return data[offset:offset+size]


def uint(data, offset, size):
    return int.from_bytes(get(data,offset,size),"little")


def streams(pe):
    if get(pe,0,2)!=b"MZ":
        raise ValueError("invalid PE")
    pos=uint(pe,60,4)
    if get(pe,pos,4)!=b"PE\x00\x00":
        raise ValueError("invalid PE header")
    count=uint(pe,pos+6,2)
    opt=pos+24
    magic=uint(pe,opt,2)
    if magic not in (0x10b,0x20b):
        raise ValueError("invalid optional header")
    section_header=opt+uint(pe,pos+20,2)
    regions=[]
    for i in range(count):
        row=get(pe,section_header+40*i,40)
        rva,raw_size,raw_offset=struct.unpack_from("<III",row,12)
        regions.append((rva,raw_size,raw_offset))
    def rva_slice(address,size):
        matches=[off+address-start for start,length,off in regions
                 if start<=address and address+size<=start+length]
        if len(matches)!=1:
            raise ValueError("ambiguous PE section")
        return get(pe,matches[0],size)
    directory=opt+(96 if magic==0x10b else 112)+14*8
    cli=rva_slice(uint(pe,directory,4),0x48)
    md=rva_slice(uint(cli,8,4),uint(cli,12,4))
    if get(md,0,4)!=b"BSJB":
        raise ValueError("missing CLI metadata")
    pos=(16+uint(md,12,4)+3)&~3
    count=uint(md,pos+2,2)
    pos+=4
    out={}
    for _ in range(count):
        off,length=struct.unpack("<II",get(md,pos,8))
        end=md.index(b"\0",pos+8,min(len(md),pos+40))
        name=md[pos+8:end].decode("ascii")
        if name in out:
            raise ValueError("duplicate CLI stream")
        out[name]=get(md,off,length)
        pos=(end+4)&~3
    return out


def packed(data,i):
    first=uint(data,i,1)
    if first<128:
        return first,i+1
    if first<192:
        return ((first&63)<<8)|uint(data,i+1,1),i+2
    if first<224:
        return ((first&31)<<24)|int.from_bytes(get(data,i+1,3),"big"),i+4
    raise ValueError("invalid compressed integer")


PRIMITIVES={1:"void",2:"bool",3:"char16",4:"i8",5:"u8",6:"i16",7:"u16",8:"i32",9:"u32",
            10:"i64",11:"u64",12:"f32",13:"f64",14:"string",22:"typedref",24:"intptr",
            25:"uintptr",28:"object"}


class Metadata:
    def __init__(self,pe):
        parts=streams(pe)
        self.strings=parts["#Strings"]
        self.blobs=parts["#Blob"]
        self.data=parts["#~"]
        size_flags=uint(self.data,6,1)
        valid=uint(self.data,8,8)
        pos=24
        self.sizes=Counter()
        for table in range(64):
            if valid & (1<<table):
                self.sizes[table]=uint(self.data,pos,4)
                pos+=4
        if any(self.sizes[t] for t in (3,5,7)):
            raise ValueError("unoptimized metadata pointers")
        heap=lambda flag:4 if size_flags & flag else 2
        index=lambda table:4 if self.sizes[table]>=65536 else 2
        coded=lambda bits,*tables:4 if max(self.sizes[t] for t in tables)>=1<<(16-bits) else 2
        s,b,g=heap(1),heap(4),heap(2)
        self.tables={}
        for table,widths in ((0,(2,s,g,g,g)),(1,(coded(2,0,26,35,1),s,s)),
                             (2,(4,s,s,coded(2,2,1,27),index(4),index(6))),
                             (4,(2,s,b)),(6,(4,2,2,s,b,index(8)))):
            fmt=struct.Struct("<"+"".join("I" if n==4 else "H" for n in widths))
            self.tables[table]=(pos,fmt)
            pos+=fmt.size*self.sizes[table]
        if pos>len(self.data):
            raise ValueError("truncated CLI tables")

    def row(self,table,rid):
        if not 1<=rid<=self.sizes[table]:
            raise ValueError("invalid metadata row")
        start,fmt=self.tables[table]
        return fmt.unpack_from(self.data,start+fmt.size*(rid-1))

    def string(self,index):
        if index>=len(self.strings):
            raise ValueError("invalid CLI string index")
        return self.strings[index:self.strings.index(b"\0",index)].decode("utf-8")

    def type_name(self,coded):
        tag=coded&3
        if tag not in (0,1):
            raise ValueError("unsupported TypeSpec")
        row=self.row((2,1)[tag],coded>>2)
        return ".".join(filter(None,(self.string(row[2]),self.string(row[1]))))

    def signature(self,index):
        size,start=packed(self.blobs,index)
        data=get(self.blobs,start,size)
        def decode(pos,depth=0):
            if depth>32:
                raise ValueError("type nesting")
            code=uint(data,pos,1)
            pos+=1
            if code in PRIMITIVES:
                return PRIMITIVES[code],pos
            if code in (15,16,29):
                subtype,pos=decode(pos,depth+1)
                suffix={15:"*",16:"&",29:"[]"}[code]
                return subtype+suffix,pos
            if code in (17,18):
                typ,pos=packed(data,pos)
                return self.type_name(typ),pos
            if code in (31,32):
                typ,pos=packed(data,pos)
                subtype,pos=decode(pos,depth+1)
                return ("modreq" if code==31 else "modopt")+"("+self.type_name(typ)+") "+subtype,pos
            raise ValueError("unsupported signature element "+hex(code))
        calling=uint(data,0,1)
        if calling&16:
            raise ValueError("generic method outside extraction profile")
        count,pos=packed(data,1)
        ret,pos=decode(pos)
        params=[]
        for _ in range(count):
            param,pos=decode(pos)
            params.append(param)
        if pos!=len(data):
            raise ValueError("unconsumed signature")
        return f"CLI[{calling:#x}] ({', '.join(params)}) -> {ret}"

    def scan(self,expected):
        counts=defaultdict(Counter)
        matched=defaultdict(set)
        omitted=Counter()
        for rid in range(1,self.sizes[2]+1):
            flags,name_index,ns_index,_,fields,methods=self.row(2,rid)
            if flags&7!=1:
                continue
            name,namespace=self.string(name_index),self.string(ns_index)
            if not namespace:
                continue
            if rid<self.sizes[2]:
                last_fields,last_methods=self.row(2,rid+1)[-2:]
            else:
                last_fields,last_methods=self.sizes[4]+1,self.sizes[6]+1
            count=counts[namespace]
            count["types"]+=1
            for field in range(fields,last_fields):
                if self.row(4,field)[0]&7==6:
                    count["fields"]+=1
            for method in range(methods,last_methods):
                _,_,flags,sig_name,index,_=self.row(6,method)
                if flags&7!=6:
                    continue
                label=self.string(sig_name)
                count["methods"]+=1
                slug=(label if name=="Apis" else name+"-"+label).lower()
                if slug not in expected:
                    continue
                try:
                    sig=self.signature(index)
                except ValueError as error:
                    if not str(error).startswith(("unsupported signature","unsupported TypeSpec","generic method")):
                        raise
                    omitted[slug]+=1
                    continue
                symbol=label if name=="Apis" else name+"."+label
                matched[slug].add((namespace,symbol,sig))
        return counts,matched,omitted


def inspect(package, docs):
    expected=set().union(*docs.values())
    matched=defaultdict(set)
    unresolved=Counter()
    modules=[]
    with ZipFile(package) as source:
        members=[i for i in source.infolist() if i.filename.endswith(".winmd")]
        if not members or len({i.filename for i in members})!=len(members):
            raise ValueError("missing or duplicate WinMD assemblies")
        for info in members:
            if info.file_size>64*1024*1024 or Path(info.filename).name!=info.filename:
                raise ValueError("unexpected WinMD assembly")
            counts,facts,gaps=Metadata(source.read(info)).scan(expected)
            modules.extend(dict(assembly=info.filename,namespace=ns,**{k:v[k] for k in ("types","fields","methods")})
                           for ns,v in counts.items())
            unresolved.update(gaps)
            for k,values in facts.items():
                matched[k].update(values)
    return modules,matched,unresolved
