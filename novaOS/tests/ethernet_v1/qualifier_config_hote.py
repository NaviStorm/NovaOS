"""Exécuter les contrôles du service et des transports sur les deux ISA Darwin."""
import argparse
from pathlib import Path
import platform
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
BUILD=HERE.parents[3]/"OS-build"
CASES=("config_tests","udp_tests","tcp_tests","socle")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sortie",type=Path)
    root=cli.parse_args().sortie.resolve()
    if platform.system()!="Darwin" or platform.machine()!="arm64":
        cli.error("hôte Darwin ARM64 avec Rosetta requis")
    if BUILD.resolve() not in root.parents or shutil.disk_usage(BUILD).free<31<<30:
        cli.error("répertoire privé OS-build et réserve de construction requis")
    root.mkdir(parents=True,exist_ok=False)
    rustc=subprocess.check_output(["rustup","which","--toolchain","stable","rustc"],text=True).strip()
    for arch in ("aarch64","x86_64"):
        target=arch+"-apple-darwin"
        with (root/(arch+".log")).open("xb") as log:
            for name in CASES:
                exe=root/(name+"-"+arch)
                subprocess.run([rustc,"--edition=2024","--test",HERE/(name+".rs"),"--target",target,
                                "-Copt-level=2","-o",exe],check=True)
                log.write((target+" "+name+"\n").encode());log.flush()
                subprocess.run([exe,"--test-threads=1"],stdout=log,check=True)
        print(target,"OK")


if __name__=="__main__":
    main()
