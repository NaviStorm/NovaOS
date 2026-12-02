"""Archivage et contrelecture hors VM des quatre observations, sans signataire."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

CAS = ('origine', 'clone', 'deconnexion', 'sans-dmar')
TRACE = ('ide_bus_exec_cmd','scsi_req_parsed','usb_msd_cmd_submit','usb_xhci_doorbell_write',
         'usb_xhci_reset','usb_xhci_stop','vtd_reg_write')
def h(b):
    return hashlib.sha256(b).hexdigest()

def exiger(condition, message):
    if not condition:
        raise ValueError(message)

def relire_fichiers_historiques(path):
    """Rejoue uniquement les secteurs des fichiers. Le vérificateur de l'image complète reste distinct."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from implantation import creer
    from lecture import CAPACITES, moderne

    zones = dict(zip(CAPACITES, creer()[1][0], strict=True))
    blocs = {nom: bytearray(capacite) for nom, capacite in CAPACITES.items()}
    with zipfile.ZipFile(path) as z:
        exiger(z.testzip() is None, 'CRC archive historique')
        constat = json.loads(z.read('nominal/mesure.json'))['constat']
        ecritures = constat['ecritures']
        exiger(ecritures == constat['relectures'] and len(ecritures) == constat['fsync']
               and ecritures[-1] == [zones['SHA256SUMS'][0] // 512, 1], 'Durabilité historique')
        for i, (lba, quantite) in enumerate(ecritures):
            pos = lba * 512
            data = z.read(f'nominal/{i}.bin')
            exiger(1 <= quantite <= 4 and len(data) == quantite * 512, 'Tranche historique')
            nom, = [k for k, (p, n) in zones.items() if p <= pos and pos + len(data) <= p + n]
            offset = pos - zones[nom][0]
            blocs[nom][offset:offset+len(data)] = data
        _, fichiers = moderne('BOOT0001', {k: bytes(v) for k, v in blocs.items()})
        exiger(constat['fichiers'] == {k: {'octets': len(v), 'sha256': h(v)} for k, v in fichiers.items()},
               'Fichiers logiques du lecteur macOS')
    print(f'{len(fichiers)} fichiers historiques vérifiés, {sum(map(len, fichiers.values()))} octets utiles')

def archiver(root, path):
    with zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED) as z:
        z.write(root/'releve.json','releve.json')
        traces = set()
        for cas in CAS:
            z.write(root/cas/'serie.log',cas+'/serie.log')
            trace = (root/cas/'transactions.log').read_bytes()
            nom = f'traces/{h(trace)}.log'
            if nom not in traces:
                z.writestr(nom,trace)
                traces.add(nom)
    verifier(path)

def verifier(path):
    with zipfile.ZipFile(path) as z:
        exiger(z.testzip() is None, 'CRC ZIP')
        d = json.loads(z.read('releve.json'))
        exiger(set(d['cas']) == set(d['banques']) == set(CAS), 'Matrice incomplète')
        exiger(d['copie_supprimee'] and d['original']=='8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0',
               'Magasin original ou clôture')
        precedent = d['original']
        origines = []
        membres = {'releve.json'}
        for cas in CAS:
            obs = d['cas'][cas]
            b = d['banques'][cas]
            exiger(b['avant']['fichier']==precedent and b['avant']['bases']==b['apres']['bases']
                   and {'PK','KEK','db','dbx'} <= set(b['avant']['bases']), 'Continuité UEFI')
            precedent = b['apres']['fichier']
            serie = cas+'/serie.log'
            ref = 'traces/'+obs['trace_sha256']+'.log'
            membres.update((serie,ref))
            log = z.read(serie).decode().splitlines()
            traces = z.read(ref)
            a,f = obs['trace_intervalle']
            exiger(h(traces)==obs['trace_sha256'] and 0<a<=f<=len(traces),'Empreinte ou bornes trace')
            exiger(not traces[f:], 'Trace émise après la dernière observation, attribution temporelle à revoir')
            exiger(b'usb_msd_cmd_submit ' in traces[:a] and b'scsi_req_parsed ' in traces[:a]
                   and b'usb_xhci_stop ' in traces[:a], 'Témoins USB avant noyau')
            lignes = traces[a:f].splitlines()
            for nom in TRACE:
                exiger(obs['evenements_apres'][nom] == 0 and
                       not any(l.startswith(nom.encode()+b' ') for l in lignes), 'Commande après entrée')
            cle = lambda s: s.split('A8 Origine USB EFI ',1)[1]
            origine, = [cle(s) for s in log if 'A8 Origine USB EFI ' in s]
            exiger(origine.startswith(obs['qmp_bdf']+' ') and 'route [(0, 0)]' in origine, 'BDF / route')
            origines.append(origine)
            exiger('Port 1,' in obs['usb_avant'] and 'cle1' in obs['usb_avant'] and
                   ('cle1' in obs['usb_apres'])==(cas!='deconnexion') and
                   ('cle2' in obs['usb_avant'])==(cas=='clone'),'Présence des supports QMP')
            for texte in ('RUN 1 HALT 0','NOVALOGS REFUS','NVQR ','Collecte PCI QR terminee','VERDICT PASSIF OK'):
                exiger(any(texte in s for s in log),texte)
            raison = 'DRHD non resolue' if cas == 'sans-dmar' else 'aucune aperture PI attribuable'
            exiger(any('NOVALOGS REFUS | ' + raison in s for s in log), 'Motif de refus')
            exiger(not any('export verifie' in s for s in log),'Annonce de dépôt')
            attendu = {'diagnostic.img': d['image'],'interne.raw':h(bytes(4<<20)),'nvme.raw':h(bytes(4<<20))}
            if cas=='clone': attendu['clone.img']=d['image']
            exiger(obs['supports_apres']==attendu,'SHA des supports')
            presents = {'interne', 'temoin_nvme', 'media1'}
            if cas == 'clone':
                presents.add('media2')
            exiger(set(obs['entree']) == presents, 'Périphériques au point d’entrée')
            exiger(set(obs['terminal']) == (presents - {'media1'} if cas == 'deconnexion' else presents),
                   'Périphériques au point terminal')
            exiger(all(c['wr_bytes'] == 0 for c in obs['entree'].values()), 'Écriture avant le noyau')
            for dev, avant in obs['entree'].items():
                fin = obs['terminal'].get(dev)
                if dev=='media1' and fin is None and cas=='deconnexion': continue
                exiger(avant==fin and fin['wr_bytes']==0, 'Compteurs média '+dev)
        exiger(len(set(origines))==1,'Comparaison des chemins hérités')
        exiger(len(z.infolist())==len(membres) and set(z.namelist())==membres, 'Membres inattendus')
    print('4 démarrages, provenance EFI, retrait QMP, traces, empreintes et banques vérifiés')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path)
    p.add_argument('--depuis', type=Path)
    p.add_argument('--fichiers-historiques', type=Path)
    a = p.parse_args()
    if a.depuis is None:
        verifier(a.archive)
    else:
        archiver(a.depuis,a.archive)
    if a.fichiers_historiques:
        relire_fichiers_historiques(a.fichiers_historiques)
