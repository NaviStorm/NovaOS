"""Construire et exercer un profil IP sans écrire dans les sources ni sur un disque physique."""
import argparse
import chemins_banc
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[3]
TRIPLES = {"q35": "x86_64-unknown-none", "arm": "aarch64-unknown-none-softfloat"}
MODES = ("auto-shell","config-shell","config4","config6","tcp4","tcp6","udp","udp-data","reseau","reseau-data","reseau-revocation","ipv4", "ipv4-data", "ipv4-revocation", "historique-88b5")


def empreinte(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def acteur_charge(kernel, name="ethernet_client", ext="bin"):
    sys.path.insert(0, str(REPO/"novaOS/tests"))
    from gestionnaire_4d.qualifier import elf as segments
    image = kernel.read_bytes()
    actors = {empreinte(p): p for p in kernel.parent.glob(f"build/novaos-*/out/{name}.{ext}")
              if p.read_bytes() in image}
    if len(actors) != 1:
        raise ValueError("l’ELF exécuté doit contenir un seul acteur Ethernet identifiable")
    return segments(next(iter(actors.values())))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sortie", type=Path, help="répertoire privé sous le répertoire frère OS-build")
    parser.add_argument("--arch", choices=TRIPLES, required=True)
    parser.add_argument("--cas", choices=MODES, required=True)
    parser.add_argument("--commandes",type=Path,help="config-shell : commandes à saisir sur la console série de nsh")
    parser.add_argument("--elf-qualifie", type=Path,
                        help="config-shell : réutiliser le novaos.elf archivé dans observation/ avec son manifeste")
    parser.add_argument("--sonder-adresses", action="store_true", help="sonder les adresses appliquées depuis nsh")
    args = parser.parse_args()
    if args.commandes and args.cas not in ("config-shell","auto-shell"): parser.error("--commandes nécessite config-shell")
    if args.elf_qualifie and args.cas not in ("config-shell","auto-shell"):
        parser.error("--elf-qualifie nécessite config-shell")
    if args.sonder_adresses and (args.cas not in ("config-shell","auto-shell") or args.commandes):
        parser.error("--sonder-adresses utilise le dialogue config-shell par défaut")
    out = args.sortie.resolve()
    root = (REPO.parent/"OS-build").resolve(strict=True)
    if root not in out.parents or shutil.disk_usage(root).free < (30 << 30) + (1 << 30):
        parser.error("répertoire privé OS-build et réserve de construction nécessaires")
    run = out/args.cas/args.arch
    run.mkdir(parents=True,exist_ok=False)
    wt = REPO.parent/"OS-worktrees"
    archives = chemins_banc.historique(wt)
    tools = archives/"archives-ethernet-phase3/reproduction-8bd3f9c"
    python = wt/"tmp/ovmf-net-outils-20261125/venv12/bin/python"
    rustc = subprocess.check_output(["rustup","which","--toolchain","stable","rustc"],text=True).strip()
    triple = TRIPLES[args.arch]
    target = out/("cargo-"+args.arch)
    historical = args.cas == "historique-88b5"
    feature = "ethernet-v1-port" if historical else "ipv4-icmp-lab"
    if args.cas.startswith("reseau"):
        feature = "net-stack-lab"
    if args.cas in ("tcp4","tcp6"):
        feature = "tcp-lab"
    if args.cas=="auto-shell":
        feature="net-auto-lab"
    if args.cas.startswith("config"):
        feature = "net-config-lab"
    if args.cas in ("udp","udp-data"):
        feature = "udp-lab"
    env = dict(os.environ, RUSTC=rustc, CARGO_TARGET_DIR=str(target), NOVAOS_ETH3_CASE="veille" if historical else args.cas,
               PYTHONDONTWRITEBYTECODE="1", NOVAOS_TMPDIR=str(wt/"tmp"), TMPDIR=str(root),
               PATH=str(python.parent) + os.pathsep + os.environ["PATH"])
    env.pop("NOVAOS_ETH3B_DETAIL",None)
    env.pop("NOVAOS_TCP_ENTROPY",None)
    if args.arch == "arm" and args.cas in ("tcp4", "tcp6","config4","config6","config-shell","auto-shell"):
        env["NOVAOS_TCP_ENTROPY"] = "qemu-max-rndr"
    if args.elf_qualifie:
        elf = args.elf_qualifie.resolve(strict=True)
        construction = json.loads((elf.parent.parent / "construction.json").read_bytes())
        if (construction["cas"], construction["triple"], construction["elf"]) != (args.cas, triple, empreinte(elf)):
            parser.error("le manifeste du terminal qualifié ne correspond pas à l'ELF, au profil ou à l'architecture")
    else:
        with (run/"build.log").open("xb") as log:
            subprocess.run(["rustup","run","stable","cargo","build","--locked","--offline","--release",
                            "--features",f"net-{args.arch}-lab,{feature}","--target",triple],
                           cwd=REPO/"novaOS",env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
        elf = target/triple/"release/novaos"
        construction=dict(elf=empreinte(elf),acteur=acteur_charge(elf),cas=args.cas,triple=triple,
                          rustc=subprocess.check_output([rustc,"--version"],text=True).strip())
        if args.cas in ("config4","config6","tcp4","tcp6","udp","udp-data"):
            construction["applications"]={name:acteur_charge(elf,name) for name in ("udp_app_a","udp_app_b")}
        if args.cas in ("config-shell","auto-shell"):
            construction["applications"]={"nsh":acteur_charge(elf,"nsh","elf"),"observateur":acteur_charge(elf,"udp_app_b")}
    (run/"construction.json").write_text(json.dumps(construction,indent=2)+"\n")
    cmd = [str(python),"-B",str(Path(__file__).with_name("port_qemu.py")),args.arch,"filtre" if historical else args.cas,str(elf),
           str(run/"observation"),str(wt/"pilote-virtio-net"),str(archives/"archives-virtio-net"),
           str(tools/"limine-enroll"),str(tools/"BOOTAA64.EFI"),"--delai","90"]
    if args.arch=="arm":
        if args.cas in ("tcp4","tcp6","config4","config6","config-shell","auto-shell"):
            cmd.append("--cpu-max")
        cmd += ["--esp-verifiee","--limine-arm",str(tools/"limine-a72.EFI")]
    if historical:
        cmd.extend(["--temoin-ipv4","--temoin-socle"])
    if args.commandes:cmd.extend(["--commandes",str(args.commandes.resolve(strict=True))])
    if args.sonder_adresses:
        cmd.append("--sonder-adresses")
    subprocess.run(cmd,cwd=REPO,env=env,check=True)
    if args.cas in ("config-shell","auto-shell"):
        return
    if args.cas.startswith("config"):
        from relire_config import verify as verify_config
        verify_config(run/"observation",args.cas)
        return
    if args.cas.startswith("tcp"):
        from relire_tcp import verify
    elif args.cas in ("udp","udp-data"):
        from relire_udp import verify
    elif args.cas.startswith("reseau"):
        from relire_socle import verify
    else:
        from relire_ipv4 import verify
    capture=run/"observation/pair.pcap.gz"
    verify(capture)
    if historical:
        from relire_socle import verify_legacy
        verify_legacy(capture)


if __name__=="__main__":
    main()
