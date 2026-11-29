# SPDX-License-Identifier: MIT
"""Retain the actual tested executables and media, separate from publishable observations."""
from argparse import ArgumentParser
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from evidence import ARCHES, need


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def collect(work, public):
    files={"proof/qualification-t4.zip": public}
    with ZipFile(public) as z:
        for profile,isa,kernel,medium in json.loads(z.read("manifest.json"))["binaries"]:
            frozen=work/"frozen"/profile/isa
            elf=frozen/"novaos.elf"
            boot=frozen/"boot.iso" if isa=="aarch64" else work/("boot-q35-"+medium+".fat")
            need(digest(elf)==kernel and digest(boot)==medium, "stale binary or boot medium")
            files[f"guests/{profile}/{isa}/novaos.elf"]=elf
            files[f"media/{medium}{boot.suffix}"]=boot
    for isa in ARCHES:
        target=isa+"-apple-darwin"
        deps=work/"target"/target/"release/deps"
        for name in ("transactions_t4","transactions_t3","transactions_t3_pressure","transactions_t2","p7_secure","p9_pannes"):
            matches=[p for p in deps.glob(name+"-*") if p.is_file() and os.access(p,os.X_OK)]
            need(len(matches)==1, f"{name}/{isa}: ambiguous or missing test executable")
            files[f"host/{target}/{name}"]=matches[0]
        files[f"host/{target}/novafs"]=work/"outils-hotes"/target/"release/novafs"
    return files


def save(work, public, destination):
    need(not destination.exists() and not destination.is_relative_to(work), "new permanent destination required")
    files=collect(work,public)
    with tempfile.TemporaryDirectory(dir=destination.parent,prefix=".t4-archive-") as tmp:
        stage=Path(tmp)/destination.name
        stage.mkdir(mode=0o700)
        bundle=stage/"binaires-t4.zip"
        index={}
        with ZipFile(bundle,"x") as z:
            for name,p in sorted(files.items()):
                index[name]={"sha256":digest(p),"bytes":p.stat().st_size}
                info=ZipInfo(name)
                info.compress_type=ZIP_DEFLATED
                info.external_attr=(0o700 if os.access(p,os.X_OK) else 0o600)<<16
                with p.open("rb") as source, z.open(info,"w") as target:
                    shutil.copyfileobj(source,target)
        with ZipFile(bundle) as z:
            need(z.namelist()==list(index),"private inventory")
            for name,member in index.items():
                with z.open(name) as stream:
                    need(hashlib.file_digest(stream,"sha256").hexdigest()==member["sha256"]
                         and z.getinfo(name).file_size==member["bytes"],name)
        members=stage/"membres.json"
        members.write_text(json.dumps(index,sort_keys=True,indent=2)+"\n")
        (stage/"SHA256SUMS").write_text("".join(digest(p)+"  "+p.name+"\n" for p in (bundle,members)))
        stage.rename(destination)
    return {"archive":bundle.name,"bytes":(destination/bundle.name).stat().st_size,
            "sha256":digest(destination/bundle.name),"members":len(index)}


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for key in ("work","public","destination"):
        p.add_argument(key,type=Path)
    args=p.parse_args()
    print(json.dumps(save(args.work.resolve(strict=True),args.public.resolve(strict=True),
                          args.destination.resolve()),indent=2,sort_keys=True))
