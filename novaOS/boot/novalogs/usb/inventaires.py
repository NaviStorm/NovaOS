"""Relecture locale des ZIP matériels. Ne publie que ce que l'opérateur choisit explicitement."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile

TABLES = ('APIC','DMAR','HPET','MCFG')
def projeter(path):
    with zipfile.ZipFile(path) as z:
        membres = {'inventaire.json','rapport.txt',*(f'ACPI/{s}.bin' for s in TABLES)}
        if (len(z.infolist()) != len(membres)+1 or set(z.namelist()) != membres|{'SHA256SUMS'}
                or any(i.file_size > 4<<20 for i in z.infolist()) or z.testzip()):
            raise ValueError('Structure ZIP')
        manifest = {}
        for ligne in z.read('SHA256SUMS').decode('utf-8-sig').splitlines():
            sha, nom = ligne.split('  ')
            if nom in manifest or nom not in membres or hashlib.sha256(z.read(nom)).hexdigest() != sha:
                raise ValueError('Empreinte de membre')
            manifest[nom] = sha
        if set(manifest) != membres:
            raise ValueError('Manifeste incomplet')
        for s in TABLES:
            b = z.read('ACPI/'+s+'.bin')
            if len(b)<36 or b[:4]!=s.encode() or struct.unpack_from('<I',b,4)[0]!=len(b) or sum(b)%256:
                raise ValueError('Table ACPI incohérente')
        inventaire = json.loads(z.read('inventaire.json').decode('utf-8-sig'))
        dmar = z.read('ACPI/DMAR.bin')
    unites = []
    pos = 48
    while pos < len(dmar):
        typ, taille = struct.unpack_from('<HH',dmar,pos)
        if taille < 4 or pos+taille>len(dmar):
            raise ValueError('Structure DMAR')
        if typ == 0:
            if taille<16:
                raise ValueError('DRHD')
            unites.append(dict(segment=struct.unpack_from('<H',dmar,pos+6)[0],
                defaut=bool(dmar[pos+4]&1),base_declaree=hex(struct.unpack_from('<Q',dmar,pos+8)[0])))
        pos += taille
    usb = []
    for f in inventaire['Topologie']['Fonctions']:
        hw = f['Materiel']
        if not hw or hw.get('CC') != '0C0330':
            continue
        a = f['PositionPCI']
        ressources = (f['Ressources'] or {}).get('Liste') or []
        usb.append(dict(bdf=f"{a['Segment']:04x}:{a['Bus']:02x}:{a['Device']:02x}.{a['Fonction']}",
                        pci=hw['VEN']+':'+hw['DEV'],revision=hw['REV'],
                        memoire_windows=[(hex(int(r['Debut'])),hex(int(r['Fin']))) for r in ressources
                                          if r['Type']=='Memoire'],
                        nombre_irq_windows=sum(r['Type']=='IRQ' for r in ressources)))
    return dict(xhci=usb,drhd_declarees=unites)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archives',type=Path,nargs='+')
    for f in p.parse_args().archives:
        print(f.stem,json.dumps(projeter(f),ensure_ascii=False,indent=2))
