"""Discover public Headers directories recursively, including nested macOS frameworks."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
from corpus import Module,digest,file_hash,json_bytes,manifest
from headers import process


def frameworks(root):
    found={}
    def walk(folder):
        for f in sorted(folder.glob("*.framework")):
            if f.resolve() in found:
                continue
            found[f.resolve()]=f
            walk(f/"Frameworks")
    walk(root)
    return found.values()


def run(work,arch):
    sdk=Path(subprocess.check_output(["xcrun","--show-sdk-path"],text=True).strip())
    edition=json.loads((sdk/"SDKSettings.json").read_text())["Version"]
    base=sdk/"System/Library/Frameworks"
    modules=[]
    coverage={}
    work.mkdir(exist_ok=True)
    for fw in frameworks(base):
        if shutil.disk_usage(work).free<31*1024**3:
            raise RuntimeError("disk reserve")
        name=fw.stem
        label="/".join(p[:-10] for p in fw.relative_to(base).parts if p.endswith(".framework"))
        if name.startswith("_") or name in ("Kernel","DriverKit"):
            coverage[label]={"status":"outside-user-framework-scope"}
            continue
        root=fw/"Headers"
        headers=sorted(h for h in root.rglob("*.h") if h.is_file()) if root.is_dir() else []
        if not headers:
            coverage[label]={"status":"no-headers"}
            continue
        evidence=digest(json_bytes([(h.relative_to(root).as_posix(),file_hash(h)) for h in headers]))
        cmd=["xcrun","clang","-extract-api","-x","objective-c-header","-fblocks","-fobjc-arc","-std=gnu11",
             "-target",arch+"-apple-macosx"+edition,"-isysroot",str(sdk),"-F",str(fw.parent)]
        # Prefer direct public headers. Some Apple headers explicitly require a module import.
        m=Module("Apple C/Objective-C",edition,label,arch,"https://developer.apple.com/documentation/"+name.lower(),evidence)
        checkpoint=work/(digest(json_bytes(label))+".json")
        if checkpoint.exists():
            result=json.loads(checkpoint.read_text())
        else:
            flags=["-fmodules","-fmodules-cache-path="+str(work/"module-cache")]
            collected,ok,failed=process(m,headers,None,work,cmd,root,"apple-c",retry_flags=flags)
            result=dict(modules=collected,expected=len(headers),accepted=ok,failed=failed)
            checkpoint.write_text(json.dumps(result))
        modules+=result["modules"]
        coverage[label]={k:v for k,v in result.items() if k!="modules"}
        print(arch,label,len(result["accepted"]),len(result["failed"]),flush=True)
    manifest("apple-c-"+arch,modules,header_coverage=coverage,scope="named declarations projected from public Headers directories on the target; presence in headers alone does not establish documentation or ABI support")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("arch",choices=["arm64","x86_64"])
    p.add_argument("work",type=Path)
    a=p.parse_args()
    run(a.work,a.arch)
