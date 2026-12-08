#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the two actual parser consumers in isolation. No guest or host payload runs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys


def measure(root):
    if root != root.resolve(strict=True):
        raise ValueError("Linked reader assembly")
    sys.path.insert(0, str(root / "components"))
    import novacoreutils as nc
    nc.require(nc.HERE == root / "components", "wrong gate")
    nc.verify(nc.HERE)
    env = dict(nc.ENV, CARGO_NET_OFFLINE="true", RUSTUP_TOOLCHAIN="stable", RUSTUP_AUTO_INSTALL="0")
    rustc = sp.check_output(["rustup", "which", "--toolchain", "stable", "rustc"],
                            env=env, text=True).strip()
    out = root / "novaOS/build/shell-readers"
    out.mkdir(parents=True)
    records = {}
    for isa, machine in (("x86_64-unknown-none", 62), ("aarch64-unknown-none-softfloat", 183)):
        for name, entry, cfg in (("client", "client", ["ethernet_ipv4", "ethernet_82574"]),
                                 ("config_app", "tcp_app", ["ethernet_config", "ethernet_tcp"])):
            folder = out / isa / name
            folder.mkdir(parents=True)
            flags = [rustc, "--edition=2024", "--target=" + isa, "-Cpanic=abort", "-Copt-level=s",
                     "-Coverflow-checks=yes", "-Crelocation-model=static", "--remap-path-prefix",
                     f"{root}=/nova", "--remap-path-prefix", f"{out}=/build"]
            if machine == 62:
                flags.append("-Cno-redzone=yes")
            library = folder / "libnova_system.rlib"
            features = ["--cfg", 'feature="network-v1"']
            if name == "config_app":
                features.extend(["--cfg", 'feature="udp-v1-ffi"'])
            sp.run([*flags, "--crate-name", "nova_system", "--crate-type=rlib", *features,
                    "--emit=link,dep-info=" + str(folder / "sdk.d"), "libs/nova-system/src/lib.rs",
                    "-o", library], cwd=root / "novaOS", env=env, check=True)
            elf = folder / (name + ".elf")
            linker = "user/novafs/service.ld"
            sp.run([*flags, "--crate-name", "ethernet_" + entry,
                    *(arg for value in cfg for arg in ("--cfg", value)), "-Cstrip=symbols",
                    "-Clink-arg=-zmax-page-size=4096", "-Clink-arg=-T" + linker,
                    "--extern", f"nova_system={library}", "--emit=link,dep-info=" + str(folder / "reader.d"),
                    "user/ethernet/" + entry + ".rs", "-o", elf],
                   cwd=root / "novaOS", env=env, check=True)
            header = elf.read_bytes()[:20]
            nc.require(header[:6] == b"\x7fELF\x02\x01" and int.from_bytes(header[18:20], "little") == machine,
                       "ELF target")
            files = {"novaOS/" + linker}
            for dep in ("reader.d", "sdk.d"):
                for word in (folder / dep).read_text().splitlines()[0].split()[1:]:
                    path = (root / "novaOS" / word).resolve(strict=True)
                    files.add(path.relative_to(root).as_posix())
            nc.require({"components/shell/netctl_command.rs", "novaOS/user/ethernet/" + name + ".rs"}
                       <= files, "parser or reader missing")
            def digest(p):
                return hashlib.sha256(p.read_bytes()).hexdigest()
            records[isa + "/" + name] = dict(elf=digest(elf), sdk=digest(library), cfg=cfg,
                                              inputs={p: digest(root / p) for p in sorted(files)})
    return records


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assembly", type=Path)
    args = cli.parse_args()
    print(json.dumps(measure(args.assembly.absolute()), indent=2, sort_keys=True))
