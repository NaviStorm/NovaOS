"""Write a fresh private archive and compare every member against its source SHA-256."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import tempfile
from volume import NOVA, digest, require
from evidence import TARGETS
from live import image

def pack(tmp,public,destination):
    require(not destination.exists() and shutil.disk_usage(destination.parent).free>=30*(1<<30),"archive target/reserve")
    sources={}
    def add(name,file):
        require(name not in sources and file.is_file() and not file.is_symlink(),"invalid artifact "+name)
        sources[name]=file
    for arch,target in TARGETS.items():
        release=tmp/"cargo"/target/"release"
        for role,root in (("candidate",tmp/"cargo"),("ordinary",tmp/"ordinary"),("metered",tmp/"meters-target")):
            add(f"kernels/{arch}/{role}.elf",root/target/"release/novaos")
        out,=[p for p in (release/"build").glob("novaos-*/out") if (p/"shell.elf").is_file()]
        for name in ("nsh.elf","input-driver.bin","input-session.bin","storage-relay.bin","storage-media.bin","storage-disk.bin",
                     "pwd.elf","vi.elf","more.elf","probe.elf","shell.elf","ls.elf","cat.elf","cp.elf","mv.elf","mkdir.elf","touch.elf","rm.elf","rmdir.elf","head.elf","tail.elf","wc.elf"):
            add(f"actors/{arch}/{name}",out/name)
        for iso in sorted(tmp.glob(arch+"-input-*.iso")):
            add("images/"+iso.name,iso)
        for file in sorted(tmp.glob("save-metered-"+arch+".serial")):
            add("raw/"+file.name,file)
        for reg in ("6b1-reg.iso","6c-reg.iso"):
            if reg not in sources and (tmp/reg).is_file():add(reg,tmp/reg)
    for file in sorted(tmp.glob("*.json")):
        add("measurements/"+file.name,file)
    for kind in ("coexistence","exclusive"):
        file=tmp/(kind+".jsonl")
        if file.is_file():add("measurements/"+file.name,file)
    for file in sorted((NOVA/"build").glob("*.serial")):
        add("serial/"+file.name,file)
    directories=[tmp/"observations-intermediaires"]
    for evidence in sorted(tmp.glob("p9-faults-*.json")):
        for case in json.loads(evidence.read_text()):
            name=case["dossier"]
            require(Path(name).name==name,"unsafe fault evidence name")
            directories.append(tmp/"pannes"/name)
    for arch in TARGETS:
        for file in (tmp/"pannes").glob("retrait-"+arch+"-*/dma-flight.vm.json"):
            if json.loads(file.read_text())["elf_sha256"]==digest(tmp/"cargo"/TARGETS[arch]/"release/novaos"):
                directories.append(file.parent)
        file=tmp/"pannes"/f"concurrent-{arch}.serial"
        if file.is_file():add("raw/"+file.relative_to(tmp).as_posix(),file)
    for directory in directories:
        for file in sorted(directory.rglob("*")):
            if file.is_file() and file.suffix in (".json",".log",".serial",".conf",".raw",".qemu",".iso"):
                add("raw/"+file.relative_to(tmp).as_posix(),file)
    for file in sorted((tmp/"premier-candidat").glob("*")):
        add("first-candidate/"+file.name,file)
    for file in sorted(tmp.glob("cut-aarch64-*.raw")):add("recovery/"+file.name,file)
    for file in sorted(tmp.glob("*.log")):add("host/"+file.name,file)
    for file in sorted(public.iterdir()):
        if file.is_file() and file.name not in ("artefacts.json","SHA256SUMS","cloture.json"):
            add("published/"+file.name,file)
    with tempfile.TemporaryDirectory(dir=tmp) as sub:
        pio=Path(sub)/"q35.fat"
        image(pio,tmp/"cargo/x86_64-unknown-none/release/novaos","input-usb-nsh-6f-us")
        add("images/q35-input-usb-nsh-6f-us.fat",pio)
        manifest={n:dict(bytes=p.stat().st_size,sha256=digest(p)) for n,p in sorted(sources.items())}
        with destination.open("xb") as stream, tarfile.open(fileobj=stream,mode="w:gz",compresslevel=4) as archive:
            for name,file in sorted(sources.items()):
                info=tarfile.TarInfo(name)
                info.size=manifest[name]["bytes"]; info.mode=0o644
                with file.open("rb") as source:archive.addfile(info,source)
        with tarfile.open(destination,"r:gz") as archive:
            require(archive.getnames()==sorted(manifest),"incomplete or duplicate archive members")
            for item in archive:
                with archive.extractfile(item) as source:
                    require(hashlib.file_digest(source,"sha256").hexdigest()==manifest[item.name]["sha256"],
                            "archive checksum "+item.name)
    (destination.parent/"membres.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    public_artifacts={n:v for n,v in manifest.items() if n.startswith(("actors/","kernels/","images/"))}
    record=dict(file=destination.name,sha256=digest(destination),bytes=destination.stat().st_size,
                verified_members=len(manifest),artifacts=public_artifacts)
    (public/"artefacts.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
    print(record["sha256"],record["file"],len(manifest),"verified members")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("work","public","destination"):p.add_argument(name,type=Path)
    a=p.parse_args(); pack(a.work,a.public,a.destination)
