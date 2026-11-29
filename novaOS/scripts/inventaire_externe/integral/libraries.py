"""Public C headers of versioned server libraries and the GTK 4 GIRs from Debian."""
import argparse
import json
from pathlib import Path
import subprocess

from corpus import Module, OUT, file_hash, manifest
from headers import process
from registries import gir


def run(work):
    lock=json.loads((OUT/"inputs.lock.json").read_bytes())
    results,inspections,gtk=[],{},[]
    resource=Path(subprocess.check_output(["xcrun","clang","-print-resource-dir"],text=True).strip())
    products={"libsqlite3-dev":"SQLite","libuv1-dev":"libuv","libssl-dev":"OpenSSL"}
    for name,item in lock.items():
        if not name.endswith(".deb"):
            continue
        pkg,release,arch=name.removesuffix(".deb").split("_")
        triplet={"arm64":"aarch64-linux-gnu","amd64":"x86_64-linux-gnu"}.get(arch)
        root=work/(pkg+"-"+arch)
        if pkg=="libgtk-4-dev":
            for path in sorted((root/"usr/share/gir-1.0").glob("*.gir")):
                m=gir(path)
                m.update(architecture=triplet,package_release=release,reference=item["url"],package_sha256=item["sha256"])
                gtk.append(m)
        if pkg not in products:
            continue
        root=root/"usr/include"
        libc=work/("glibc-"+arch)/"usr/include"
        uapi=work/"uapi/usr/include"
        cmd=["xcrun","clang","-x","c-header","-std=gnu11","-extract-api","-target",triplet,"-D_GNU_SOURCE","-nostdinc"]
        for include in (root/triplet,root,libc/triplet,libc,uapi/triplet,uapi,resource/"include"):
            cmd+=["-isystem",str(include)]
        module=Module(products[pkg],release,pkg,triplet,item["url"],item["sha256"])
        headers=sorted(root.rglob("*.h"))
        if not headers:
            raise ValueError("missing headers "+name)
        rows,ok,failed=process(module,headers,None,work,cmd,root,pkg)
        results+=rows
        inspections[name]=dict(expected=len(headers),accepted=ok,failed=failed)
    manifest("server-libraries",results,header_coverage=inspections,scope="public development package headers under _GNU_SOURCE")
    manifest("gtk4",gtk,scope="all namespace GIR files shipped by both GTK 4 development packages")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("work",type=Path)
    run(p.parse_args().work)
