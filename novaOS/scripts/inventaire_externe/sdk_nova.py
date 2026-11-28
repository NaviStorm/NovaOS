"""Inventaire du SDK Rust distribué, reconstruit hors ligne depuis son archive qualifiée."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
from html import unescape

from collecte import BASE, ROOT, FIELDS, COVER, csv_bytes, digest
from natif import REVISIONS

MANIFEST="distribution/manifests/novaos-0.20.0-sdk.json"
TARGETS={"x86_64":"x86_64-unknown-none","aarch64":"aarch64-unknown-none-softfloat"}


def text(html):
    return " ".join(unescape(re.sub(r"<[^>]+>","",html)).split())


def public_items(root):
    listing=(root/"all.html").read_text()
    links={}
    for section in re.findall(r'<ul class="all-items">(.*?)</ul>',listing,re.S):
        for path,name in re.findall(r'<li><a href="([^"]+)">([^<]+)</a></li>',section):
            if name in links:
                raise ValueError("rustdoc identity collision: "+name)
            links[name]=path
    if not links:
        raise ValueError("empty rustdoc index")
    rows={}
    for name,relative in links.items():
        path=(root/relative).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("invalid rustdoc path")
        page=path.read_text()
        decl=re.search(r'<pre class="rust item-decl"><code>(.*?)</code></pre>',page,re.S)
        if not decl:
            raise ValueError("item declaration missing: "+name)
        rows[name]=(path.name.split(".")[0],text(decl[1]))
        # Capture own public inherent methods. Language-supplied and trait impls are separate scopes.
        for method,signature in re.findall(r'<section id="method\.([^"]+)" class="method">.*?<h4 class="code-header">(.*?)</h4>',page,re.S):
            key=name+"::"+method
            if key in rows:
                raise ValueError("duplicate inherent method: "+key)
            rows[key]=("method",text(signature))
        for field,signature in re.findall(r'<span id="structfield\.([^"]+)"[^>]*>.*?<code>(.*?)</code>',page,re.S):
            rows[name+"::"+field]=("field",text(signature))
    return rows, len(links)


def collect():
    release=json.loads((ROOT/MANIFEST).read_text())
    spec=release["sdk"]
    archive=ROOT/spec["archive"]
    if digest(archive.read_bytes())!=spec["sha256"]:
        raise ValueError("SDK archive differs from official release")
    rustdoc=os.environ.get("RUSTDOC","rustdoc")
    version=subprocess.check_output([rustdoc,"--version"],text=True).strip()
    rows,coverage=[],[]
    with tempfile.TemporaryDirectory(dir=os.environ["NOVAOS_TMPDIR"],prefix="catalogue-sdk-rust-") as tmp:
        working=Path(tmp)
        with tarfile.open(archive) as source:
            for entry in source:
                if not (entry.isfile() or entry.isdir()) or entry.size>2**20:
                    raise ValueError("unexpected SDK archive member")
                source.extract(entry,working,filter="data")
        src=working/("nova-system-"+spec["version"])/"libs/nova-system/src/lib.rs"
        for arch,target in TARGETS.items():
            doc=working/arch
            subprocess.run([rustdoc,"--edition=2024","--crate-type","lib","--crate-name","nova_system",
                            "--target",target,"-o",doc,src],check=True,timeout=60)
            items,expected=public_items(doc/"nova_system")
            for name,(kind,sig) in sorted(items.items()):
                row=dict.fromkeys(FIELDS,"")
                row.update(id="nova.sdk.rust."+name,provider="nova-sdk",edition=spec["version"],
                           module=arch,architecture=arch,kind=kind,domain="system",declaration=sig,
                           implementation="delivered",availability="NovaOS "+release["novaos"]+" / "+target,
                           qualification="released-sdk",reference="https://github.com/NaviStorm/NovaOS/blob/"+
                           REVISIONS["audit-cc4f800"]+"/"+MANIFEST,evidence=spec["sha256"]+":"+spec["archive"])
                rows.append(row)
            coverage.append(dict(provider="nova-sdk",edition=spec["version"],module=arch,
                                 basis="rustdoc all-items index / public item declaration pages; methods and fields extra",
                                 expected=expected,extracted=len(items),matched=expected,missing=0,
                                 additional=len(items)-expected,percent="100.00"))
    proof={"manifest":MANIFEST,"archive_sha256":spec["sha256"],"rustdoc":version,"targets":TARGETS}
    return {"sdk-nova.csv":csv_bytes(FIELDS,rows),"sdk-nova-couverture.csv":csv_bytes(COVER,coverage),
            "sdk-nova-preuves.json":(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("build","verify"))
    args=parser.parse_args()
    for name,data in collect().items():
        if args.mode=="build":
            (BASE/name).write_bytes(data)
        elif (BASE/name).read_bytes()!=data:
            sys.exit("SDK Rust différent : "+name)
        print(name,digest(data))
