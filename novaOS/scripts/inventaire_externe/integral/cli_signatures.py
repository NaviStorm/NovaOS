"""Decode CLI type facts from ECMA-335 blobs, including TypeSpec and generic method signatures."""
from winmd import PRIMITIVES,get,packed,uint


def signature(md,index,mode):
    blob=md.blob(index)
    def type_ref(token,depth):
        if depth>32:
            raise ValueError("type nesting")
        tag=token&3
        if tag in (0,1):
            if tag==0:
                owner=md.owner(token>>2)
                if owner:
                    return ".".join(owner)
            return md.type_name(token)
        if tag==2:
            spec=md.blob(md.row(27,token>>2)[0])
            value,end=typ(spec,0,depth+1)
            if end!=len(spec):
                raise ValueError("trailing typespec")
            return value
        raise ValueError("invalid TypeDefOrRef")
    def typ(b,i,depth=0):
        if depth>32:
            raise ValueError("type nesting")
        code=uint(b,i,1)
        i+=1
        if code in PRIMITIVES:
            return PRIMITIVES[code],i
        if code in (15,16,29,69):
            sub,i=typ(b,i,depth+1)
            return sub+{15:"*",16:"&",29:"[]",69:" pinned"}[code],i
        if code in (17,18,19,30):
            n,i=packed(b,i)
            return (type_ref(n,depth+1) if code in (17,18) else ("!" if code==19 else "!!")+str(n)),i
        if code in (31,32):
            n,i=packed(b,i)
            sub,i=typ(b,i,depth+1)
            return ("modreq(" if code==31 else "modopt(")+type_ref(n,depth+1)+") "+sub,i
        if code==21:
            base,i=typ(b,i,depth+1)
            count,i=packed(b,i)
            args=[]
            for _ in range(count):
                a,i=typ(b,i,depth+1)
                args.append(a)
            return base+"<"+", ".join(args)+">",i
        if code==20:
            base,i=typ(b,i,depth+1)
            rank,i=packed(b,i)
            ns,i=packed(b,i)
            sizes=[]
            for _ in range(ns):
                n,i=packed(b,i)
                sizes.append(n)
            nl,i=packed(b,i)
            lower=[]
            for _ in range(nl):
                start=i
                n,i=packed(b,i)
                bits={1:7,2:14,4:29}[i-start]
                lower.append((n>>1)-(1<<(bits-1)) if n&1 else n>>1)
            return base+"[rank="+str(rank)+",sizes="+str(sizes)+",lower="+str(lower)+"]",i
        if code==27:
            inner,i=method(b,i,depth+1)
            return "fnptr("+inner+")",i
        raise ValueError("unsupported signature element "+hex(code))
    def method(b,i,depth):
        call=uint(b,i,1)
        i+=1
        arity=0
        if call&16:
            arity,i=packed(b,i)
        n,i=packed(b,i)
        ret,i=typ(b,i,depth+1)
        args=[]
        for _ in range(n):
            if i<len(b) and b[i]==65:
                args.append("...")
                i+=1
            arg,i=typ(b,i,depth+1)
            args.append(arg)
        return "CLI["+hex(call)+(" generic="+str(arity) if arity else "")+"] ("+", ".join(args)+") -> "+ret,i
    if mode=="field":
        if not blob or blob[0]!=6:
            raise ValueError("invalid field signature")
        val,end=typ(blob,1)
    else:
        val,end=method(blob,0,0)
    if end!=len(blob):
        raise ValueError("unconsumed signature")
    return val


def attributes(md):
    from collections import defaultdict
    values=defaultdict(dict)
    constructors={}
    for i in range(1,md.sizes[10]+1):
        parent,name,_=md.row(10,i)
        if md.string(name)!=".ctor" or parent&7 not in (0,1):
            continue
        row=md.row((2,1)[parent&7],parent>>3)
        constructors[(i<<3)|3]=(md.string(row[2]),md.string(row[1]))
    for rid in range(1,md.sizes[2]+1):
        owner=md.owner(rid)
        if not owner or not owner[1].endswith("Attribute"):
            continue
        first=md.row(2,rid)[5]
        end=md.row(2,rid+1)[5] if rid<md.sizes[2] else md.sizes[6]+1
        for mid in range(first,end):
            if md.string(md.row(6,mid)[3])==".ctor":
                constructors[(mid<<3)|2]=owner
    parent_tables=(6,4,1,2,8,9,10,0,14,23,20,17,26,27,32,35,38,39,40,42,44,43)
    for i in range(1,md.sizes[12]+1):
        parent,ctor,idx=md.row(12,i)
        ns,name=constructors.get(ctor,("",""))
        if ns not in ("Windows.Win32.Foundation.Metadata","Windows.Foundation.Metadata","System"):
            continue
        raw=md.blob(idx)
        if raw[:2]!=b"\x01\0":
            raise ValueError("invalid attribute prolog")
        dest=(parent_tables[parent&31],parent>>5)
        if name=="SupportedArchitectureAttribute" and len(raw)==8:
            flags=int.from_bytes(raw[2:6],"little")
            values[dest]["architecture_mask"]=flags
            values[dest]["architectures"]=[s for bit,s in [(1,"x86"),(2,"x86_64"),(4,"arm64")] if flags&bit]
        elif name in ("SupportedOSPlatformAttribute","DocumentationAttribute"):
            if raw[2]==255:
                continue
            n,p=packed(raw,2)
            val=get(raw,p,n).decode()
            if name=="SupportedOSPlatformAttribute":
                values[dest].setdefault("platform_requirements",[]).append(val)
            elif val.startswith("https://learn.microsoft.com/"):
                values[dest]["documentation"]=val
        elif name in ("ObsoleteAttribute","DeprecatedAttribute"):
            values[dest]["deprecated_flag"]=True
        elif name=="VersionAttribute" and ns=="Windows.Foundation.Metadata" and len(raw)==8:
            values[dest]["winrt_version_value"]=int.from_bytes(raw[2:6],"little")
    return values
