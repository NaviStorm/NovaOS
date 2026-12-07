# SPDX-License-Identifier: MIT
"""Keep only actual guest/reader/measurement binaries, boot media and unique host test executables."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from evidence import ARCHES, need, sha


def archive(work, dest, public):
    dest.mkdir(mode=0o700,exist_ok=False)
    index={}
    zpath=dest/"binaires-t5.zip"
    with ZipFile(zpath,"x") as z:
        def retain(name, path):
            need(path.is_file() and not path.is_symlink() and name not in index,"binary " + str(path))
            buf=path.read_bytes()
            info=ZipInfo(name)
            info.compress_type=ZIP_DEFLATED
            z.writestr(info,buf)
            index[name]=dict(bytes=len(buf),sha256=sha(buf))

        for isa in ARCHES:
            target="aarch64-unknown-none-softfloat" if isa=="aarch64" else "x86_64-unknown-none"
            for variant in ("nominal","cuts","costs"):
                frozen=work/"frozen"/variant/isa
                retain(f"{variant}/{isa}/novaos.elf",frozen/"novaos.elf")
                if isa=="aarch64":
                    retain(f"{variant}/{isa}/boot.iso",frozen/"boot.iso")
            previous = work / "first-pass/frozen/costs" / isa
            if previous.is_dir():
                retain("comparison/"+isa+"/novaos.elf", previous/"novaos.elf")
                if isa == "aarch64":
                    retain("comparison/"+isa+"/boot.iso", previous/"boot.iso")
            for profile, folder in (("meter-base","meters-target"),("meter-t5","meter-candidate")):
                obj=work/folder/target/"release/novaos"
                if profile=="meter-base" and not obj.is_file():
                    obj=work/"meter-base"/target/"release/novaos"
                retain(f"{profile}/{isa}/novaos.elf",obj)
            triple=isa+"-apple-darwin"
            retain("host/"+isa+"/p9-t4-reader",work/("p9-t4-"+isa))
            retain("host/"+isa+"/t5-measure",work/"target"/triple/"release/examples/t5-measure")
            retain("host/"+isa+"/block-wire",work/("block-wire-"+triple))
            log=(work/"logs"/("host-"+triple+".log")).read_text()
            tests=re.findall(r"^\s*Running [^\n(]+ \(([^)]+)\)",log,re.M)
            need(len(tests)>=14,"recorded test binaries")
            for name in tests:
                p=Path(name).resolve(strict=True)
                need(p.is_relative_to(work/"target"/triple/"release/deps"),"unexpected test path")
                retain("host/"+isa+"/tests/"+p.name,p)

        retain("host/fixture-reader",work/"outils-hotes/aarch64-apple-darwin/release/novafs")
        for src in ("before-first","before-traced"):
            for member in ("novaos.elf","boot.iso"):
                retain(src+"/"+member,work/src/member)
        with ZipFile(public) as proofs:
            manifest = json.loads(proofs.read("manifest.json"))
            for name, expected in manifest["kernels"].items():
                need(index[name+"/novaos.elf"]["sha256"] == expected, "qualified guest ELF " + name)
            for isa in ARCHES:
                for version in ("base", "t5"):
                    first = json.loads(proofs.read("save/selection.json"))["accepted"][0]
                    saved = json.loads(proofs.read(f"save/series-{first:02}-{version}-{isa}-512.result.json"))
                    need(index[f"meter-{version}/{isa}/novaos.elf"]["sha256"] == saved["kernel_sha256"], "meter binary " + isa)
                path = f"comparison/tx-cost-{isa}-512.json"
                if path in proofs.namelist():
                    old = json.loads(proofs.read(path))
                    need(index[f"comparison/{isa}/novaos.elf"]["sha256"] == old["kernel_sha256"], "comparison ELF " + isa)
            for directory, file in (("before-first","boot-1"),("before-traced","traced-3")):
                run = json.loads(proofs.read(f"before/{file}.json"))
                need(index[directory+"/novaos.elf"]["sha256"] == run["kernel"], directory+" ELF")
                need(index[directory+"/boot.iso"]["sha256"] == run["boot"]["boot_media_sha256"], directory+" ISO")
            media=set()
            for name in proofs.namelist():
                if not name.endswith(".json") or not name.startswith(("saturation/","guest/","comparison/")):
                    continue
                r=json.loads(proofs.read(name))
                if not isinstance(r,dict) or r.get("arch")!="x86_64" or "boot" not in r:
                    continue
                b=r["boot"]
                media.add(b.get("boot_media") or b["boot_media_sha256"])
        for digest in sorted(media):
            file=work/("boot-q35-"+digest+".fat")
            need(sha(file.read_bytes())==digest,"Q35 medium changed")
            retain("q35/"+file.name,file)
        # Keep the exact Q35 medium for each detailed cost window as well.
        for file in sorted((work/"logs").glob("tx-cost-x86_64-*.json")):
            b=json.loads(file.read_bytes())["boot"]
            name="boot-q35-"+b["boot_media"]+".fat"
            if "q35/"+name not in index:
                retain("q35/"+name,work/name)
    with ZipFile(zpath) as z:
        need(set(z.namelist())==set(index),"binary inventory")
        for name,meta in index.items():
            data=z.read(name)
            need(sha(data)==meta["sha256"] and len(data)==meta["bytes"],name)
    idx=dest/"membres.json"
    idx.write_text(json.dumps(index,sort_keys=True,indent=2)+"\n")
    paths=[zpath,idx]
    sums="".join(sha(p.read_bytes())+"  "+p.name+"\n" for p in paths)
    (dest/"SHA256SUMS").write_text(sums)
    return dict(archive=zpath.name,bytes=zpath.stat().st_size,members=len(index),sha256=sha(zpath.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("work","destination","public"):p.add_argument(name,type=Path)
    args=p.parse_args()
    print(json.dumps(archive(args.work.resolve(strict=True),args.destination,args.public),indent=2))
