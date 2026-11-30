"""Lancer sous Q35 les deux ELF de l'image avec le service et le client Ethernet v1 existants."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time

from contexte_temp import repertoire

HERE = Path(__file__).resolve().parent
NOVA = HERE.parents[1]
BASE = "48f4367cefcf1d483a1f46a85c1c5d679702f85c"
sys.path[:0] = [str(NOVA / "tests"), str(NOVA / "tests/ethernet_v1")]
import demarrage
from port_qemu import qualification


def construire(out, media, emulation=False):
    root = out / "source"
    root.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            BASE,
            "novaOS",
            "components",
            "novaFS",
            ":(exclude)novaOS/docs",
            ":(exclude)novaFS/docs",
            ":(exclude)novaOS/validation",
        ],
        cwd=NOVA.parent,
        stdout=subprocess.PIPE,
    ) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as archive:
            archive.extractall(root, filter="data")
        if proc.wait():
            raise ValueError("Extraction incomplète")
    sonde = root / "novaOS/kernel/src/sched/process/ipc/thread_probe.rs"
    ancien = "pub(crate) fn run_example() {"
    texte = sonde.read_text()
    if texte.count(ancien) != 1:
        raise ValueError("Point de sonde divergent")
    sonde.write_text(
        texte.replace(ancien, "fn exemple_historique() {")
        + '\ninclude!(env!("NOVA_BANC_PCI"));\n'
    )
    rustc = subprocess.check_output(
        ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
    ).strip()
    mem = root / "novaOS/kernel/src/memory/user.rs"
    with mem.open("a") as source:
        source.write('\ninclude!(env!("NOVA_CADRES_PCI"));\n')
    modele = out / "modele.elf"
    subprocess.run(
        [
            rustc,
            "--edition=2024",
            "--target=x86_64-unknown-none",
            "-Cpanic=abort",
            "-Copt-level=s",
            "-Coverflow-checks=yes",
            "-Crelocation-model=static",
            "-Cno-redzone=yes",
            "-Cstrip=symbols",
            "-Clink-arg=-zmax-page-size=4096",
            f"-Clink-arg=-T{NOVA}/user/gestionnaire-4d/acteur.ld",
            HERE / ("relais_invite.rs" if emulation else "courtier_invite.rs"),
            "-o",
            modele,
        ],
        check=True,
    )
    env = {
        **os.environ,
        "NOVA_ALX_PCI": str(media / "alx.elf"),
        "NOVA_INTEL_PCI": str(media / "e1000e.elf"),
        "NOVA_COURTIER_PCI": str(modele),
        "NOVA_THREAD_PROBE_ELF": str(media / "alx.elf"),
        "NOVA_BANC_PCI": str(HERE / "invite.rs"),
        "CARGO_TARGET_DIR": str(out / "cible"),
        "RUSTC": rustc,
    }
    env["NOVA_CADRES_PCI"] = str(HERE / "cadres_invite.rs")
    env.pop("NOVA_82574_INTEGRE", None)
    if emulation:
        env["NOVA_82574_INTEGRE"] = "1"
    subprocess.run(
        [
            "rustup",
            "run",
            "stable",
            "cargo",
            "build",
            "--offline",
            "--locked",
            "--release",
            "-p",
            "novaos",
            "--target",
            "x86_64-unknown-none",
            "--features",
            "thread-probe,ethernet-v1-port,net-q35-lab",
        ],
        env=env,
        cwd=root / "novaOS",
        check=True,
    )
    return out / "cible/x86_64-unknown-none/release/novaos"


def lancer(out, media, kernel):
    qemu = (
        Path(subprocess.check_output(["brew", "--prefix", "qemu"], text=True).strip())
        / "share/qemu"
    )
    os.environ.update(
        NOVA_KERNEL_ELF=str(kernel),
        NOVA_ARCH="x86_64",
        NOVA_X86_CPU="max",
        NOVAOS_TMPDIR=str(out),
        OVMF_CODE=str(qemu / "edk2-x86_64-code.fd"),
        OVMF_VARS=str(qemu / "edk2-i386-vars.fd"),
    )
    report = {
        "base": BASE,
        "images": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (
                kernel,
                media / "alx.elf",
                media / "e1000e.elf",
                out / "modele.elf",
            )
        },
    }

    def observer(vm, directory, log):
        debut = time.monotonic()
        while time.monotonic() - debut < 240 and vm.poll() is None:
            s = log.read_text(errors="replace") if log.exists() else ""
            if "Panique du noyau" in s or "Erreur fatale" in s:
                raise RuntimeError(s[-3000:])
            if "Ethernet PCI qualification Ring3 terminee" in s:
                lignes = [l for l in s.splitlines() if l.startswith("Ethernet PCI")]
                if (
                    sum(" valide profil=" in l for l in lignes) != 6
                    or sum(" refus profil=" in l for l in lignes) != 8
                ):
                    raise ValueError("Matrice incomplète")
                report.update(
                    journal=lignes, duree_s=round(time.monotonic() - debut, 3)
                )
                return
            time.sleep(0.1)
        raise TimeoutError("Fin de qualification absente")

    demarrage.BUILD = out / "demarrage"
    demarrage.BUILD.mkdir(exist_ok=True)
    with qualification(
        NOVA.parent.parent / "OS-worktrees",
        report,
        action="Acteurs Ethernet PCI Ring 3",
    ):
        demarrage.scenario_vm(
            "x86_64",
            "sdk-example",
            observer,
            "-ethernet-pci",
            NOVA_VCPUS="1",
            NOVA_RAM="256",
        )
    (out / "invite.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("media", type=Path)
    p.add_argument("sortie", type=Path)
    a = p.parse_args()
    out = repertoire(a.sortie, neuf=True)
    media = a.media.resolve(strict=True)
    lancer(out, media, construire(out, media))
