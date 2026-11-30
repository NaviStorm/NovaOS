"""Join public C declarations in an installed macOS SDK to architecture-specific TAPI exports."""
import argparse
import hashlib
import json
import os
import re
import tempfile
import shlex
import subprocess
from pathlib import Path

from collecte import BASE, COVER, FIELDS, GAPS, Inventory, csv_bytes, digest, read_csv, summarize

HEADERS = ("unistd.h fcntl.h dirent.h pthread.h semaphore.h signal.h spawn.h time.h "
           "sys/mman.h sys/socket.h sys/stat.h sys/time.h sys/wait.h sys/uio.h sys/resource.h "
           "poll.h netdb.h arpa/inet.h pwd.h grp.h libproc.h").split()


def output(cmd, text=""):
    p=subprocess.run(cmd,input=text,capture_output=True,text=True,timeout=90)
    if p.returncode:
        raise ValueError(p.stderr[:1000])
    return p.stdout


def exports(text, target):
    # Parse only the TAPI v4 exports section and explicit (weak-)symbols lists.
    if not re.search(r"^tbd-version:\s+4$",text,re.M):
        raise ValueError("unsupported TAPI schema")
    section=re.search(r"(?ms)^exports:\s*\n(.*?)(?=^\S|\Z)",text)
    result=set()
    if section:
        groups=re.split(r"(?m)^  - targets:\s*",section[1])[1:]
        for group in groups:
            head,_,rest=group.partition("]")
            if target+"-macos" not in [x.strip() for x in head.strip().lstrip("[").split(",")]:
                continue
            for values in re.findall(r"(?ms)^    (?:weak-)?symbols:\s*\[(.*?)\]",rest):
                result.update(v.strip().strip("'\"") for v in values.split(",") if v.strip())
    return result


def link_imports(arch, sdk, names, version):
    remaining=set(names)
    if any(not re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*",name) for name in remaining):
        raise ValueError("unexpected Mach-O name")
    with tempfile.TemporaryDirectory(dir=os.environ["NOVAOS_TMPDIR"],prefix="api-ld-") as tmp:
        exe=Path(tmp)/"probe"
        # Retain one data relocation per exact Mach-O symbol. The probe is never run.
        for attempt in range(2):
            code=".text\n.globl _main\n_main:\n"+("mov w0, #0\nret" if arch=="arm64" else "xor %eax,%eax\nret")+"\n.data\n"
            code+="".join(".quad "+name+"\n" for name in sorted(remaining))
            p=subprocess.run(["/usr/bin/clang","-arch",arch,"-isysroot",sdk,"-mmacosx-version-min="+version,"-x","assembler","-","-o",exe],
                             input=code,text=True,capture_output=True,timeout=60)
            if p.returncode==0:
                return remaining & set(output(["/usr/bin/nm","-uj",exe]).splitlines())
            missing=set(re.findall(r'"([^"]+)", referenced from:',p.stderr))
            if not missing or not missing <= remaining:
                raise ValueError("unclassified linker failure: "+p.stderr[:400])
            remaining-=missing
    raise ValueError("inconsistent linker results")


def availability(text, names):
    result = {}
    symbol = None
    for line in text.splitlines():
        if re.match(r"^[|`]-",line):
            match = re.search(r"FunctionDecl .*?\b(\w+) '",line)
            symbol = match[1] if match and match[1] in names else None
        elif symbol and "AvailabilityAttr " in line:
            match = re.search(r"> (?:Inherited )?macos ([\d.]+) ([\d.]+) ([\d.]+) ",line)
            if match:
                facts = dict(zip(("introduced","deprecated","removed"),
                                 (v if v != "0" else "" for v in match.groups())))
                if symbol in result and result[symbol] != facts:
                    raise ValueError("divergent macOS availability: "+symbol)
                result[symbol] = facts
    return result


def collect(cache, sdk=None):
    sdk=(sdk or Path(output(["xcrun","--sdk","macosx","--show-sdk-path"]).strip())).resolve()
    version=json.loads((sdk/"SDKSettings.json").read_text())["Version"]
    clang="/usr/bin/clang"
    resource=Path(output([clang,"-print-resource-dir"]).strip()).resolve()
    src="".join(f"#include <{name}>\n" for name in HEADERS)
    refs=set(re.findall(r"<i>(\w+)</i>\(\)</a>",(cache/"posix-index.html").read_text(),re.I))
    refs.update(["proc_pid_rusage"])
    inputs={}
    def register(path):
        p=path.resolve()
        if p.is_relative_to(sdk):
            label="SDK/"+str(p.relative_to(sdk))
        elif p.is_relative_to(resource):
            label="clang/"+str(p.relative_to(resource))
        else:
            raise ValueError(f"unidentified compiler input: {p.name}")
        if label not in inputs:
            inputs[label]=hashlib.sha256(p.read_bytes()).hexdigest()
        return label
    register(sdk/"SDKSettings.json")
    prefix = "sdk-apple" if version == "27.2" else "sdk-apple-"+version
    if not re.fullmatch(r"\d+(?:\.\d+)+",version):
        raise ValueError("unexpected Apple SDK version")
    rows,coverage,gaps=[],[],[]
    mappings={i:r for r in read_csv(BASE/"rapprochements.csv") for i in r["symbols"].split()}
    for arch,t in [("aarch64","arm64"),("x86_64","x86_64")]:
        cmd=[clang,"-x","c","-std=c11","-D_DARWIN_C_SOURCE","-arch",t,"-isysroot",sdk.as_posix(),"-fno-modules","-mmacosx-version-min="+version]
        deps=output(cmd+["-M","-"],src).replace("\\\n"," ").split(":",1)[1]
        for p in shlex.split(deps):
            if p!="-":
                register(Path(p))
        root=json.loads(output(cmd+["-Xclang","-ast-dump=json","-fsyntax-only","-"],src))
        syms={}
        for n in root["inner"]:
            if n["kind"]=="FunctionDecl" and n.get("name") in refs and not n.get("isImplicit"):
                name=n["name"]
                value=(n["type"]["qualType"],n.get("mangledName","_"+name).lstrip("\x01"))
                if name in syms and syms[name]!=value:
                    raise ValueError(f"{name}: conflicting SDK declaration")
                syms[name]=value
        attrs = availability(output(cmd+["-Xclang","-ast-dump","-fsyntax-only","-"],src),set(syms))
        linked={}
        for file in sorted((sdk/"usr/lib/system").glob("*.tbd")):
            register(file)
            for sym in exports(file.read_text(),t):
                linked.setdefault(sym,[]).append(file.stem)
        imports=link_imports(t,sdk,{mangled for _,mangled in syms.values()},version)
        data=Inventory(expected=set(syms))
        for name,(declaration,mangled) in sorted(syms.items()):
            # Clang Mach-O mangling includes the external underscore. Do not
            # strip platform suffixes or infer linkability from another ISA.
            if mangled not in imports:
                continue
            key="mac."+name
            mapping=mappings.get("posix."+name,{})
            row=dict.fromkeys(FIELDS,"")
            row.update(id=key,provider="apple-sdk",edition=version,module="public-C/"+arch,
                       kind="function",domain="system",declaration=declaration,
                       availability="SDK header + verified linker import: "+mangled+"; literal TAPI targets: "+",".join(linked.get(mangled,[])),
                       architecture=arch,lifecycle="sdk-declared",native_ids=mapping.get("native_ids","-"),
                       assessment="unassessed",implementation="unimplemented",qualification="not-run",
                       semantic_profile="candidate:"+mapping["profile"] if mapping else "unreviewed",
                       reference="https://developer.apple.com/documentation/xcode-release-notes",
                       evidence=prefix+"-preuves.json")
            row.update(attrs.get(name,{}))
            rows.append(row)
            data.facts[name]=row
        job=dict(provider="apple-sdk",edition=version,module="public-C/"+arch,format="sdk")
        top,missing=summarize(job,data,"selected public SDK prototypes / verified linker imports on ISA")
        coverage.append(top)
        gaps.extend(missing)
    proof={"sdk":version,"compiler":output([clang,"--version"]).splitlines()[0],"headers":HEADERS,
           "posix_index_sha256":digest((cache/"posix-index.html").read_bytes()),"input_sha256":inputs}
    return {prefix+".csv":csv_bytes(FIELDS,rows),prefix+"-couverture.csv":csv_bytes(COVER,coverage),
            prefix+"-ecarts.csv":csv_bytes(GAPS,gaps),
            prefix+"-preuves.json":(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode()}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("build","verify"))
    parser.add_argument("cache",type=Path)
    parser.add_argument("--sdk",type=Path,help="installed macOS SDK directory")
    args=parser.parse_args()
    for name,data in collect(args.cache,args.sdk).items():
        path=BASE/name
        if args.mode=="build":
            path.write_bytes(data)
        elif path.read_bytes()!=data:
            raise SystemExit("SDK differs: "+name)
        print(name,digest(data))
