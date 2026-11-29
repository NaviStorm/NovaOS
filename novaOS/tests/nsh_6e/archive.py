"""Archive and byte-verify exact lab artifacts using regular files and the 6D PIO image builder."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile
import tempfile

from session import LAB
from live import image
from iommu import require


def digest(stream):
    return hashlib.file_digest(stream,"sha256").hexdigest()


def collect(work, public):
    files={}
    for arch,target in (("x86_64","x86_64-unknown-none"),("aarch64","aarch64-unknown-none-softfloat")):
        release=work/"cargo"/target/"release"
        kernel=release/"novaos"
        files[f"regression/{arch}/ordinary-kernel.elf"]=work/"ordinary"/target/"release/novaos"
        files[f"cargo/{target}/release/novaos"]=kernel
        [out]=[p for p in (release/"build").glob("novaos-*/out") if (p/"shell.elf").is_file()]
        require((out/"shell.elf").read_bytes()==(out/"nsh.elf").read_bytes(),"packaged nsh differs from shell.elf")
        for name in ("nsh.elf","input-driver.bin","input-session.bin","ls.elf"):
            files[f"actors/{arch}/{name}"]=out/name
        for layout in ("fr","us"):
            profile="input-usb-nsh-"+layout
            if arch=="x86_64":
                target_file=work/(profile+".fat")
                # The native Q35 runner calls this same builder before each boot.
                with tempfile.TemporaryDirectory(dir=work) as scratch:
                    fresh=Path(scratch)/"candidate.fat"
                    image(fresh,kernel,profile)
                    if target_file.exists():
                        with fresh.open("rb") as a, target_file.open("rb") as b:
                            require(digest(a)==digest(b),"stale Q35 candidate in campaign directory")
                    else:
                        fresh.rename(target_file)
                files["pio/"+target_file.name]=target_file
            else:
                name=f"{arch}-{profile}.iso"
                files[name]=work/name
        name=f"{arch}-input-hid-nsh-us.iso"
        files[name]=work/name
        if arch=="aarch64":
            files["aarch64-input-usb-fr.iso"]=work/"aarch64-input-usb-fr.iso"
    for name in ("6b1-reg.iso","6c-reg.iso"):
        files["regression/"+name]=work/name
    manifest={}
    for name,path in files.items():
        require(path.is_file() and not path.is_symlink(),"expected regular campaign artifact")
        with path.open("rb") as src:
            manifest[name]=dict(bytes=path.stat().st_size,sha256=digest(src))
    (public/"artefacts.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
    return files,manifest


def verify(path, expected):
    with tarfile.open(path,mode="r:gz") as archive:
        members=archive.getmembers()
        require(len(members)==len(expected) and {i.name for i in members}==set(expected),"unexpected archive members")
        for member in members:
            want=expected[member.name]
            require(member.isfile() and member.size==want["bytes"],"archive member attributes")
            with archive.extractfile(member) as src:
                require(digest(src)==want["sha256"],"archive member digest")


def pack(work,public,dest):
    files,manifest=collect(work,public)
    expected=dict(manifest)
    for path in sorted(public.iterdir()):
        # These two records are finalized only after archival and scratch removal.
        if path.name in {"cloture.json","SHA256SUMS"}: continue
        require(path.is_file() and not path.is_symlink(),"unexpected evidence input")
        name="preuves/"+path.name
        files[name]=path
        with path.open("rb") as src:
            expected[name]=dict(bytes=path.stat().st_size,sha256=digest(src))
    with dest.open("xb") as output, tarfile.open(fileobj=output,mode="w:gz",compresslevel=6) as archive:
        for name,path in sorted(files.items()):
            info=tarfile.TarInfo(name)
            info.size=expected[name]["bytes"]
            info.mode=0o644
            with path.open("rb") as src:
                archive.addfile(info,src)
    verify(dest,expected)
    with dest.open("rb") as src: print(digest(src),dest.name)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work",type=Path)
    parser.add_argument("public",type=Path)
    parser.add_argument("--output",type=Path,help="new durable archive file")
    args=parser.parse_args()
    if args.output: pack(args.work,args.public,args.output)
    else: collect(args.work,args.public)
