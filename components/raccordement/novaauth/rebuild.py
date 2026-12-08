#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""08B proof only. Rebuild the Make and pkg01/UEFI witnesses at the 08A path."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import struct
import subprocess as sp
import sys

HERE = Path(__file__).resolve()
AUTH = "novaOS/user/novaauth"
CATS = "novaOS/libs/catalogue-pilotes/Cargo.toml"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def firmware(root, arch, tmp, target, env):
    triple = arch + "-unknown-uefi"
    if arch == "x86_64":
        env["RUSTFLAGS"] = '--cfg curve25519_dalek_backend="serial"'
    cargo = sp.check_output(["rustup", "which", "cargo"], text=True, env=env).strip()
    cmd = [cargo, "build", "--release", "--offline", "--locked", "--message-format=json",
           "--target", triple, "--target-dir", str(target), "--manifest-path", str(root / CATS), "--lib"]
    sp.run(cmd, cwd=root / "novaOS", env=env, stdout=sp.DEVNULL, check=True)
    lib = target / triple / "release/libnovaos_catalogue.rlib"
    dep = (lib.parent / "deps").glob("novaos_catalogue-*.d")
    check(any("paquet_elf.rs" in p.read_text() for p in dep), "missing textual inclusion")
    tool = runpy.run_path(str(root / AUTH / "service/paquet_lab.py"))
    data = bytearray(64)
    data[:7] = b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HHI", data, 16, 2, 62 if arch == "x86_64" else 183, 1)
    sample = tmp / "synthetic"
    sample.write_bytes(data)
    bad = tmp / "wrong-elf-type"
    bad.write_bytes(data[:16] + bytes(2) + data[18:])
    try:
        tool["build"](bytes(range(16)), 1, arch, [("sample", bad)])
    except ValueError as exc:
        check(str(exc) == "ELF incompatible", "wrong pkg01 refusal")
    else:
        raise ValueError("invalid ELF accepted")
    header, payload = tool["build"](bytes(range(16)), 1, arch, [("sample", sample)])
    check(payload == data and header.endswith(hashlib.sha256(data).digest()), "pkg01 payload")
    return cmd, {lib.relative_to(root).as_posix(): digest(lib),
                 "synthetic-pkg01-header": hashlib.sha256(header).hexdigest()}


def build(root, group, arch):
    check(root.is_absolute() and root.resolve(strict=True) == root, "real assembly path")
    check(shutil.disk_usage(root).free > 40 * 2**30, "disk reserve")
    os.umask(0o077)
    gate = root / "components/novacoreutils.py"
    sp.run([sys.executable, "-B", gate, "check"], cwd=root, check=True)
    work = root / "novaOS/build/auth08"
    tmp = work / "tmp" / arch / group
    check(tmp.resolve() == tmp, "private output")
    tmp.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k in (
        "HOME", "PATH", "USER", "LOGNAME", "LANG", "CARGO_HOME", "RUSTUP_HOME",
        "GIT_ALLOW_PROTOCOL", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM", "GIT_OPTIONAL_LOCKS",
        "GIT_NO_REPLACE_OBJECTS", "GIT_NO_LAZY_FETCH", "GIT_TERMINAL_PROMPT")}
    env.update(TMPDIR=str(tmp) + "/", NOVAOS_TMPDIR=str(tmp), PYTHONDONTWRITEBYTECODE="1",
               CARGO_NET_OFFLINE="true", CARGO_INCREMENTAL="0", CARGO_BUILD_JOBS="6",
               RUSTUP_TOOLCHAIN="stable", RUSTUP_AUTO_INSTALL="0", LC_ALL="C", TZ="UTC")
    for tool in ("rustc", "rustdoc"):
        env[tool.upper()] = sp.check_output(["rustup", "which", tool], text=True, env=env).strip()
    if group == "firmware":
        cmd, products = firmware(root, arch, tmp, work / "target", env)
    else:
        triple = arch + "-unknown-none" + ("-softfloat" if arch == "aarch64" else "")
        cmd = ["make", "-j8", "ARCH=" + arch, "kernel"]
        sp.run(cmd, cwd=root / "novaOS", env=env, check=True)
        folder = root / "novaOS/target" / triple / "release"
        products = {"kernel": digest(folder / "novaos")}
        outputs = list(folder.glob("build/novaos-*/out"))
        check(len(outputs) == 1, "ambiguous output")
        for p in outputs[0].rglob("*"):
            if p.is_file() and p.suffix in (".bin", ".elf", ".rlib", ".o"):
                products[p.relative_to(root).as_posix()] = digest(p)
        for p in (folder / "novaos", outputs[0] / "storage-media.bin"):
            with p.open("rb") as f:
                header = f.read(20)
            check(header[:6] == b"\x7fELF\x02\x01" and
                  int.from_bytes(header[18:20], "little") == (183 if arch == "aarch64" else 62), "ELF")
    command = [x.replace(str(root), "$ROOT").replace(str(Path.home()), "$HOME") for x in cmd]
    print(json.dumps(dict(group=group, arch=arch, command=command, rustflags=env.get("RUSTFLAGS", ""),
                          products=products), sort_keys=True))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("group", choices=("kernel", "firmware"))
    cli.add_argument("arch", choices=("aarch64", "x86_64"))
    args = cli.parse_args()
    build(args.root, args.group, args.arch)
