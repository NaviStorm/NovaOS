"""Linux UAPI and syscall tables, GNU versioned exports and POSIX publication indexes."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
import re
import tarfile

from corpus import Module,digest,file_hash,key,locked,manifest

LINUX_URL="https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.12.tar.xz"
LINUX_SHA="b1a2562be56e42afb3f8489d4c2a7ac472ac23098f1ef1c1e40da601f54625eb"


def linux(cache):
    path=cache/"linux-6.12.tar.xz"
    if file_hash(path)!=LINUX_SHA:
        raise ValueError("Linux release checksum")
    mods={}
    counts=Counter()
    variants=defaultdict(lambda:defaultdict(list))
    headers={}
    def module(name,arch):
        if (name,arch) not in mods:
            mods[name,arch]=Module("Linux","6.12",name,arch,LINUX_URL,LINUX_SHA)
        return mods[name,arch]
    with tarfile.open(path,"r|xz") as archive:
        for member in archive:
            rel=member.name.partition("/")[2]
            if not member.isfile():
                continue
            if re.search(r"(?:^arch/|^scripts/).*syscall[^/]*\.tbl$",rel):
                arch=rel.split("/")[1] if rel.startswith("arch/") else "generic-table"
                m=module(rel,arch)
                for line in archive.extractfile(member).read().decode().splitlines():
                    parts=line.split("#")[0].split()
                    if len(parts)<3 or not parts[0].isdigit():
                        continue
                    number,abi,name=parts[:3]
                    m.add(key("linux.syscall",rel,abi,number),name,"syscall-table-entry",abi=abi,number=number,
                          entry_points=parts[3:])
                    counts[m]+=1
                continue
            match=re.fullmatch(r"(?:arch/([^/]+)/)?include/uapi/(.+\.h)",rel)
            if not match:
                continue
            arch,header=match.groups()
            m=module("UAPI/"+str(PurePosixPath(header).parent),arch or "generic-header")
            raw=archive.extractfile(member).read()
            headers[rel]=digest(raw)
            src=re.sub(r"/\*.*?\*/"," ",raw.decode("utf-8",errors="replace"),flags=re.S).replace("\\\n"," ")
            guards=[]
            for no,line in enumerate(src.splitlines()):
                line=line.split("//")[0].strip()
                directive=re.match(r"#\s*(if|ifdef|ifndef|elif|else|endif)\b(.*)",line)
                if directive:
                    op,expr=directive.groups()
                    if op in ("if","ifdef","ifndef"):
                        guards.append([op+" "+expr.strip()])
                    elif op=="endif" and guards:
                        guards.pop()
                    elif guards:
                        guards[-1].append(op+" "+expr.strip())
                    continue
                # Retain facts for the declared source branch, never an architecture availability inference.
                macro=re.match(r"#\s*define\s+([A-Za-z_]\w*)(\([^()\s]*\))?(?:\s+(.*))?$",line)
                named=re.match(r"(?:typedef\s+)?(struct|union|enum)\s+([A-Za-z_]\w*)\s*(?:\{|$)",line)
                if not macro and not named:
                    continue
                if macro:
                    name,params,value=macro.groups()
                    kind="macro"
                    facts={"parameters":params} if params else {}
                    if value and re.fullmatch(r"(?:[-+]?\d+|0[xX][\da-fA-F]+)[ulUL]*",value.strip()):
                        facts["value"]=value.strip()
                else:
                    kind,name=named.groups()
                    facts={}
                if name.startswith("__KERNEL") or any(branch==["ifdef __KERNEL__"] for branch in guards):
                    continue
                facts["header"]=rel
                facts["conditions"]=[list(b) for b in guards]
                k=(kind,name)
                if facts not in variants[m][k]:
                    variants[m][k].append(facts)
    for m,items in variants.items():
        for (kind,name),cases in sorted(items.items()):
            m.add(key("linux.uapi",m.meta["module"],kind,name),name,kind,variants=cases)
            counts[m]+=1
    manifest("linux",[m.finish(counts[m]) for m in mods.values()],input_sha256=LINUX_SHA,
             headers=headers,scope="all source UAPI headers; macro names, simple numeric values and named tag declarations; all syscall .tbl records, including reserved ABI entries")


def glibc(cache):
    path=cache/"glibc-2.40.tar.xz"
    url,sha=locked(path)
    mods=[]
    with tarfile.open(path,"r|xz") as archive:
        for member in archive:
            rel=member.name.partition("/")[2]
            if not member.isfile() or not rel.endswith(".abilist"):
                continue
            f=PurePosixPath(rel)
            m=Module("GNU glibc","2.40",f.stem,str(f.parent).removeprefix("sysdeps/"),url,sha)
            values=defaultdict(list)
            skipped=Counter()
            num=0
            for line in archive.extractfile(member).read().decode().splitlines():
                parts=line.split()
                if not parts:
                    continue
                num+=1
                if len(parts)<3 or not re.fullmatch(r"GLIBC_[0-9.]+",parts[0]):
                    skipped["non-release-namespace"]+=1
                    continue
                ver,name,kind,*size=parts
                values[name].append([ver,kind]+size)
            for name,versions in sorted(values.items()):
                m.add(key("glibc.abi",f.stem,name),name,"versioned-export",versions=versions)
            m.repeated=sum(len(v)-1 for v in values.values())
            mods.append(m.finish(num,skipped))
    manifest("glibc",mods,scope="all .abilist files; ELF exports can include implementation details; source API status unverified")


def posix(cache):
    mods=[]
    for year in ("2003","2013","2017"):
        path=cache/("man-pages-posix-"+year+"-a.tar.xz")
        url="https://www.kernel.org/pub/linux/docs/man-pages/man-pages-posix/"+path.name
        sha=file_hash(path)
        section={}
        with tarfile.open(path,"r|xz") as archive:
            for member in archive:
                match=re.search(r"/man([013])p/([^/]+)\.\1p$",member.name)
                if not match or not (member.isfile() or member.islnk() or member.issym()):
                    continue
                sec,name=match.groups()
                label={"0":"headers","1":"utilities","3":"functions"}[sec]
                if label not in section:
                    section[label]=Module("POSIX man-pages",year,label,"standard",url,sha)
                m=section[label]
                m.add(key("posix.page",label,name),name,{"0":"header-page","1":"utility-page","3":"interface-page"}[sec],
                      source_entry=member.name.partition("/")[2])
        mods.extend(m.finish(len(m.records)+m.repeated) for m in section.values())
    manifest("posix",mods,scope="bibliographic names of every published 0p, 1p, 3p entry; normalized page names including aliases")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("cache",type=Path)
    cache=p.parse_args().cache
    posix(cache)
    glibc(cache)
    linux(cache)
