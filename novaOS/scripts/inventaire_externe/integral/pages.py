"""Prepare a local GitHub Pages ZIP candidate from tracked files at a specified Git commit."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

PREFIX="novaOS/docs/api-publiques/reference/"


def pack(revision,target):
    commit=subprocess.check_output(["git","rev-parse","--verify",revision+"^{commit}"],text=True).strip()
    tree=subprocess.check_output(["git","ls-tree","-rz","--full-tree",commit,"--",PREFIX])
    entries={}
    for item in tree.split(b"\0"):
        if not item:
            continue
        meta,path=item.decode().split("\t",1)
        mode,kind,blob=meta.split()
        if mode!="100644" or kind!="blob" or not path.startswith(PREFIX):
            raise ValueError("unexpected entry "+path)
        name=path.removeprefix(PREFIX)
        if name.startswith(".") or name.startswith("/") or ".." in Path(name).parts:
            raise ValueError("unexpected site name")
        entries[name]=blob
    for name in ("index.html","index.en.html","catalogue.fr.html","catalogue.en.html","manuel.fr.md","manuel.en.md","integral/meta.js"):
        if name not in entries:
            raise ValueError("missing candidate asset "+name)
    hashes={}
    with zipfile.ZipFile(target,"x",compression=zipfile.ZIP_DEFLATED) as z:
        with subprocess.Popen(["git","cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as git:
            for name in sorted([*entries,".nojekyll","CNAME"]):
                if name in entries:
                    git.stdin.write(entries[name].encode()+b"\n")
                    git.stdin.flush()
                    header=git.stdout.readline().decode().split()
                    if header[:2]!=[entries[name],"blob"]:
                        raise ValueError("missing git object")
                    data=git.stdout.read(int(header[2]))
                    if git.stdout.read(1)!=b"\n":raise ValueError("invalid git stream")
                else:
                    data=b"docs.novaos.fr\n" if name=="CNAME" else b""
                info=zipfile.ZipInfo(name,(1980,1,1,0,0,0))
                info.create_system=3
                info.external_attr=0o100644<<16
                z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
                hashes[name]=hashlib.sha256(data).digest()
            git.stdin.close()
            if git.wait(): raise ValueError("git reader failed")
    with zipfile.ZipFile(target) as z:
        if sorted(z.namelist())!=sorted(hashes) or any(hashlib.sha256(z.read(n)).digest()!=h for n,h in hashes.items()):
            raise ValueError("candidate does not match source tree")
    with target.open("rb") as f:
        sha=hashlib.file_digest(f,"sha256").hexdigest()
    print(json.dumps(dict(source=commit,files=len(hashes),bytes=target.stat().st_size,sha256=sha)))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("revision")
    p.add_argument("zip",type=Path)
    a=p.parse_args()
    pack(a.revision,a.zip)
