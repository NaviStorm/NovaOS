"""Comparer sur fichiers ordinaires les deux reconstructions historiques NOVALOGS v2."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import struct
import sys

ATTENDUS = ('a4fac80fe582fa03aca297258e08340f3ee31c232d87878dca4802ca73686964',
            'df63314a8af86fcc38f43c5208cbff88835e7e99c7b6676962a33be42a6e9257')
def lire(p):
    if not stat.S_ISREG(p.stat().st_mode):
        raise ValueError('Fichier ordinaire requis')
    return p.read_bytes()

def h(b):
    return hashlib.sha256(b).hexdigest()

def exiger(ok, message):
    if not ok:
        raise ValueError(message)

def comparer(images, constructions):
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'diagnostic-5n'))
    from verifier5n import geometry, fat_files
    medias = [lire(p) for p in images]
    exiger(tuple(map(h, medias)) == ATTENDUS, 'Empreintes historiques')
    a, b = medias
    # Première entrée de la GPT de référence et son intervalle inclusif.
    table, = struct.unpack_from('<Q',a,512+72)
    debut, fin = struct.unpack_from('<QQ',a,table*512+32)
    exiger(a[:debut*512] == b[:debut*512] and a[(fin+1)*512:] == b[(fin+1)*512:],
           'Écart extérieur à NOVAOS')
    sortie = dict(images=ATTENDUS, octets=len(a), esp_lba=[debut,fin], hors_esp_identique=True)
    noms = ['NOVAOS.ELF','limine.conf','BOOTX64.EFI','TIERS.TXT']
    etages = [{n:lire(d/'stage'/n) for n in noms} for d in constructions]
    for data,etage in zip(medias,etages):
        esp = fat_files(data,geometry(data)['NOVAOS'],'NOVAOS')
        for nom, contenu in etage.items():
            exiger(esp['EFI/BOOT/'+nom if nom=='BOOTX64.EFI' else nom] == contenu, 'Composant extérieur à son ESP')
    for e in etages:
        exiger(hashlib.blake2b(e['NOVAOS.ELF']).hexdigest().encode() in e['limine.conf'],
               'Liaison configuration → noyau')
        exiger(hashlib.blake2b(e['limine.conf']).hexdigest().encode() in e['BOOTX64.EFI'],
               'Liaison PE → configuration')
    confs = [e['limine.conf'] for e in etages]
    noyaux = [hashlib.blake2b(e['NOVAOS.ELF']).hexdigest().encode() for e in etages]
    exiger(all(c.count(k)==1 for c,k in zip(confs,noyaux)) and
           confs[0].replace(noyaux[0],bytes(128))==confs[1].replace(noyaux[1],bytes(128)),
           'Configuration divergente en dehors de son empreinte liée')
    pa, pb = (e['BOOTX64.EFI'] for e in etages)
    ca, cb = (hashlib.blake2b(e['limine.conf']).hexdigest().encode() for e in etages)
    exiger(pa.count(ca)==pb.count(cb)==1 and pa.replace(ca,bytes(128))==pb.replace(cb,bytes(128)),
           'PE divergent en dehors de son empreinte liée')
    sortie['seules_differences_PE_et_configuration'] = 'empreintes BLAKE2b-512 des composants lies'
    sortie['fichiers'] = {k:[h(e[k]) for e in etages] for k in noms}
    sortie['octets_differents'] = {k:sum(x!=y for x,y in zip(etages[0][k],etages[1][k],strict=True))
                                   for k in noms}
    sortie['gestionnaires'] = []
    for racine, e in zip(constructions,etages):
        exe = lire(racine/'cargo/x86_64-unknown-none/release/inventaire')
        exiger(exe in e['NOVAOS.ELF'], 'Gestionnaire embarqué absent')
        sortie['gestionnaires'].append(h(exe))
    sortie['pilotes'] = {}
    for nom in ('alx.elf','e1000e.elf'):
        x,y = (lire(d/'paquets'/nom) for d in constructions)
        exiger(x==y and all(x in e['NOVAOS.ELF'] for e in etages), 'Pilote modifié')
        sortie['pilotes'][nom]=h(x)
    return sortie

def controles(temoins, projection):
    racines = [*temoins,projection]
    sorties = []
    for r in racines:
        cargo = r/'cargo/x86_64-unknown-none/release'
        out, = (cargo/'build').glob('novaos-*/out')
        sorties.append({p.name:h(lire(p)) for p in out.glob('*.elf')})
    exiger(sorties[0].keys()==sorties[1].keys()==sorties[2].keys(),'Catalogues imbriqués incompatibles')
    return dict(
        images_arbres_complets=[h(lire(d.parent/'compare.img')) for d in temoins],
        elf_cli_modifies_apres_deplacement=sorted(k for k in sorties[0] if sorties[0][k]!=sorties[1][k]),
        elf_cli_modifies_par_sous_arbres_lies=sorted(k for k in sorties[1] if sorties[1][k]!=sorties[2][k]),
        gestionnaires_arbres_complets=[h(lire(d/'cargo/x86_64-unknown-none/release/inventaire')) for d in temoins])

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('images',nargs=2,type=Path)
    p.add_argument('constructions',nargs=2,type=Path)
    p.add_argument('--temoins',nargs=2,type=Path,help='Deux constructions en arbre complet, seconde au chemin de la projection')
    a=p.parse_args()
    resultat=comparer(a.images,a.constructions)
    if a.temoins:
        resultat['controles']=controles(a.temoins,a.constructions[1])
    print(json.dumps(resultat,indent=2,sort_keys=True))
