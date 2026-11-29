# SPDX-License-Identifier: MPL-2.0
"""Run the identical retained-reply regression assertion against an isolated T3 source archive."""
import io
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

BASE = "26414c40dcd3ed919e6f183dbe1d2228fc64f3fd"
CASE = "retained_proof_survives_later_failure_and_exact_replay_is_io_free"
ROOT = Path(__file__).resolve().parents[3]


def main():
    scratch = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    if scratch.parent != ROOT.parent/"tmp":
        raise ValueError("dedicated scratch required")
    paths = ["novaFS/"+p for p in (".cargo","Cargo.toml","Cargo.lock","build.rs","src","lab","examples")]
    paths.extend(("novaOS/abi/file_tx.rs","novaOS/user/novafs/transactions.rs","novaOS/user/novafs/transactions"))
    sources = subprocess.check_output(["git","archive","--format=tar",BASE,"--",*paths],cwd=ROOT)
    with tempfile.TemporaryDirectory(dir=scratch) as private:
        root = Path(private)
        with tarfile.open(fileobj=io.BytesIO(sources)) as archive:
            archive.extractall(root, filter="data")
        tests = root/"novaFS/tests"
        tests.mkdir()
        shutil.copytree(ROOT/"novaFS/tests/common",tests/"common")
        # The two independent test modules at the end use T4-specific interfaces.
        # The body of the regression assertion itself is identical on both revisions.
        current = (ROOT/"novaFS/tests/transactions_t4.rs").read_text()
        body,sep,_ = current.partition('#[cfg(target_os = "macos")]')
        if not sep or "fn "+CASE not in body:
            raise ValueError("regression harness changed")
        (tests/"transactions_t4.rs").write_text(body)
        for arch in ("aarch64","x86_64"):
            env = dict(os.environ, NOVAFS_TARGET=arch+"-apple-darwin", CARGO_TARGET_DIR=str(scratch/"base-target"))
            cmd = ["sh","novaFS/lab/run","test","--offline","--features","experimental-transactions",
                   "--test","transactions_t4","--",CASE,"--exact","--nocapture"]
            p = subprocess.run(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            if (p.returncode==0 or "left: 22" not in p.stdout or "right: 0" not in p.stdout or
                "owner=1 id=1 op=" not in p.stdout or "1 failed" not in p.stdout):
                raise RuntimeError("T3 failed to reproduce the expected mismatch: "+p.stdout[-900:])
            (scratch/"logs"/("t3-before-"+arch+".log")).write_text(
                f"T3_BASE {BASE} {arch} {CASE}\n"+"\n".join(line for line in p.stdout.splitlines()
                if line.startswith(("assertion ", "  left:", " right:", "test result:")))+"\n")


if __name__=="__main__":
    main()
