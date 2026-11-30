"""Assembler le SDK réseau et lier ses clients natifs en dehors du dépôt."""
import argparse
import gzip
import hashlib
import io
from pathlib import Path
import subprocess
import tarfile

HERE = Path(__file__).resolve()
ROOT = HERE.parent if (HERE.parent / "libs/nova-system").is_dir() else HERE.parents[2]
SDK = Path("libs/nova-system")
TARGETS = {"x86_64": "x86_64-unknown-none", "aarch64": "aarch64-unknown-none-softfloat"}


def sources():
    members = {p.relative_to(ROOT).as_posix(): p for p in (ROOT / SDK / "src").rglob("*.rs")}
    for name in ("LICENSE", "abi/native.rs", "abi/bulk_call.rs", "abi/files.rs", "abi/file_tx.rs",
                 "abi/udp.rs", "abi/tcp.rs", "abi/net_config.rs", "abi/net_auto.rs", "user/gate.rs", "user/storage/runtime.rs", "user/storage/client_io.rs",
                 "user/storage/fileapi.rs", "user/storage/file_transactions.rs", "user/novafs/service.ld",
                 "user/ethernet/udp_app.rs", "user/ethernet/udp_app_b.rs", "tests/ethernet_v1/udp_app_b.cpp",
                 "tests/ethernet_v1/udp_app_c.c", "user/ethernet/tcp_app.rs", "tests/ethernet_v1/tcp_app_b.cpp",
                 "tests/ethernet_v1/tcp_client_c.c", "libs/nova-system/Cargo.toml",
                 "user/ethernet/config_observer.rs", "tests/ethernet_v1/config_client.c",
                 "tests/ethernet_v1/config_client.hpp"):
        members[name] = ROOT / name
    for name in ("nova_udp_v1.h", "nova_udp_v1.hpp", "nova_tcp_v1.h", "nova_tcp_v1.hpp", "nova_net_v1.h", "nova_net_v1.hpp"):
        members["include/nova/" + name] = ROOT / SDK / "include" / name
    members["sdk.py"] = HERE
    return members


def package_bytes():
    items = {n: p.read_bytes() for n, p in sources().items()}
    items["BUILD.md"] = (
        "# SDK réseau NCFG, UDP et TCP v1 / NCFG, UDP and TCP v1 network SDK\n\n"
        "Depuis cette extraction, choisir x86_64 ou aarch64. Utiliser un répertoire de sortie neuf. "
        "La commande produit la bibliothèque Rust avec les symboles C v1 et les deux ELF applicatifs du banc. "
        "La liaison des appels C11/C++ utilise la même implémentation Rust.\n\n"
        "From this extraction, choose x86_64 or aarch64 and a fresh output directory. "
        "The command builds the Rust library with its C v1 symbols and both lab application ELFs. "
        "C11 and C++ link against the same Rust implementation.\n\n"
        "Le profil config lie un observateur Rust et le client C11/C++ du banc. "
        "Le profil auto inclut la résolution DNS via Rust, C11 et C++. / The auto profile includes DNS resolution from Rust, C11 and C++.\n\n"
        "The config profile links a Rust observer and the C11/C++ lab client.\n\n"
        "```sh\npython3 sdk.py --arch x86_64 --out out-x86_64\n"
        "python3 sdk.py --arch aarch64 --out out-aarch64\n"
        "python3 sdk.py --protocol tcp --arch aarch64 --out tcp-aarch64\n"
        "python3 sdk.py --protocol config --arch aarch64 --out config-aarch64\n```\n\n"
        "Prérequis / Prerequisites: rustup stable with x86_64-unknown-none and "
        "aarch64-unknown-none-softfloat, clang, clang++, rust-lld.\n"
    ).encode()
    items["SHA256SUMS"] = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                                 for name, data in sorted(items.items())).encode()
    stream = io.BytesIO()
    with gzip.GzipFile(fileobj=stream, filename="", mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w|", format=tarfile.USTAR_FORMAT) as archive:
            for name, data in sorted(items.items()):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
    return stream.getvalue()


def build(arch, output, protocol="udp"):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    rustc = subprocess.check_output(["rustup", "which", "--toolchain", "stable", "rustc"], text=True).strip()
    target = TARGETS[arch]
    common = ["--edition=2024", "--target", target, "-Cpanic=abort", "-Copt-level=s",
              "-Crelocation-model=static", "-Cno-redzone=yes", f"--remap-path-prefix={ROOT}=."]
    configurable = protocol in ("auto", "config")
    tcp = protocol in ("auto","tcp", "config")
    features = ["network-v1", "udp-v1-ffi", "tcp-v1-ffi"] if configurable else [protocol + "-v1-ffi"]
    library = output / f"libnova_system_{protocol}.rlib"
    subprocess.run([rustc, *common, "--crate-type=rlib", "--crate-name", "nova_system",
                    *(arg for feature in features for arg in ("--cfg", f'feature="{feature}"')),
                    SDK / "src/lib.rs", "-o", library], cwd=ROOT, check=True)
    objects = []
    flags = (["--target=x86_64-none-elf", "-mno-red-zone", "-mno-sse", "-mno-mmx"] if arch == "x86_64"
             else ["--target=aarch64-none-elf", "-mgeneral-regs-only"])
    legacy = "tcp" if tcp else "udp"
    c_example = "config_client.c" if configurable else ("tcp_client_c.c" if tcp else "udp_app_c.c")
    for compiler, filename, language in (("clang", c_example, ["-std=c11"]),
                                        ("clang++", f"{legacy}_app_b.cpp", ["-std=c++20", "-fno-exceptions", "-fno-rtti", "-nostdinc++"])):
        obj = output / (filename + ".o")
        subprocess.run([compiler, *flags, *language, *(["-DNOVA_NET_CONFIG"] if configurable else []),
                        *(["-DNOVA_NET_AUTO","-DNOVA_NET_CONSOLE"] if protocol=="auto" else []),
                        "-Os", "-ffreestanding", "-fno-stack-protector",
                        "-fno-builtin", "-Wall", "-Wextra", "-Werror", "-Iinclude/nova", "-c",
                        Path("tests/ethernet_v1") / filename, "-o", obj], cwd=ROOT, check=True)
        objects.append(obj)
    example = "config_observer" if configurable else f"{protocol}_app"
    for name, source, deps in (("app-a.elf", example, []), ("app-b.elf", "udp_app_b", objects)):
        subprocess.run([rustc, *common, *(["--cfg", "ethernet_tcp"] if tcp else []), "--extern", f"nova_system={library}",
                        "-Clink-arg=-Tuser/novafs/service.ld", "-Clink-arg=-zmax-page-size=4096",
                        *[f"-Clink-arg={obj}" for obj in deps], f"user/ethernet/{source}.rs",
                        "-o", output / name], cwd=ROOT, check=True)
    print(arch, subprocess.check_output([rustc, "--version"], text=True).strip())
    for path in (library, output / "app-a.elf", output / "app-b.elf"):
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--pack", type=Path)
    command.add_argument("--check", type=Path)
    command.add_argument("--arch", choices=TARGETS)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--protocol", choices=("udp", "tcp", "config","auto"), default="udp")
    args = parser.parse_args()
    if args.pack:
        args.pack.write_bytes(package_bytes())
    elif args.check:
        if args.check.read_bytes() != package_bytes():
            parser.exit(1, "Le SDK archivé diffère des sources.\n")
        print(hashlib.sha256(args.check.read_bytes()).hexdigest(), args.check.name)
    elif not args.out or HERE.parent != ROOT:
        parser.error("extraire le SDK et donner --out avec --arch")
    else:
        build(args.arch, args.out, args.protocol)
