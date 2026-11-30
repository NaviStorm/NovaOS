"""Compile the installed Linux and glibc public C headers for two explicit target ABIs."""
from pathlib import Path
import argparse
import subprocess
from corpus import Module, file_hash, manifest
from headers import process

KERNEL="linux-libc-dev_6.12.117-1_all.deb"
LIBC="libc6-dev_2.41-12+deb13u5_"


def extract(work,family):
    results=[]
    profiles={}
    for triplet,dist in (("aarch64-linux-gnu","arm64"),("x86_64-linux-gnu","amd64")):
        linux=work/"uapi/usr/include"
        libc=work/("glibc-"+dist)/"usr/include"
        root=linux if family=="linux" else libc
        package=KERNEL if family=="linux" else LIBC+dist+".deb"
        url="https://deb.debian.org/debian/pool/main/"+("l/linux/" if family=="linux" else "g/glibc/")+package
        sha=file_hash(work/package)
        resource=subprocess.check_output(["xcrun","clang","-print-resource-dir"],text=True).strip()
        cmd=["xcrun","clang","-x","c-header","-std=gnu11","-extract-api","-target",triplet,"-D_GNU_SOURCE","-nostdinc"]
        for include in (libc/triplet,libc,linux/triplet,linux,Path(resource)/"include"):
            cmd+=["-isystem",str(include)]
        full=sorted(h for h in root.rglob("*.h") if not ("-linux-" in h.relative_to(root).parts[0] and h.relative_to(root).parts[0]!=triplet))
        headers=[h for h in full if not (family=="glibc" and set(h.relative_to(root).parts)&{"bits","gnu-versions"})]
        if not headers:
            raise ValueError("package not unpacked")
        modules={}
        def get(header):
            label=header.removeprefix(triplet+"/")
            scope=label.split("/")[0] if "/" in label else "libc"
            if scope not in modules:
                modules[scope]=Module("Linux UAPI" if family=="linux" else "GNU C headers",
                    "6.12.117-1" if family=="linux" else "2.41-12+deb13u5",scope,triplet,url,sha)
            return modules[scope]
        m,ok,err=process(None,headers,get,work,cmd,root,family+"-deb",True)
        results+=m
        profiles[triplet]=dict(expected=len(headers),accepted=ok,failed=err,other_headers=len(full)-len(headers))
    manifest("debian-"+family,results,header_coverage=profiles,scope="distribution C header projection under _GNU_SOURCE; target is a cross-compile ABI")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("work",type=Path)
    cli.add_argument("provider",choices=["linux","glibc"])
    a=cli.parse_args()
    extract(a.work,a.provider)
