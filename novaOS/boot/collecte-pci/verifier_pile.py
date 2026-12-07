# SPDX-License-Identifier: MIT
"""Contrôle ciblé du prologue à l'origine du refus R05, sur l'ELF non dépouillé."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import subprocess


def verifier(elf):
    out=subprocess.check_output(["llvm-objdump","-dC",elf],text=True)
    corps,=re.findall(r"(?ms)^[a-f0-9]+ <ruzstd::encoding::compress::<[^\n]+>:\n(.*?)(?=\n\n)",out)
    # Bloquer aussi un changement de génération qui rendrait cette sonde caduque.
    bloc,=re.findall(r"subq\s+\$(0x[0-9a-f]+), %r11",corps)
    sondes=re.findall(r"subq\s+\$(0x[0-9a-f]+), %rsp",corps)
    if len(sondes)!=2 or int(sondes[0],16)!=4096:
        raise ValueError("Prologue de compression à réexaminer")
    cadre=int(bloc,16)+int(sondes[1],16)
    # Marge de revue locale pour appelants, sous-appels et interruptions.
    # Ce contrôle de régression ne calcule pas la profondeur maximale.
    if not 0<cadre<=96*1024:
        raise ValueError("Revoir la pile optique et les appels imbriqués")
    print(sha256(elf.read_bytes()).hexdigest(),cadre,"octets hors registres sauvegardés")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("elf",type=Path,nargs="+")
    for elf in cli.parse_args().elf:
        verifier(elf)
