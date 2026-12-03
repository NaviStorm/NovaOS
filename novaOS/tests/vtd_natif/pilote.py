"""Construit l'acteur e1000e existant avec le transport du banc natif."""
from pathlib import Path
import os
import subprocess
import sys
n = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1]).resolve(strict=True)
flags = [os.environ['RUSTC'], '--edition=2024', '--target=x86_64-unknown-none',
         '-Cpanic=abort', '-Copt-level=s', '-Coverflow-checks=yes', '-Cno-redzone=yes',
         '-Crelocation-model=static', '--remap-path-prefix', f'{n.parent}=/nova',
         '--remap-path-prefix', f'{out}=/build']
externes = []
for nom, source in [('ethernet_v1', n/'tests/ethernet_v1/lib.rs'), ('ethernet_pci', n/'user/ethernet-pci/lib.rs')]:
    dest = out / ('lib'+nom+'.rlib')
    subprocess.run([*flags, '--crate-name', nom, '--crate-type=rlib', source, *externes, '-o', dest], check=True)
    externes += ['--extern', f'{nom}={dest}']
subprocess.run([*flags,'--crate-name','e1000e','--cfg','famille_e1000e','--cfg','courtier_natif_q35',
                '-Cstrip=symbols','-Clink-arg=-zmax-page-size=4096',
                f'-Clink-arg=-T{n}/user/gestionnaire-4d/acteur.ld','-L',out,*externes,
                n/'user/ethernet-pci/acteur.rs','-o',out/'82574-natif.elf'],check=True)

sdk = out / "libnova_system_82574.rlib"
subprocess.run([*flags, "--crate-name", "nova_system", "--crate-type=rlib",
                "--cfg", 'feature="network-v1"', n/"libs/nova-system/src/lib.rs", "-o", sdk], check=True)
for role in ("service", "client", "application_pci"):
    subprocess.run([*flags, "--crate-name", "ethernet_" + role, "--cfg", "ethernet_ipv4",
                    "--cfg", "ethernet_82574", "-Cstrip=symbols", "-Clink-arg=-zmax-page-size=4096",
                    f"-Clink-arg=-T{n}/user/novafs/service.ld",
                    *(["--extern", f"nova_system={sdk}"] if role!="service" else []),
                    n / f"user/ethernet/{role}.rs", "-o", out / f"82574-{role}.elf"], check=True)
