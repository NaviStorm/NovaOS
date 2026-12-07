# SPDX-License-Identifier: MIT
"""Projection publiable d'une archive Windows et d'un préfixe optique du même modèle."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(NOVA/'boot/novalogs/usb'))
from inventaires import projeter
sys.path.insert(0,str(NOVA/'boot/collecte-pci'))
from prefixes import analyser


def relever(archive, pages):
    inventaire = projeter(archive)  # CRC, manifeste de chaque membre et quatre checksums ACPI
    with zipfile.ZipFile(archive) as z:
        dmar = z.read('ACPI/DMAR.bin')
        mcfg = z.read('ACPI/MCFG.bin')
        topology = json.loads(z.read('inventaire.json').decode('utf-8-sig'))['Topologie']['Fonctions']
    def racine(f):
        p = f.get('PositionPCI') or {}
        return all(p.get(k) == 0 for k in ('Segment','Bus','Device','Fonction'))
    host, = [f['Materiel'] for f in topology if racine(f)]
    meta,_,doc = analyser(pages.read_text().splitlines())
    diag, = [r for r in doc['enregistrements'] if r['type'] == 'diagnostic']
    efi, = [f for f in doc['topologie'] if f.get('bdf')=='0000:00:00.0']
    identite = [int(host[k],16) for k in ('VEN','DEV','REV','CC')]
    if [efi.get(k) for k in ('vendeur','peripherique','revision','classe')] != identite:
        raise ValueError('Identité du pont différente dans les deux collectes')
    if len(mcfg)<60 or (len(mcfg)-44)%16:
        raise ValueError('Géométrie MCFG')
    offres = []
    pos = 48
    while pos < len(dmar):
        typ, n = struct.unpack_from('<HH',dmar,pos)
        if typ == 0:
            b = dmar[pos:pos+n]
            scopes = []
            j = 16
            while j < len(b):
                if j+8>len(b) or b[j+1]<8 or b[j+1]%2 or j+b[j+1]>len(b):
                    raise ValueError('Portée PCI tronquée')
                t,taille = b[j:j+2]
                scopes.append(dict(type=t,bus=b[j+5],chemin=b[j+6:j+taille].hex()))
                j += taille
            offres.append(dict(base=hex(int.from_bytes(b[8:16],'little')),segment=int.from_bytes(b[6:8],'little'),
                               defaut=bool(b[4]&1),portees=scopes))
        pos += n
    if len(offres)!=len(inventaire['drhd_declarees']):
        raise ValueError('Comptages DRHD différents')
    return dict(pont={k:host[k] for k in ('VEN','DEV','REV')},dmar_sha256=hashlib.sha256(dmar).hexdigest(),
                drhd=offres,mcfg=[dict(base=hex(b),segment=s,premier=f,dernier=l)
                  for b,s,f,l in struct.iter_unpack('<QHBB4x',mcfg[44:])],
                pciexbar=hex(diag['pciexbar']),mchbar=hex(diag['mchbar']),
                prefixe={k:meta[k] for k in ('pages_uniques','pages_attendues','octets_prefixe','octets_annonces','sha256_prefixe')},
                vtbar_lus=0,registres_vtd_lus=0)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive',type=Path)
    cli.add_argument('pages',type=Path)
    a = cli.parse_args()
    print(json.dumps(relever(a.archive,a.pages),indent=2,sort_keys=True))
