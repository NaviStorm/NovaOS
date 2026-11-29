# SPDX-License-Identifier: MIT
"""Instrument the qualified T4 sources in a disposable export. No engine policy changes."""
import os
from pathlib import Path
import subprocess
import tarfile

BASE = "8ae6dd5918aa382e5c5a70bb2b3f3cecc9c9ca92"
ROOT = Path(__file__).resolve().parents[3]

def main():
    tmp = Path(os.environ["NOVAOS_TMPDIR"]).resolve(strict=True)
    if tmp.parent != ROOT.parent / "tmp":
        raise ValueError("private lab scratch")
    src = tmp / "before"
    src.mkdir()
    with subprocess.Popen(["git", "archive", BASE, "components", "novaFS", "novaOS"], cwd=ROOT,
                          stdout=subprocess.PIPE) as p:
        with tarfile.open(fileobj=p.stdout, mode="r|") as t:
            t.extractall(src, filter="data")
        if p.wait():
            raise ValueError("baseline export")
    path = src / "novaOS/user/novafs/files/tmp_store.rs"
    code = path.read_text()
    for statement, label in [
        ("let file = fs.create_at(self.id, &entry, Kind::File)?;", "record-create"),
        ("fs.prepare_write_id(file.id, 0, &record)?.commit()?;", "record-write"),
        ("let dir = fs.create_at(self.id, &directory, Kind::Directory)?;", "directory-create"),
    ]:
        assert code.count(statement) == 1
        replacement = statement.replace(")?.commit()?", ").and_then(|p| p.commit())?").replace(
            "?;", ".map_err(|e| { let m=alloc::format!(\"T5 BEFORE tmp " + label +
            " error={e:?}\"); crate::runtime::call(crate::runtime::DEBUG_WRITE,m.as_ptr() as u64,m.len() as u64,0); e })?;")
        code = code.replace(statement, replacement)
    path.write_text(code)
    # Trace failures at the actual admission guard before the error is converted to FULL.
    path = src / "novaOS/user/novafs/files/temporary.rs"
    code = path.read_text()
    old = "let root = store.create(fs, owner).map_err(namespace::error)?;"
    assert code.count(old) == 1
    # The per-process DEBUG_WRITE quota must still cover errors after 20 copies.
    code=code.replace("fn log(bytes: &[u8]) {",'fn log(bytes: &[u8]) { if bytes == b"TMP retrait confirme" { return; }')
    path.write_text(code.replace(old, """let before=fs.accounting().map_err(namespace::error)?;
        let root=store.create(fs,owner).map_err(|e| {
            let msg=alloc::format!("T5 BEFORE admission {e:?} available={} reserve={} deferred={}",before.available_blocks,before.maintenance_reserved,before.recoverable_blocks);
            log(msg.as_bytes()); namespace::error(e)
        })?;"""))
    env = dict(os.environ, CARGO_TARGET_DIR=str(tmp/"baseline-cargo"),
               NOVA_RELAIS_TARGET_DIR=str(tmp/"baseline-relay"),
               RUSTC=subprocess.check_output(["rustup","which","--toolchain","stable","rustc"],text=True).strip())
    target = "aarch64-unknown-none-softfloat"
    subprocess.run(["rustup","run","stable","cargo","build","--locked","--offline","--release",
                    "--features","novafs-transactions-t3-probe","--target",target],cwd=src/"novaOS",env=env,check=True)
    import shutil
    dest = tmp/"frozen/nominal/aarch64"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(tmp/"baseline-cargo"/target/"release/novaos",dest/"novaos.elf")
    subprocess.run(["sh","novaOS/scripts/iso.sh","input-usb-nsh-6f-us",str(dest/"boot.iso")],
                   cwd=ROOT,env=dict(env,NOVA_ARCH="aarch64",NOVA_KERNEL_ELF=str(dest/"novaos.elf")),check=True)

if __name__ == "__main__":
    main()
