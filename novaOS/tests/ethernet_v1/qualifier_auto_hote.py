"""Code réel de DHCP/DNS et contrôles historiques sur Darwin natif et sous Rosetta."""
import argparse
from pathlib import Path
import shutil
import subprocess
from qualifier_config_hote import HERE, BUILD, CASES

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sortie",type=Path)
    out=parser.parse_args().sortie.resolve()
    if BUILD.resolve() not in out.parents or shutil.disk_usage(BUILD).free < (31<<30):
        parser.error("répertoire privé sous OS-build et réserve de 30 Gio nécessaires")
    out.mkdir(parents=True,exist_ok=False)
    rustc=subprocess.check_output(["rustup","which","--toolchain","stable","rustc"],text=True).strip()
    for arch in ("aarch64","x86_64"):
        triple=arch+"-apple-darwin"
        with (out/(arch+".log")).open("xb") as log:
            for name in ("auto_tests",*CASES):
                exe=out/(arch+"-"+name)
                cfg=["--cfg","ethernet_config","--cfg","ethernet_auto"] if name=="auto_tests" else []
                subprocess.run([rustc,"--edition=2024","--test",*cfg,HERE/(name+".rs"),
                                "--target",triple,"-Copt-level=2","-o",exe],check=True)
                log.write((triple+" "+name+"\n").encode());log.flush()
                subprocess.run([exe,"--test-threads=1"],stdout=log,check=True)
                exe.unlink()
        print(triple,"OK")
if __name__=="__main__":
    main()
