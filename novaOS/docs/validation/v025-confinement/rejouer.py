# SPDX-License-Identifier: MIT
"""Projeter les ponts et les portées observés sans inventer de séparation."""
import json
import subprocess
import sys
from pathlib import Path


def rid(bdf):
    seg, bus, devfn = bdf.split(":")
    dev, fn = devfn.split(".")
    return int(seg,16)<<16 | int(bus,16)<<8 | int(dev,16)<<3 | int(fn,16)


for report in json.loads(Path(__file__).with_name("physique.json").read_text()):
    scopes = {}
    for addr, devices in report["affectations"].items():
        for dev in devices:
            if dev in scopes:
                raise ValueError("DRHD ambiguë")
            scopes[dev] = int(addr, 16)
    if scopes.keys() != report["fonctions"].keys():
        raise ValueError("Portée incomplète")
    rows = []
    for dev in sorted(scopes, key=rid):
        f = report["fonctions"][dev]
        cls = int(f["classe"],16)
        bus = f["bus_18"] if cls >> 16 == 0x0604 else 0
        if bus is None:
            raise ValueError("Fenêtre absente")
        rows.append(f'{rid(dev)} {scopes[dev]} {bus} {cls} {f["commande_012"]} {int(bool(f["veto"]))}')
    print(report["photo"], report["sha256"])
    print(subprocess.check_output([sys.argv[1]], input="\n".join(rows)+"\n", text=True), end="")
