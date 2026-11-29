"""Index public Qt umbrella headers and installed musl interfaces using Clang ExtractAPI."""
import argparse
from collections import Counter,defaultdict
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote,urlparse

from corpus import Module,digest,file_hash,json_bytes,key,manifest


def text(parts):
    return "".join(p["spelling"] for p in parts or [])


def process(group,headers,modules,tmp,command,include_root,scope,per_header=False,retry_flags=None):
    covered=set()
    failed={}
    counts=defaultdict(Counter)
    def extract(batch):
        if not batch:
            return
        with tempfile.TemporaryDirectory(dir=tmp) as out:
            target=Path(out)/"symbols.json"
            p=subprocess.run(command+["-o",str(target)]+[str(h) for h in batch],capture_output=True)
            if p.returncode and retry_flags:
                p=subprocess.run(command+retry_flags+["-o",str(target)]+[str(h) for h in batch],capture_output=True)
            if p.returncode:
                if len(batch)>1:
                    mid=len(batch)//2
                    extract(batch[:mid])
                    extract(batch[mid:])
                else:
                    failed[batch[0].relative_to(include_root).as_posix()]="clang-rejected"
                return
            graph=json.loads(target.read_bytes())
            for s in graph["symbols"]:
                uri=s.get("location",{}).get("uri","")
                src=Path(unquote(urlparse(uri).path))
                try:
                    header=src.resolve().relative_to(include_root.resolve()).as_posix()
                except ValueError:
                    continue
                module=modules(header) if per_header else group
                c=counts[module]
                c["total"]+=1
                path=s["pathComponents"]
                if not path or not any(path):
                    c["anonymous"]+=1
                    continue
                if s.get("accessLevel")=="private" or any("QtPrivate"==v or v=="QtPrivateTools" for v in path):
                    c["private"]+=1
                    continue
                usr=s["identifier"]["precise"]
                kind=s["kind"]["identifier"]
                # Compiler-generated anonymous identities can contain filesystem-dependent locations.
                if not usr or any(v in usr for v in ("/Users/","/Applications/","/opt/","file://")):
                    c["unstable-identity"]+=1
                    continue
                ident=key("clang",scope,module.meta["module"],usr)
                decl=text(s.get("declarationFragments"))
                if kind.endswith("macro"):
                    decl=""
                fn=s.get("functionSignature",{})
                facts=dict(usr=usr,header=header,access=s.get("accessLevel"),
                           parameters=[text(i.get("declarationFragments")) for i in fn.get("parameters",[])],
                           returns=text(fn.get("returns")))
                availability=[]
                for event in s.get("availability",[]):
                    item={k:v for k,v in event.items() if k in ("domain","introduced","deprecated","obsoleted","isUnconditionallyDeprecated","isUnconditionallyUnavailable","renamed")}
                    if item:
                        availability.append(item)
                if availability:
                    facts["availability"]=availability
                try:
                    module.add(ident,".".join(path),kind,decl,**facts)
                except ValueError as exc:
                    if not str(exc).startswith("conflicting declarations "):
                        raise
                    c["divergent-redeclaration"]+=1
            covered.update(h.relative_to(include_root).as_posix() for h in batch)
    extract(headers)
    result=[]
    for module,c in counts.items():
        total=c.pop("total")
        result.append(module.finish(total,c))
    return result,sorted(covered),failed


def musl(work):
    out=[]
    report={}
    for arch in ("aarch64","x86_64"):
        root=work/("musl-"+arch)/"include"
        headers=sorted(h for h in root.rglob("*.h") if h.relative_to(root).parts[0]!="bits")
        if not headers:
            raise ValueError("missing musl headers")
        evidence=digest(json_bytes([(h.relative_to(root).as_posix(),file_hash(h)) for h in sorted(root.rglob("*.h"))]))
        mods={}
        def get(header):
            if header not in mods:
                mods[header]=Module("musl","1.2.5",header,arch,"https://git.musl-libc.org/cgit/musl/tree/include?h=v1.2.5",evidence)
            return mods[header]
        cmd=["xcrun","clang","-extract-api","-x","c-header","-std=c11","-target",arch+"-unknown-linux-musl",
             "-D_GNU_SOURCE","-nostdinc","-isystem",str(root)]
        uapi=work/"uapi/usr/include"
        if not uapi.is_dir():
            raise ValueError("prepare the pinned Linux UAPI headers first")
        cmd+=["-isystem",str(uapi/(arch+"-linux-gnu")),"-isystem",str(uapi)]
        m,ok,err=process(None,headers,get,work,cmd,root,"musl",True)
        out+=m
        report[arch]=dict(headers=len(headers),accepted=ok,failed=err)
    manifest("musl",out,header_coverage=report,scope="installed C headers; _GNU_SOURCE; public and protected declaration facts")


def qt(work,lib):
    mods=[]
    status={}
    sdk=subprocess.check_output(["xcrun","--show-sdk-path"],text=True).strip()
    arch=subprocess.check_output(["uname","-m"],text=True).strip()
    cmd=["xcrun","clang","-extract-api","-x","c++-header","-std=c++20","-F",str(lib),"-I",str(lib.parent/"include"),"-isysroot",sdk]
    for fw in sorted(lib.glob("Qt*.framework")):
        if shutil.disk_usage(work).free < 31*1024**3:
            raise RuntimeError("disk reserve")
        name=fw.stem
        root=fw/"Headers"
        umbrella=root/name
        if not umbrella.is_file() or name.endswith("Private"):
            status[name]={"status":"private-or-no-public-umbrella"}
            continue
        # The build exports its public aggregation header, including conditional include directives.
        names=set(re.findall(r"^\s*#\s*include\s*[<\"]"+re.escape(name)+r"/([^>\"]+\.h)[>\"]",umbrella.read_text(),re.M))
        headers=sorted(root/h for h in names if (root/h).is_file())
        edition=re.search(r"/(\d+\.\d+\.\d+)(?:_\d+)?/",str(fw.resolve()))
        if not edition:
            raise ValueError("unidentified Qt edition")
        m=Module("Qt",edition[1],name,arch,"https://doc.qt.io/qt-6/"+name.lower()+"-index.html",
                 digest(json_bytes([(h.name,file_hash(h)) for h in headers])))
        collected,ok,err=process(m,headers,None,work,cmd,root,"qt")
        mods+=collected
        status[name]=dict(declared=len(names),accepted=ok,failed=err,missing=sorted(names-{h.name for h in headers}))
        print(name,len(m.records),len(err),flush=True)
    manifest("qt",mods,header_coverage=status,scope="Qt C++ frameworks; public umbrella membership on installed target; QML not included")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("provider",choices=["qt","musl"])
    p.add_argument("work",type=Path)
    p.add_argument("--qt-lib",type=Path,default=Path("/opt/homebrew/lib"))
    a=p.parse_args()
    if a.provider=="qt":
        qt(a.work,a.qt_lib)
    else:
        musl(a.work)
