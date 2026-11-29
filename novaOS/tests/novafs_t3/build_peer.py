# SPDX-License-Identifier: MIT
"""Build the read-only lab actor against the native Rust, C11 and C++20 SDKs."""
import os
import subprocess
import sys
from pathlib import Path

def build(target, out):
    here = Path(__file__).resolve().parent
    osdir = here.parents[1]
    sdk = osdir / "libs/nova-system"
    arm = target == "aarch64-unknown-none-softfloat"
    if not arm and target != "x86_64-unknown-none":
        raise ValueError("unsupported target")
    triple = "aarch64-none-elf" if arm else "x86_64-none-elf"
    cpu = ["-mgeneral-regs-only"] if arm else ["-mno-red-zone", "-mno-sse", "-mno-mmx"]
    flags = ["--target="+triple, "-ffreestanding", "-fno-stack-protector", "-fno-builtin",
             "-Wall", "-Wextra", "-Werror", "-Os", "-I", sdk/"include", *cpu]
    if "CARGO_FEATURE_NOVAFS_TRANSACTIONS_T3_DEATH" in os.environ:
        flags.append("-DT3_DEATH")
    if "CARGO_FEATURE_NOVAFS_TRANSACTIONS_T3_PREPARE_DEATH" in os.environ:
        flags.append("-DT3_PREPARE_DEATH")
    def run(*cmd):
        subprocess.run(cmd, check=True)
    run("clang", "-std=c11", *flags, "-c", here/"reader.c", "-o", out/"reader-c.o")
    run("clang++", "-std=c++20", "-fno-exceptions", "-fno-rtti", *flags,
        "-c", here/"reader.cpp", "-o", out/"reader-cpp.o")
    rust = [os.environ.get("RUSTC","rustc"), "--edition=2024", "--target", target,
            "-Cpanic=abort", "-Copt-level=s", "-Cno-redzone=yes", "-Crelocation-model=static"]
    lib = out/"libnova_system_t3.rlib"
    run(*rust, "--crate-name", "nova_system", "--crate-type=rlib", "--cfg",
        'feature="transactions-t3-ffi"', sdk/"src/lib.rs", "-o", lib)
    run(*rust, "--crate-name", "t3_example", "--crate-type=rlib",
        osdir/"docs/api-publiques/fiches/storage/transactions/exemple.rs",
        "--extern", "nova_system="+str(lib), "-o", out/"libt3_example.rlib")
    run(*rust, here/"peer.rs", "--extern", "nova_system="+str(lib),
        "-Clink-arg="+str(out/"reader-c.o"), "-Clink-arg="+str(out/"reader-cpp.o"),
        "-Clink-arg=-zmax-page-size=4096", "-Clink-arg=-T"+str(osdir/"user/novafs/service.ld"),
        "-o", out/"t3-reader.elf")

if __name__=="__main__":
    build(sys.argv[1],Path(sys.argv[2]).resolve(strict=True))
