"""Download pinned public inputs or prepare private, target-isolated header trees."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

from corpus import OUT,file_hash


def verify(work,fetch=False):
    lock=json.loads((OUT/"inputs.lock.json").read_bytes())
    for name,item in lock.items():
        if Path(name).name!=name or not item["url"].startswith("https://"):
            raise ValueError("invalid lock entry")
        p=work/name
        if not p.exists() and fetch:
            with tempfile.NamedTemporaryFile(dir=work,delete=False) as f:
                temp=Path(f.name)
                try:
                    with urllib.request.urlopen(item["url"],timeout=90) as source:
                        for chunk in iter(lambda:source.read(1024*1024),b""):
                            f.write(chunk)
                            if f.tell()>item["bytes"]:
                                raise ValueError("oversize input: "+name)
                    f.flush()
                    if file_hash(temp)!=item["sha256"]:
                        raise ValueError("download checksum: "+name)
                    temp.replace(p)
                finally:
                    temp.unlink(missing_ok=True)
        if p.stat().st_size!=item["bytes"] or file_hash(p)!=item["sha256"]:
            raise ValueError("size or digest: "+name)


def musl(work):
    for arch,readno in (("x86_64","0"),("aarch64","63")):
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            with tarfile.open(work/"musl.tar.gz") as src:
                src.extractall(tmp,filter="data")
            source=Path(tmp)/"musl-1.2.5"
            dest=work/("musl-"+arch)
            subprocess.run(["make","-Bs","-C",str(source),"ARCH="+arch,"prefix="+str(dest),"install-headers"],check=True,stdout=subprocess.DEVNULL)
            facts=(dest/"include/bits/syscall.h").read_text().splitlines()
            if not any(line.split()==["#define","__NR_read",readno] for line in facts):
                raise ValueError("musl generated headers do not match target "+arch)


def debian(work):
    lock=json.loads((OUT/"inputs.lock.json").read_bytes())
    for name in sorted(n for n in lock if n.endswith(".deb")):
        package,version,arch=name.removesuffix(".deb").split("_")
        folder={"linux-libc-dev":"uapi","libc6-dev":"glibc-"+arch}.get(package,package+"-"+arch)
        path=work/name
        root=work/folder
        root.mkdir(exist_ok=True)
        members=subprocess.check_output(["ar","t",str(path)],text=True).splitlines()
        archives=[x.strip() for x in members if x.strip().startswith("data.tar.")]
        if len(archives)!=1:
            raise ValueError("invalid Debian package "+name)
        with subprocess.Popen(["ar","p",str(path),archives[0]],stdout=subprocess.PIPE) as proc:
            subprocess.run(["tar","xf","-","-C",str(root)],stdin=proc.stdout,check=True)
            if proc.wait():
                raise ValueError("invalid Debian archive")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["fetch","verify","headers"])
    p.add_argument("work",type=Path)
    a=p.parse_args()
    if not a.work.is_dir() or shutil.disk_usage(a.work).free<31*1024**3:
        raise ValueError("private working directory with 30 GiB reserve required")
    verify(a.work,a.action=="fetch")
    if a.action=="headers":
        musl(a.work)
        debian(a.work)
