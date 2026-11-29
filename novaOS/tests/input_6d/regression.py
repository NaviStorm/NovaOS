"""Boot rebuilt 6B.1 and 6C kernels without an input grant, using file-backed media."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from guest import NOVA, Monitor, qualification
from live import Console, connect


def cell(folder, iso, profile):
    with tempfile.TemporaryDirectory(dir=folder) as tmp, ExitStack() as handles:
        wd = Path(tmp)
        disk = wd / "internal.raw"
        disk.write_bytes(bytes(1024 * 1024))
        with (wd / "errors").open("wb") as log:
            cmd = ["sh", str(NOVA / "scripts/qemu.sh"), "-display", "none", "-monitor", "none", "-S",
                   "-qmp", "stdio", "-serial", "unix:serial,server=on,wait=off",
                   "-drive", "if=none,id=internal6d,format=raw,file=internal.raw",
                   "-device", "ide-hd,bus=ide.1,drive=internal6d"]
            env = dict(os.environ, NOVA_ARCH="x86_64", NOVA_VCPUS="4", NOVA_ISO=str(iso))
            proc = subprocess.Popen(cmd, cwd=wd, env=env, stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=log, bufsize=0)
            def stop():
                if proc.poll() is None:
                    proc.terminate()
                    try: proc.wait(timeout=5)
                    except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            handles.callback(stop)
            q = Monitor(proc)
            serial = Console(handles.enter_context(connect(wd, "serial")))
            q.call("cont")
            serial.until(b"NovaOS v", timeout=60)
            before = q.disk()
            serial.until(b"refus=R00", timeout=75)
            after = q.disk()
            text = serial.log.decode(errors="replace")
            cpus = len(q.call("query-cpus-fast"))
            smp = sorted(set(re.findall(r"SMP cpu=(\d+) materiel=(\d+)", text)))
            if cpus != 4 or len(smp) != 4 or after != before:
                raise ValueError((cpus, smp, before, after, text[-1000:]))
            if profile=="6c" and not re.search(r"NOVA6C prefixe RAM refus=\w+",text):
                raise ValueError("missing NOVALOGS refusal without grant")
            if "INPUT6D" in text or disk.read_bytes() != bytes(1024 * 1024):
                raise ValueError("unexpected input or disk modification")
            refused = re.findall(r"NOVA6C prefixe RAM refus=(\w+)",text)
            return {"profile":profile,"cpus":cpus,"smp":smp,"terminal":"R00",
                    "novalogs_refusal":refused,"internal_before":before,"internal_after":after,
                    "image_sha256": hashlib.sha256(iso.read_bytes()).hexdigest()}


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("worktrees","tmp","result"): p.add_argument(arg,type=Path)
    a=p.parse_args()
    result=[]
    with qualification(a.worktrees,{}):
        for profile in ("6b1","6c"):
            result.append(cell(a.tmp,(a.tmp/(profile+"-reg.iso")).resolve(),profile))
            a.result.write_text(json.dumps(result,indent=2)+"\n")
            print(profile,"OK",flush=True)
