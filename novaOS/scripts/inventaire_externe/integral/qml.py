"""Index named QML exports from qmldir manifests and qmltyperegistrar metadata."""
import argparse
from collections import Counter,defaultdict
import json
import os
from pathlib import Path
import re
from corpus import Module,digest,file_hash,json_bytes,key,manifest

LEX=re.compile(r'\s+|//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|[A-Za-z_$][\w.$]*|-?\d+(?:\.\d+)*|[{}\[\]:;,]|\S')


class Parser:
    def __init__(self,src):
        self.tokens=(m[0] for m in LEX.finditer(src) if not m[0].isspace() and not m[0].startswith(("//","/*")))
        self.token=next(self.tokens,None)

    def take(self,want=None):
        v=self.token
        if v is None or (want is not None and v!=want):
            raise ValueError("unexpected QML tooling token")
        self.token=next(self.tokens,None)
        return v

    def value(self):
        if self.token=="[":
            self.take()
            arr=[]
            while self.token!="]":
                arr.append(self.value())
                if self.token==",":self.take()
                elif self.token!="]":raise ValueError("invalid list")
            self.take()
            return arr
        if self.token=="{":
            self.take()
            pairs={}
            while self.token!="}":
                k=self.value()
                self.take(":")
                pairs[k]=self.value()
                if self.token==",":self.take()
            self.take()
            return pairs
        v=self.take()
        return json.loads(v) if v.startswith('"') or v in ("true","false","null") else v

    def object(self):
        self.take("{")
        attrs={}
        children=[]
        while self.token!="}":
            if self.token==";":
                self.take()
                continue
            name=self.take()
            if self.token==":":
                self.take()
                attrs[name]=self.value()
            else:
                children.append((name,*self.object()))
        self.take("}")
        return attrs,children

    def components(self):
        while self.token!="Module":
            self.take()
        self.take()
        _,children=self.object()
        if self.token is not None:
            raise ValueError("trailing QML tooling tokens")
        return [e for e in children if e[0]=="Component"]


def run(root):
    results=[]
    coverage={}
    seen=set()
    for dirname,dirs,files in os.walk(root,followlinks=True):
        folder=Path(dirname)
        if folder.resolve() in seen:
            dirs.clear()
            continue
        seen.add(folder.resolve())
        dirs.sort()
        if "qmldir" not in files:
            continue
        qdir=folder/"qmldir"
        lines=[s.partition("#")[0].split() for s in qdir.read_text().splitlines()]
        uri=next((v[1] for v in lines if len(v)==2 and v[0]=="module"),None)
        rel=folder.relative_to(root).as_posix()
        if not uri or set(uri.lower().split("."))&{"private","impl","internals","internal"}:
            coverage[rel]="unidentified-or-internal-module"
            continue
        edition=re.search(r"/(\d+\.\d+\.\d+)(?:_\d+)?/",str(qdir.resolve()))
        if not edition:
            coverage[rel]="unidentified-release"
            continue
        typefiles=[folder/v[1] for v in lines if len(v)==2 and v[0]=="typeinfo"]
        source_hash=digest(json_bytes([(f.name,file_hash(f) if f.is_file() else None) for f in [qdir]+typefiles]))
        mod=Module("Qt QML",edition[1],uri,"QML tooling","https://doc.qt.io/qt-6/qtqml-index.html",source_hash)
        omitted=Counter()
        expected=0
        names=defaultdict(set)
        errors=[]
        for v in lines:
            if v[:1]==["singleton"]:v=v[1:]
            if len(v)==3 and re.fullmatch(r"\d+\.\d+",v[1]) and v[2].endswith((".qml",".ui.qml",".js")):
                names[v[0]].add(v[1])
        for f in typefiles:
            if f.parent!=folder or not f.is_file():
                errors.append(f.name+":missing")
                continue
            try:
                components=Parser(f.read_text()).components()
            except (ValueError,TypeError):
                errors.append(f.name+":unrecognized")
                continue
            for _,c,members in components:
                exports=c.get("exports",[])
                owners=defaultdict(set)
                for entry in exports:
                    match=re.fullmatch(r"(.+)/([^/ ]+)(?: (\d+\.\d+))?",entry)
                    if match and match[1]==uri:
                        owners[match[2]].add(match[3] or "")
                        names[match[2]].update(owners[match[2]])
                for owner,versions in owners.items():
                    for kind,a,children in members:
                        if kind not in {"Enum","Method","Property","Signal"} or not a.get("name"):
                            continue
                        expected+=1
                        if a.get("isScriptable") is False or a.get("access")=="private":
                            omitted["non-public"]+=1
                            continue
                        args=[attrs for typ,attrs,_ in children if typ=="Parameter"]
                        ident=key("qt.qml",uri,owner,kind,a["name"],[v.get("type") for v in args])
                        facts={k:v for k,v in a.items() if k in ("type","revision","isReadonly","isList","isPointer","notify","read","write","values","isFlag")}
                        if args: facts["parameters"]=[{k:v for k,v in par.items() if k in ("name","type","isList","isPointer")} for par in args]
                        try:
                            mod.add(ident,owner+"."+a["name"],"qml."+kind.lower(),**facts)
                        except ValueError as exc:
                            if not str(exc).startswith("conflicting declarations"):raise
                            omitted["divergent-redeclaration"]+=1
        for name,versions in names.items():
            mod.add(key("qt.qml",uri,"type",name),name,"qml.type",export_versions=sorted(v for v in versions if v))
            expected+=1
        results.append(mod.finish(expected,omitted))
        coverage[rel]=dict(typefiles=[f.name for f in typefiles],errors=errors)
    failures={name:result if isinstance(result,str) else ", ".join(result["errors"])
              for name,result in coverage.items() if isinstance(result,str) or result["errors"]}
    manifest("qt-qml",results,inputs=coverage,failures=failures,scope="published module identifiers, named exports and declared QML members; internal module names excluded")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    run(p.parse_args().root)
