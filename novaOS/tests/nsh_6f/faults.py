"""QEMU transaction oracle on the ordinary P9 storage service (separate from keyboard tests)."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from volume import NOVA, digest, require
from coexist import qualification_for

sys.path.insert(0, str(NOVA/"tests"))
from erreurs_stockage_classique import essai

def main():
    tmp = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    trees = NOVA.parents[1]
    require(tmp.parent == (trees/"tmp").resolve() and shutil.disk_usage(tmp).free > 30*(1<<30), "reserve")
    tools = tmp/"outils-hotes/aarch64-apple-darwin/release"
    library, = (tools/"deps").glob("libnovafs-*.rlib")
    generator = tmp/"volume-pannes"
    subprocess.run(["rustup","run","stable","rustc","--edition=2024","-O","--target","aarch64-apple-darwin",
                    "-L","dependency="+str(tools/"deps"),"--extern","novafs="+str(library),
                    str(NOVA/"tests/volume_erreurs_p9.rs"),"-o",str(generator)],check=True)
    dest=tmp/"pannes"
    dest.mkdir(exist_ok=True)
    for arch,target in (("x86_64","x86_64-unknown-none"),("aarch64","aarch64-unknown-none-softfloat")):
        for sector in (512,4096):
            rows=[]
            args=SimpleNamespace(arch=arch,secteur=sector,rapport=dest/"result.json",
                                 noyau=tmp/"cargo"/target/"release/novaos",lecteur=tools/"novafs",generateur=generator)
            with qualification_for(trees,"write-fault"):
                for point in ("ecriture","f1","f2","succes"):
                    rows.append(essai(args,point))
            (tmp/f"p9-faults-{arch}-{sector}.json").write_text(json.dumps(rows,indent=2)+"\n")
        with qualification_for(trees,"p9-contention"):
            env=dict(os.environ,NOVA_ARCH=arch,NOVA_KERNEL_ELF=str(tmp/"cargo"/target/"release/novaos"),
                     CARGO_TARGET_DIR=str(tmp/"outils-hotes"))
            with tempfile.TemporaryDirectory(dir=tmp) as folder:
                evidence=Path(folder)/"concurrent"
                subprocess.run([sys.executable,"-B",str(NOVA/"tests/exec_ticket_tmp.py"),"--secteur","4096","--preuves",str(evidence)],
                               check=True,env=env)
                summary=json.loads((evidence/"resultats.json").read_text())
                summary["kernel_sha256"]=digest(Path(env["NOVA_KERNEL_ELF"]))
                summary["allocation_oracle"]=(evidence/"blocs-physiques.txt").read_text()
                require((evidence/"catalogue-avant.txt").read_bytes()==(evidence/"catalogue-apres.txt").read_bytes(),
                        "public data changed under contention")
                (tmp/f"p9-contention-{arch}.json").write_text(json.dumps(summary,indent=2)+"\n")
                shutil.copyfile(evidence/"invite.serial",dest/f"concurrent-{arch}.serial")
        from bloc import Bench
        with qualification_for(trees,"block-retirement"):
            directory=Path(tempfile.mkdtemp(prefix="retrait-"+arch+"-",dir=dest))
            bench=Bench(directory,arch,4096)
            bench.env["NOVA_KERNEL_ELF"]=str(tmp/"cargo"/target/"release/novaos")
            raw=bytearray(1<<20)
            raw[8192:12288]=bytes(0x71+i%83 for i in range(4096))
            bench.image.write_bytes(raw)
            initial=digest(bench.image)
            checks={}
            for scenario in ("dma-fence","dma-flight"):
                flight=scenario=="dma-flight"
                serial=bench.run(scenario,debug="" if flight else None,flight=flight,diagnostic=True)
                if flight:
                    require("DMA quarantaine cadres epingles" in serial and "DMA utilisateurs bilan OK" in serial,
                            "missing quarantine during I/O")
                else:
                    require(serial.count("erreur=Err(Fault) faute=Err(Fault) temoin=true")==2 and "DMA bilan Ok(())" in serial,
                            "directional DMA")
                require(digest(bench.image)==initial,"unexpected disk write")
                checks[scenario]=[line for line in serial.splitlines() if "DMA " in line]
            (tmp/f"block-retirement-{arch}.json").write_text(json.dumps(dict(kernel_sha256=digest(tmp/"cargo"/target/"release/novaos"),
                   protected_sha256=initial,sector=4096,checks=checks),indent=2)+"\n")

if __name__=="__main__":
    main()
