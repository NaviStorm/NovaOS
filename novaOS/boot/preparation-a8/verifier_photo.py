# SPDX-License-Identifier: MIT
"""Relire les pixels et traces publiés, sans démarrer QEMU."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
import zipfile

from pixels_regression import comparer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'collecte-pci'))
from relire import assembler, decoder


def verifier(dossier, police):
    q=json.loads((dossier/'qualification.json').read_text())
    if not q['copie_supprimee'] or q['stage']!=q['reconstruction']:
        raise ValueError('Banque ou reconstruction')
    precedent=q['original']
    with zipfile.ZipFile(dossier/'traces.zip') as archive:
        for cas,n in [('standard',4),('qr',2)]:
            v=q['cas'][cas]
            b=q['banques'][cas]
            if b['avant']['fichier']!=precedent or b['avant']['bases']!=b['apres']['bases']:
                raise ValueError('Continuité OVMF')
            precedent=b['apres']['fichier']
            if (v['avant']!=v['terminal'] or set(v['avant'])!={'media1','interne','temoin_nvme'}
                    or any(s['wr_bytes'] for s in v['terminal'].values()) or v['cpu']!=n
                    or v['image']!=q['image'] or set(v['empreintes'].values())!={hashlib.sha256(bytes(4<<20)).hexdigest()}):
                raise ValueError('Témoins périphériques')
            trace=archive.read(cas+'.log')
            if hashlib.sha256(trace).hexdigest()!=v['trace_sha256'] or not 0<v['debut_trace']<=len(trace):
                raise ValueError('Trace ou SHA-256')
            apres=trace[v['debut_trace']:].splitlines()
            if v.get('pages_cpu'):
                sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'novalogs/usb'))
                from pages_cpu import verifier as verifier_pages
                valeurs=set()
                for ligne in apres:
                    m=re.fullmatch(rb'usb_xhci_cap_read off (0x[0-9a-f]+), ret (0x[0-9a-f]+)',ligne)
                    if not m: raise ValueError('Opération inattendue après entrée noyau')
                    if int(m[1],16)==0x18: valeurs.add(int(m[2],16))
                if valeurs!={v['pages_cpu']['rtsoff']}: raise ValueError('RTSOFF')
                verifier_pages(v['pages_cpu'],valeurs.pop())
            elif any(ligne.strip() for ligne in apres):
                raise ValueError('Activité périphérique après entrée noyau')
            path=dossier/(cas+'.png')
            w,h=map(int,subprocess.check_output(['magick','identify','-format','%w %h',str(path)]).split())
            rgb=subprocess.check_output(['magick',str(path),'-depth','8','rgb:-'])
            ppm=f'P6\n{w} {h}\n255\n'.encode()+rgb
            p=comparer(ppm,v['serie'],police)
            if p!=v['pixels'] or p['divergents']!=0: raise ValueError('Pixels du verdict')
            if (('A8 Collecte PCI QR terminee' in v['serie'])!=(cas=='qr') or
                    'A8 Pilotes actifs 0 | DMA non attribue' not in v['serie'] or
                    'A8 VERDICT PASSIF OK | arret local | A8 ferme' not in v['serie']):
                raise ValueError('Mode ou verdict')
        lignes=archive.read('pages-qr.txt').decode().splitlines()
        brut=assembler(lignes)
        if (len(lignes)!=q['optique']['pages'] or len(brut)!=q['optique']['octets'] or
                hashlib.sha256(brut).hexdigest()!=q['optique']['sha256'] or decoder(brut)['budget_epuise']):
            raise ValueError('Reconstitution optique')
    print('Deux captures conformes, traces périphériques stables et collecte QR vérifiée.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dossier',type=Path)
    cli.add_argument('police',type=Path)
    a=cli.parse_args()
    verifier(a.dossier,a.police)
