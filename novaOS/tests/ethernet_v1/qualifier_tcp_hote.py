"""Compiler et exécuter les contrôles TCP natifs et Rosetta dans un OS-build privé."""
import argparse
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile

from qualifier_ipv4 import REPO

HERE = Path(__file__).resolve().parent
SDK = HERE / "sdk_udp.py"

def run(args, log=None, cwd=REPO):
    if log is None:
        subprocess.run(args, cwd=cwd, check=True)
    else:
        with log.open("xb") as stream:
            subprocess.run(args, cwd=cwd, stdout=stream, stderr=subprocess.STDOUT, check=True)

def qualify(root):
    build = (REPO.parent / "OS-build").resolve(strict=True)
    if build not in root.parents or shutil.disk_usage(build).free < 31 << 30:
        raise ValueError("répertoire de campagne privé et réserve de 30 Gio requis")
    root.mkdir(parents=True, exist_ok=False)
    rustc = subprocess.check_output(["rustup", "which", "--toolchain", "stable", "rustc"], text=True).strip()
    archive = root / "sdk-source.tar.gz"
    run([sys.executable, "-B", SDK, "--pack", archive])
    run([sys.executable, "-B", SDK, "--check", archive])
    source = root / "sources"
    with tarfile.open(archive) as tar:
        tar.extractall(source, filter="data")
    for arch in ("aarch64", "x86_64"):
        # L'exécutable Mach-O x86_64 passe par Rosetta sur le banc Apple Silicon.
        target = ["--target", f"{arch}-apple-darwin"]
        flags = ["--edition=2024", "-Copt-level=2", *target]
        suite = root / f"tests-{arch}"
        run([rustc, *flags, "--test", HERE / "tcp_tests.rs", "-o", suite])
        run([suite], root / f"tests-{arch}.log")
        binary = root / f"rpc-{arch}"
        run([rustc, *flags, HERE / "tcp_host.rs", "-o", binary])
        run([sys.executable, "-B", HERE / "tcp_host.py", binary, root / f"rpc-pcap-{arch}"],
            root / f"rpc-{arch}.log")
        for protocol in ("tcp","udp"):
            run([sys.executable, "-B", source / "sdk.py", "--protocol", protocol, "--arch", arch,
                 "--out", root / f"sdk-{protocol}-{arch}"], root / f"sdk-{protocol}-{arch}.log", source)
    qualify_interop(root, rustc)

def qualify_interop(root, rustc):
    def pkg(*args):
        return subprocess.check_output(["pkg-config", *args, "slirp"], text=True).strip()
    obj = root / "slirp.o"
    run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror",
         "-I" + pkg("--variable=includedir"), *shlex.split(pkg("--cflags")),
         "-c", HERE / "tcp_slirp.c", "-o", obj])
    binary = root / "interop"
    run([rustc, "--edition=2024", "-Copt-level=2", HERE / "tcp_interop.rs", "-C", f"link-arg={obj}",
         *shlex.split(pkg("--libs")), "-o", binary])
    run([binary, root / "slirp.pcap"], root / "slirp.log")
    (root / "slirp-version.txt").write_text(pkg("--modversion") + "\n")

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sortie", type=Path)
    qualify(cli.parse_args().sortie.resolve())
