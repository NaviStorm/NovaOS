"""Construit un seul premier PE USB et lie sa configuration à l'ELF complet."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
NOVA = HERE.parents[1]
sys.path.insert(0, str(NOVA / "tests/ethernet_pci"))
from construire import compile as construire_paquets


def run(argv, env):
    subprocess.run(argv, env=env, cwd=NOVA, check=True)


def assembler(out, source, temoin=None, collecte=False):
    out = out.resolve()
    root = (NOVA.parent.parent / "OS-build").resolve(strict=True)
    if root not in out.parents or shutil.disk_usage(root).free < 32 << 30:
        raise ValueError("OS-build et réserve disque requis")
    out.mkdir(mode=0o700, exist_ok=False)
    construire_paquets(
        out / "paquets", 68 << 20, identification=True, paquets_seuls=True
    )
    return compiler_systeme(out, source, temoin, collecte)


def compiler_systeme(out, source, temoin=None, collecte=False):
    cfg = {
        **os.environ,
        "PATH": "/opt/homebrew/opt/llvm/bin:" + os.environ["PATH"],
        "CARGO_TARGET_DIR": str(out / "cargo"),
        "TMPDIR": str(out),
        "PYTHONDONTWRITEBYTECODE": "1",
        "NOVA_PAQUETS_ETHERNET": str(out / "paquets"),
        "RUSTC": subprocess.check_output(
            ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
        ).strip(),
    }
    opts = [
        "-C",
        "no-redzone=yes",
        "-C",
        "relocation-model=static",
        "--remap-path-prefix",
        f"{NOVA.parent}=/nova",
        "--remap-path-prefix",
        f"{out}=/build",
        "--remap-path-prefix",
        f"{Path.home()}/.cargo=/cargo",
        "--remap-path-prefix",
        f"{Path.home()}/.rustup=/rustup",
    ]
    cargo = [
        "rustup",
        "run",
        "stable",
        "cargo",
        "build",
        "--offline",
        "--locked",
        "--release",
        "--target",
        "x86_64-unknown-none",
    ]
    cfg["CARGO_ENCODED_RUSTFLAGS"] = "\x1f".join(
        opts
        + [
            "-C",
            "link-arg=-zmax-page-size=4096",
            "-C",
            f"link-arg=-T{NOVA}/user/gestionnaire-4d/acteur.ld",
        ]
    )
    run(
        [
            *cargo,
            "--manifest-path",
            NOVA / "user/gestionnaire-4d/Cargo.toml",
            "--bin",
            "inventaire",
            "--features",
            "inventaire-passif",
        ],
        cfg,
    )
    release = out / "cargo/x86_64-unknown-none/release"
    cfg["NOVA_A8_GESTIONNAIRE"] = str(release / "inventaire")
    cfg["CARGO_ENCODED_RUSTFLAGS"] = "\x1f".join(opts)
    feature = "collecte-pci" if collecte else "live-admission-a8"
    if collecte and temoin is not None:
        raise ValueError("Collecte et témoin de laboratoire incompatibles")
    if temoin is not None:
        if out.name != "temoin" or temoin.resolve(strict=True) != out.parent / "aperture-q35.bin":
            raise ValueError("Le témoin est réservé au binaire de laboratoire distinct")
        cfg["NOVA_Q35_MMIO_RESOURCE"] = str(temoin.resolve())
        feature = "mmio-temoin-q35"
    run([*cargo, "-p", "novaos", "--features", feature], cfg)
    stage = out / "stage"
    stage.mkdir()
    run(
        [
            "llvm-objcopy",
            "--strip-all",
            "--keep-symbol=nova_start",
            "--keep-symbol=nova_a8_terminal",
            "--keep-symbol=nova_a8_identifier_pilote",
            release / "novaos",
            stage / "NOVAOS.ELF",
        ],
        cfg,
    )
    kernel = (stage / "NOVAOS.ELF").read_bytes()
    for path in (
        release / "inventaire",
        out / "paquets/alx.elf",
        out / "paquets/e1000e.elf",
    ):
        if path.read_bytes() not in kernel:
            raise ValueError(f"Image utilisateur absente : {path.name}")
    conf = (
        "timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\nhash_mismatch_panic: yes\n"
        "\n/NovaOS diagnostic passif\n    protocol: limine\n    path: boot():/NOVAOS.ELF#"
        + hashlib.blake2b(kernel).hexdigest()
        + "\n    cmdline: smp-test\n"
    ).encode("ascii")
    (stage / "limine.conf").write_bytes(conf)
    shutil.copyfile(source / "bin/BOOTX64.EFI", stage / "BOOTX64.EFI")
    run(
        [
            source / "bin/limine",
            "enroll-config",
            stage / "BOOTX64.EFI",
            hashlib.blake2b(conf).hexdigest(),
        ],
        cfg,
    )
    notices(stage / "TIERS.TXT", source, cfg)
    return stage


def notices(legal, source, cfg):
    run(
        [
            sys.executable,
            NOVA / "scripts/licences_service.py",
            "x86_64-unknown-none",
            legal,
        ],
        cfg,
    )
    with legal.open("ab") as f:
        for p in (
            NOVA / "LICENSE",
            *sorted((NOVA / "licenses").glob("*.txt")),
            *(
                source / x
                for x in (
                    "COPYING",
                    "3RDPARTY.md",
                    "flanterm/LICENSE",
                    "freestnd-c-hdrs/LICENSE",
                    "limine-protocol/LICENSE",
                    "libfdt/BSD-2-Clause",
                    "picoefi/COPYING",
                    "picoefi/LICENSES/LicenseRef-scancode-bsd-no-disclaimer-unmodified.txt",
                )
            ),
        ):
            f.write(b"\n" + p.name.encode() + b"\n" + p.read_bytes())
        stb = (source / "common/lib/stb_image.h").read_bytes()
        f.write(stb[stb.index(b"ALTERNATIVE A - MIT License") :])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    p.add_argument("source_limine", type=Path)
    p.add_argument("--temoin-q35", type=Path)
    p.add_argument("--collecte-pci", action="store_true")
    a = p.parse_args()
    assembler(a.sortie, a.source_limine.resolve(strict=True), a.temoin_q35, a.collecte_pci)
