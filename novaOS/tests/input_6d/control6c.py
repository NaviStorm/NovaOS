"""Run one storage-only 6C control with the original image, firmware, plugin and signer."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

NOVA=Path(__file__).resolve().parents[2]
SCRIPTS=NOVA/"boot/live-6c"


def run(tmp, archive, base5j):
    if not os.environ.get("CLE_RECUS_LABO"):
        raise ValueError("Le banc historique exige sa référence privée au signataire 5M.")
    if shutil.disk_usage(tmp).free < (30<<30)+(512<<20):
        raise ValueError("Réserve de campagne insuffisante.")
    dest=tmp/"continuite-novalogs"
    dest.mkdir(mode=0o700)
    image=(archive/"laboratoire-68mio.img").read_bytes()
    if hashlib.sha256(image).hexdigest()!="3d78315015d8eea8dcf26ca90ad7974a5e23b9c87339cd6c854744fe030dc1cc":
        raise ValueError("Image de contrôle 6C inconnue")
    stage=dest/"stage"
    stage.mkdir()
    with tarfile.open(archive/"etages-exacts.tar.gz") as packaged:
        candidates=[member.name.rsplit("/",1)[0] for member in packaged.getmembers()
                    if member.isfile() and member.name.endswith("/stage/NOVAOS.ELF")
                    and packaged.extractfile(member).read() in image]
        if len(candidates)!=1:
            raise ValueError("Étage 6C ambigu")
        for name in ("BOOTX64.EFI","NOVAOS.ELF"):
            (stage/name).write_bytes(packaged.extractfile(candidates[0]+"/"+name).read())
    (dest/"novaos-live.img").write_bytes(image)
    del image
    shutil.copyfile(archive/"nominal-symboles.elf",dest/"noyau-symbolise.elf")
    def execute(script,*args):
        subprocess.run([sys.executable,"-B",SCRIPTS/script,*args],cwd=NOVA.parent,check=True)
    execute("qualification_native.py",dest/"cellules",dest,dest,
            archive/"OVMF_CODE-labo.fd",archive/"temoin-smp.dylib",base5j,"--cellule","cpu-1")
    result=tmp/"temoin-novalogs.zip"
    execute("contrelecture_6c.py","archiver",result,"cpu-1="+str(dest/"cellules/cpu-1"))
    execute("contrelecture_6c.py","verifier",result)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","archive","base5j"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    run(a.tmp.resolve(),a.archive.resolve(),a.base5j.resolve())
