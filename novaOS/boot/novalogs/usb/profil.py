"""Empreintes du profil FAT v2 immuable, tirées du générateur de référence."""
from pathlib import Path
import argparse
import hashlib
import sys
import zlib

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
from implantation import creer
from support import ESP, FAT, LOG, MIN_MIO, MIO, PART, RES, S, gpt, guid

def tableau(b):
    return '['+', '.join(map(str,b))+']'

def generer():
    nb = MIN_MIO * MIO // S
    table = gpt(nb)[2]
    metadata, slots = creer()
    # L'espace inutilisé de chaque FAT fait partie de la vérification d'absence d'alias.
    lignes = ['// SPDX-License-Identifier: MIT', '// Généré par profil.py à partir du format NOVALOGS v2.']
    for nom, n in [('MIN_BLOCS',nb),('ESP',ESP),('PART',PART),('LOG',LOG)]:
        lignes.append(f'pub const {nom}: u64 = {n};')
    for nom, b in [('GUID_DISQUE',guid('disque')),('GUID_ESP',guid('NOVAOS')),('TABLE',hashlib.sha256(table).digest())]:
        lignes.append(f'pub const {nom}: [u8; {len(b)}] = {tableau(b)};')
    lignes.append(f'pub const CRC_TABLE: u32 = {zlib.crc32(table)};')
    lignes.append('pub const METADONNEES: &[(u64, u64, [u8; 32])] = &[')
    for lba, brut in sorted(metadata.items()):
        n = FAT if lba in (LOG+RES, LOG+RES+FAT) else 1
        assert len(brut) <= n*S and LOG <= lba < lba+n <= LOG+PART
        sha = hashlib.sha256(brut.ljust(n*S,b'\0')).digest()
        lignes.append(f'    ({lba}, {n}, {tableau(sha)}),')
    lignes += ['];','pub const ZONES: &[[(u64, u64); 5]] = &[']
    for slot in slots:
        assert len(slot) == 5 and all(a % S == n % S == 0 for a,n in slot)
        lignes.append('    ['+', '.join(f'({a//S}, {n//S})' for a,n in slot)+'],')
    return '\n'.join([*lignes, '];',''])

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a = p.parse_args()
    cible = ICI/'profil_v2.rs'
    if a.check:
        if cible.read_text() != generer(): sys.exit('Profil v2 périmé')
    else:
        cible.write_text(generer())
