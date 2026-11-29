"""Preserve the exact qualified binaries, images and public evidence outside campaign scratch."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import tempfile
import zipfile
from evidence import PUBLIC,TARGETS,sha
from oracle import require
from verify import verify


def pack(scratch,public,directory):
    require(scratch.parent.name=="tmp" and directory.parent==scratch.parent.parent and
            not directory.exists() and shutil.disk_usage(directory.parent).free>=30<<30,"archive location/reserve")
    verify(public/PUBLIC)
    with zipfile.ZipFile(public/PUBLIC) as evidence:
        report=json.loads(evidence.read("manifest.json"))
        row=json.loads(evidence.read("q35-nominal-512.json"))[0]
        regression=json.loads(evidence.read("regressions.json"))
    files={"public/"+PUBLIC:public/PUBLIC}
    for arch,target in TARGETS.items():
        elf=scratch/"cargo"/target/"release/novaos"
        require(sha(elf)==report["kernels"][arch],"image changed")
        files[f"kernel/{arch}.elf"]=elf
        deps=(elf.parent/"novaos.d").read_text()
        out,=[a.parent for a in elf.parent.glob("build/novaos-*/out/nsh.elf") if str(a) in deps]
        for name in ("nsh.elf","input-driver.bin","input-session.bin","storage-relay.bin","storage-media.bin",
                     "storage-disk.bin","cat.elf","cp.elf","ls.elf"):
            files[f"actors/{arch}/{name}"]=out/name
    boot=scratch/f"boot-q35-{row['boot_media']}.fat"
    require(sha(boot)==row["boot_media"],"Q35 medium")
    files["media/q35-shared.fat"]=boot
    arm=scratch/"aarch64-input-usb-nsh-6f-us.iso"
    require(sha(arm)==regression["native-aarch64-nominal-512"]["boots"][0]["boot_media_sha256"],"ArmVirt medium")
    files["media/"+arm.name]=arm
    for r in regression["previous"]:
        img=scratch/(r["profile"]+"-reg.iso")
        require(sha(img)==r["image_sha256"],"regression medium")
        files["media/"+img.name]=img
    for name in ("host-prior","host-6f","host-examples","host-oracle","host-6f-archive","historical"):
        files[f"host/{name}.log"]=scratch/(name+".log")
    # The private archive retains the original regression witnesses without republishing machine-local metadata.
    for pattern in ("reg-6*.json","hid-refusal-*.json","native-*-nominal-*.json","framed-*-separate-novalogs-4096.json",
                    "console-x86_64.json","regressions.json"):
        for path in scratch.glob(pattern):files["regression/"+path.name]=path
    members={n:dict(bytes=p.stat().st_size,sha256=sha(p)) for n,p in sorted(files.items())}
    with tempfile.TemporaryDirectory(dir=directory.parent,prefix=".archive-6f1-") as parent:
        staging=Path(parent)/directory.name
        staging.mkdir(mode=0o700)
        output=staging/"qualification-6f1.tar.gz"
        with output.open("xb") as sink,gzip.GzipFile(fileobj=sink,mode="wb",filename="",mtime=0) as zipped,tarfile.open(fileobj=zipped,mode="w|") as archive:
            for name in members:
                info=tarfile.TarInfo(name);info.size=members[name]["bytes"];info.mode=0o600
                with files[name].open("rb") as src:archive.addfile(info,src)
        with tarfile.open(output,"r:gz") as archive:
            require(archive.getnames()==list(members),"archive members")
            for entry in archive:
                with archive.extractfile(entry) as src:
                    require(hashlib.file_digest(src,"sha256").hexdigest()==members[entry.name]["sha256"],entry.name)
        index=staging/"membres.json"
        index.write_text(json.dumps(members,indent=2,sort_keys=True)+"\n")
        (staging/"SHA256SUMS").write_text(f"{sha(output)}  {output.name}\n{sha(index)}  {index.name}\n")
        record=dict(archive=output.name,bytes=output.stat().st_size,sha256=sha(output),
                    verified_members=len(members),artifacts={k:v for k,v in members.items() if k.startswith(("actors/","kernel/","media/"))})
        staging.rename(directory)
    (public/"artefacts.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
    print(record["verified_members"],"verified members",record["sha256"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("scratch","public","directory"):p.add_argument(n,type=Path)
    a=p.parse_args();pack(a.scratch.resolve(strict=True),a.public.resolve(strict=True),a.directory.resolve())
