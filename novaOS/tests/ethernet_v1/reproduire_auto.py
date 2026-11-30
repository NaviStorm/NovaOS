"""Qualifier DHCP/DNS sur un lien QEMU privé. Sorties sous OS-build, verrou commun par VM."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from qualifier_ipv4 import REPO

HERE=Path(__file__).resolve().parent
CASES=("auto-shell","config-shell","tcp4","udp","reseau")

def run(root,command,log):
    with (root/log).open("xb") as dest:
        subprocess.run(command,stdout=dest,stderr=subprocess.STDOUT,check=True,
                       env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sortie",type=Path)
    args=parser.parse_args()
    root=args.sortie.resolve()
    build=(REPO.parent/"OS-build").resolve(strict=True)
    if build not in root.parents or shutil.disk_usage(build).free < (32<<30):
        parser.error("répertoire neuf dans OS-build et réserve requise")
    root.mkdir(exist_ok=False,parents=True)
    run(root,[sys.executable,HERE/"qualifier_auto_hote.py",root/"hotes"],"hotes.log")
    kit=root/"sdk";kit.mkdir();archive=kit/"sdk-source.tar.gz"
    run(root,[sys.executable,HERE/"sdk_udp.py","--pack",archive],"sdk.log")
    with tarfile.open(archive) as t:t.extractall(kit/"source",filter="data")
    for arch in ("aarch64","x86_64"):
        run(root,[sys.executable,kit/"source/sdk.py","--protocol","auto","--arch",arch,"--out",kit/arch],"sdk-"+arch+".log")
    for arch in ("q35","arm"):
        for case in CASES:
            if shutil.disk_usage(build).free<31<<30:raise RuntimeError("réserve disque")
            run(root,[sys.executable,HERE/"qualifier_ipv4.py",root/"invites","--arch",arch,"--cas",case],
                f"{arch}-{case}.log")
            print(arch,case,"OK",flush=True)
if __name__=="__main__":
    main()
