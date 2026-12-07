# SPDX-License-Identifier: MIT
"""Contrôler l'égalité des deux filtres avec la liste de référence, hors démarrage."""
import argparse
from pathlib import Path
import re

A=Path(__file__).resolve().parent
# Identifiants publics des entrées dpc_log_size de Linux 97d73c825122.
ATTENDUS=tuple(int(x,16) for x in
    "461f 462f 463f 466e 8a1d 8a1f 8a21 8a23 9a23 9a25 9a27 9a29 9a2b 9a2d 9a2f 9a31 a72f a73f a76e".split())


def table(f,marque,fin):
    bloc=(A/f).read_text().split(marque,1)[1].split(fin,1)[0]
    return tuple(int(x,16) for x in re.findall(r"0x[\da-fA-F]+",bloc))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--linux",type=Path)
    a=p.parse_args()
    if table("extensions.rs","const PORTS_DPC_INTEL:","];")!=ATTENDUS or \
       table("observations_pcie.h","uint16_t ports_dpc_intel[]","};")!=ATTENDUS:
        raise ValueError("Divergence EFI ou noyau")
    if a.linux:
        src=(a.linux/"drivers/pci/quirks.c").read_text()
        ids=re.findall(r"DECLARE_PCI_FIXUP_HEADER\(PCI_VENDOR_ID_INTEL,\s*(0x[\da-f]+),\s*dpc_log_size\);",src)
        if tuple(sorted(int(i,16) for i in ids))!=ATTENDUS:
            raise ValueError("Réexaminer la portée de la référence Linux")
    print(len(ATTENDUS),"identifiants concordants")
