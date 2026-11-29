"""Focus the QEMU window to type. Only the read-only laboratory CD is attached."""
import argparse
import os
from pathlib import Path
import subprocess
from guest import NOVA, qualification

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("worktrees", type=Path)
    p.add_argument("tmp", type=Path)
    p.add_argument("layout", choices=("fr","us"))
    a=p.parse_args()
    image=(a.tmp/f"x86_64-input-ps2-{a.layout}.iso").resolve(strict=True)
    env=dict(os.environ, NOVA_ARCH="x86_64", NOVA_VCPUS="1", NOVA_ISO=str(image))
    with qualification(a.worktrees,{}):
        subprocess.run(["sh",str(NOVA/"scripts/qemu.sh"),"-monitor","none","-serial","stdio"],
                       cwd=a.tmp,env=env,check=True)
