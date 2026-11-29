# SPDX-License-Identifier: MIT
"""Identify installed laboratory inputs without embedding host paths or usernames."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from evidence import BASE, ROOT, need


def cmd(*args):
    return subprocess.check_output(args,text=True).splitlines()[0]


def fingerprint(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def describe():
    j=ROOT.parent/"diagnostic-uefi-phase5j/novaOS/build"
    arm=Path(shutil.which("qemu-system-aarch64")).resolve(strict=True)
    share=Path(cmd("brew","--prefix","qemu"))/"share/qemu"
    q35=j/"modele5j/build/qemu-system-x86_64"
    paths={"armvirt-qemu":arm,"armvirt-efi":share/"edk2-aarch64-code.fd","armvirt-vars":share/"edk2-arm-vars.fd",
           "q35-model-5j":q35,"q35-code-5j":j/"ovmf5j-b/Build/OvmfX64/RELEASE_CLANGDWARF/FV/OVMF_CODE.fd",
           "q35-vars-5j":j/"qualification5j/inactif.fd"}
    resources={k:fingerprint(p) for k,p in paths.items()}
    baseline=json.loads((ROOT/"novaFS/docs/transactions-natives/t3/evidence/environment.json").read_bytes())
    need(resources==baseline["resources_sha256"],"laboratory inputs differ from T3")
    return dict(base=BASE,resources_sha256=resources,profiles=baseline["profiles"],
                tools=dict(rust=cmd("rustup","run","stable","rustc","--version"),
                           clang=cmd("clang","--version"),macos=cmd("sw_vers","-productVersion"),
                           build=cmd("sw_vers","-buildVersion"),arm_qemu=cmd(arm,"--version"),
                           q35_qemu=cmd(q35,"--version"),python=cmd("python3","--version"),
                           system_python=cmd("/usr/bin/python3","--version")))


if __name__=="__main__":
    print(json.dumps(describe(),sort_keys=True,indent=2))
