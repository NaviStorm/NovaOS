"""Exercise the real foreground terminal entry point with public fictitious input."""
import errno
import json
import os
from pathlib import Path
import pty
import select
import subprocess
import sys
import time


def trial(arch, layout, status, *, entry=None, commands=None, closed=None):
    master, slave = pty.openpty()
    shell = Path(__file__).with_name("session.py")
    process = subprocess.Popen(entry or [sys.executable, "-B", str(shell),arch,layout,"console"],
                               stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    pending = bytearray()
    def until(token, seconds=75):
        deadline = time.monotonic()+seconds
        while token not in pending:
            remaining = deadline-time.monotonic()
            if remaining<=0 or not select.select([master],[],[],remaining)[0]:
                raise TimeoutError((arch,token,bytes(pending[-600:])))
            try:
                data=os.read(master,8192)
            except OSError as err:
                if err.errno!=errno.EIO: raise
                data=b""
            if not data: raise EOFError(bytes(pending[-600:]))
            pending.extend(data)
        del pending[:pending.index(token)+len(token)]
    try:
        until(b"nsh> ")
        # All characters reach the guest through QMP keystrokes and the native xHCI route.
        text = "été" if layout=="fr" else "Console"
        os.write(master,("echo "+text+"\r").encode())
        until(("\r\n"+text+"\r\n").encode())
        until(b"nsh> ")
        for command, expected in commands or ():
            os.write(master,(command+"\r").encode())
            # Ignore cursor redraws while typing. ENTER emits a line boundary.
            until(b"\r\n")
            if expected: until(expected)
            until(b"nsh> ")
        if status:
            os.write(master,f"exit {status}\r".encode())
            until(f"status {status}".encode(),30)
        else:
            os.write(master,b"\x04")
            until(closed or f"{arch} {layout} console OK".encode(),30)
        if process.wait(5)!=status: raise RuntimeError("console exit")
        return dict(arch=arch,layout=layout,case="foreground-pty",echo=True,eof=status==0,host_exit=status)
    finally:
        if process.poll() is None:
            # Give the frontend the opportunity to drain its keyboard and leave the shared lock.
            try: os.write(master,b"\x1d")
            except OSError: pass
            try: process.wait(18)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(5)
        os.close(master)


if __name__=="__main__":
    rows = []
    target = Path(os.environ["NOVAOS_TMPDIR"])/"operator.json"
    for arch,layout in (("x86_64","fr"),("aarch64","us")):
        for status in (0,7):
            rows.append(trial(arch,layout,status))
            target.write_text(json.dumps(rows,indent=2)+"\n")
            print(arch,layout,"foreground exit",status,"OK",flush=True)
