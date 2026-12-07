"""Negative tests on the explicit serial HID fixture, never used by a native USB session."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from session import LAB
from guest import Monitor, NOVA, attach, qualification, record, report
from live import Console, connect
from iommu import require


def trial(arch, case, tmp):
    iso = tmp / f"{arch}-input-hid-nsh-us.iso"
    with tempfile.TemporaryDirectory(dir=tmp) as folder, ExitStack() as resources:
        folder = Path(folder)
        medium = folder / "internal.raw"
        medium.write_bytes(bytes(1 << 20))
        device = "ide-hd,bus=ide.1" if arch == "x86_64" else "virtio-blk-pci"
        env = dict(os.environ, NOVA_ARCH=arch, NOVA_ISO=str(iso), NOVA_VCPUS="2")
        cmd = ["sh", str(NOVA/"scripts/qemu.sh"), "-display","none","-monitor","none","-S",
               "-qmp","stdio","-serial","unix:serial,server=on,wait=off",
               "-drive","if=none,id=internal6d,file=internal.raw,format=raw",
               "-device",device+",drive=internal6d"]
        process = subprocess.Popen(cmd, cwd=folder, env=env, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        def close():
            if process.poll() is None:
                process.terminate()
                try: process.wait(5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        resources.callback(close)
        q = Monitor(process)
        sock = resources.enter_context(connect(folder,"serial"))
        c = Console(sock)
        q.call("cont")
        c.until(b"nsh> ",timeout=60)
        before = q.disk()
        attach(sock,1)
        report(sock,1,0,4)
        c.until(b"nsh> a")
        report(sock,1)
        if case == "short-report":
            record(sock,bytes([2,1,0,0,0,0]))
        elif case == "stale-generation":
            report(sock,2,0,5)
        elif case == "detached":
            record(sock,bytes([3,1,0,0,0]))
        elif case == "frame-timeout":
            sock.sendall(bytes([13,2,1]))
        else:
            raise ValueError(case)
        c.until(b"INPUT6D terminal ")
        mark = c.log.index(b"INPUT6D terminal ")
        c.until(b"\n", mark)
        verdict = bytes(c.log[mark:]).splitlines()[0].decode()
        require(b"Keyboard unavailable. Pending input discarded." in c.log, "loss not reported")
        require(b"Exit(0))" in c.log, "foreign session did not pass")
        require("Ok(())" in verdict if case=="detached" else "Err(" in verdict, "wrong verdict")
        require(q.disk()==before and medium.read_bytes()==bytes(1<<20),"internal medium changed")
        with iso.open("rb") as stream:
            image_hash=hashlib.file_digest(stream,"sha256").hexdigest()
        return dict(arch=arch,case=case,source="synthetic HID framing",vcpus=2,verdict=verdict,
                    storage_before=before,storage_after=q.disk(),foreign_denied=True,
                    image_sha256=image_hash)


if __name__ == "__main__":
    tmp = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    out = tmp/"fixtures.json"
    rows = []
    with qualification(LAB.parents[3],{}):
        for arch in ("x86_64","aarch64"):
            for case in ("short-report","stale-generation","detached","frame-timeout"):
                rows.append(trial(arch,case,tmp))
                out.write_text(json.dumps(rows,indent=2)+"\n")
                print(arch,case,"OK",flush=True)
