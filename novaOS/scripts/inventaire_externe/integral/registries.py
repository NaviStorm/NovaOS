"""Khronos registries and installed GIR namespaces, all declaration nodes in scope."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

from corpus import Module, OUT, file_hash, key, locked, manifest
import json

GL_REV = "6af574a14089ccfee87efe230ebcdd8742859813"
CORE = "{http://www.gtk.org/introspection/core/1.0}"
C = "{http://www.gtk.org/introspection/c/1.0}"
GIR_KINDS = set("alias bitfield callback class constant constructor enumeration field function function-inline function-macro interface member method method-inline property record signal union virtual-method".split())


def spelling(elem):
    if elem is None:
        return ""
    return " ".join("".join(elem.itertext()).split())


def registry(path):
    name,_,revision=path.stem.partition("-")
    edition=revision or {"vk":"1.3.296","cl":"3.0.16"}.get(name,GL_REV)
    source=json.loads((OUT/"inputs.lock.json").read_bytes())[path.name]
    if file_hash(path)!=source["sha256"]:
        raise ValueError("registry checksum")
    url=source["url"]
    mod=Module("Khronos",edition,{"vk":"Vulkan","cl":"OpenCL"}.get(name,name.upper()),"registry",url,file_hash(path))
    root=ET.parse(path).getroot()
    declarations=defaultdict(list)
    def put(kind,label,decl="",**facts):
        if label:
            data=[decl,{k:v for k,v in facts.items() if v}]
            if data not in declarations[kind,label]:
                declarations[kind,label].append(data)
    for t in root.findall("types/type"):
        label=t.get("name") or t.findtext("name")
        put("type",label,category=t.get("category"),alias=t.get("alias"),requires=t.get("requires"),api=t.get("api"))
        for m in t.findall("member"):
            if label and m.findtext("name"):
                put("field",label+"."+m.findtext("name"),ctype=m.findtext("type"),array=m.get("len"),optional=m.get("optional"))
    for c in root.findall("commands/command"):
        proto=c.find("proto")
        label=c.get("name") or c.findtext("proto/name")
        args=[spelling(x) for x in c.findall("param")]
        decl=(spelling(proto)+"("+", ".join(args)+")") if proto is not None else ""
        put("command",label,decl,parameters=args,returns=c.findtext("proto/type") or c.findtext("proto/ptype"),
            success=c.get("successcodes"),errors=c.get("errorcodes"),alias=c.get("alias") or c.findtext("alias"),api=c.get("api"))
    for e in root.findall("enums/enum"):
        put("enum",e.get("name"),**{k:e.get(k) for k in ("value","alias","bitpos","type","api")})
    gates=defaultdict(list)
    for f in root.findall("feature")+root.findall("extensions/extension"):
        for action in list(f):
            if action.tag not in ("require","remove"):
                continue
            guard={k:v for k,v in f.attrib.items() if k in ("api","name","number","supported","platform","depends","protect","provisional")}
            guard.update({"block_"+k:v for k,v in action.attrib.items() if k in ("api","profile","depends","extension","feature")})
            guard["action"]=action.tag
            for e in list(action):
                label=e.get("name")
                if not label or e.tag not in ("type","enum","command"):
                    continue
                if e.tag=="enum" and any(k in e.attrib for k in ("value","alias","bitpos","offset")):
                    put("enum",label,**{k:e.get(k) for k in ("value","alias","bitpos","offset","extnumber","extends","dir","api")})
                if guard not in gates[e.tag,label]:
                    gates[e.tag,label].append(guard)
    for (kind,label),variants in sorted(declarations.items()):
        decl,facts=variants[0]
        mod.add(key("khr",name,kind,label),label,kind,decl,variants=variants[1:],availability=gates.get((kind,label)),**facts)
    return mod.finish(len(declarations))


def gir(path):
    root=ET.parse(path).getroot()
    ns=root.find(CORE+"namespace")
    name,edition=ns.attrib["name"],ns.attrib["version"]
    parts=path.resolve().parts
    package=parts[parts.index("Cellar")+1:parts.index("Cellar")+3] if "Cellar" in parts else ()
    reference="https://gitlab.gnome.org/GNOME/gobject-introspection"
    if package:
        reference="https://formulae.brew.sh/formula/"+package[0]
    mod=Module("GObject Introspection",edition,name,"installed GIR",reference,file_hash(path))
    if package:
        mod.meta["package_release"]=" ".join(package)
    mod.meta["input"]=path.name
    mod.meta["libraries"]=ns.get("shared-library","")
    mod.meta["packages"]=[n.get("name") for n in root.findall(CORE+"package")]
    def ctype(container):
        if container is None:
            return None
        for t in list(container):
            if t.tag in (CORE+"type",CORE+"array"):
                return t.get(C+"type") or t.get("name")
        return None
    def visit(node,owners):
        for n in node:
            kind=n.tag.split("}")[-1]
            if kind not in GIR_KINDS or n.get("private")=="1":
                continue
            label=n.get("name")
            if not label:
                continue
            path=owners+[label]
            symbol=n.get(C+"identifier") or n.get(C+"type")
            ret=ctype(n.find(CORE+"return-value"))
            params=[(p.get("name"),ctype(p),p.get("direction")) for p in n.findall(CORE+"parameters/*")]
            decl=""
            if symbol and ret and all(t and k for k,t,_ in params):
                decl=ret+" "+symbol+"("+", ".join(t+" "+k for k,t,_ in params)+")"
            mod.add(key("gir",name,kind,*path),".".join(path),kind,decl,symbol=symbol,parameters=params,returns=ret,
                    introduced=n.get("version"),deprecated=n.get("deprecated-version"),deprecated_flag=n.get("deprecated"),
                    value=n.get("value"),throws=n.get("throws"),ctype=ctype(n),introspectable=n.get("introspectable"))
            visit(n,path)
    visit(ns,[])
    return mod.finish(len(mod.records)+mod.repeated)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("cache",type=Path)
    p.add_argument("girs",type=Path)
    args=p.parse_args()
    manifest("khronos",[registry(args.cache/(s+".xml")) for s in ("vk","cl","gl","glx","wgl","vk-1.4.363","cl-3.1.2")],
             scope="named types, named structure members, commands and enum declarations including extensions")
    manifest("gir",[gir(f) for f in sorted(args.girs.glob("*.gir"))],scope="named public GIR declarations; namespace versions")
