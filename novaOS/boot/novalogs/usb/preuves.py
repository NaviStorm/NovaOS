"""Archivage des traces et contrelecture hors VM, sans signataire."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import sys
import zipfile
from pages_cpu import verifier as verifier_pages_cpu

CAS = ('origine', 'clone', 'deconnexion', 'sans-dmar')
REMISE = CAS + ('reconnexion', 'irq-remappee', 'lun-change', 'pont-nvme')
DECODEURS = ('origine', 'sans-dmar', 'pont-nvme', 'irq-remappee')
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

def matrice(d):
    for ordre in (CAS, REMISE, DECODEURS):
        if set(d['cas']) == set(ordre) == set(d['banques']):
            return ordre
    raise ValueError('Matrice incomplète')

def lectures_natives(cas, obs, lignes, log):
    """Les champs imprimés par NovaOS doivent se retrouver dans les valeurs émises par le modèle."""
    categories = ('usb_xhci_cap_read', 'usb_xhci_oper_read', 'usb_xhci_port_read',
                  'usb_xhci_runtime_read', 'vtd_reg_read')
    brut = {nom: [l.decode() for l in lignes if l.startswith(nom.encode()+b' ')] for nom in categories}
    exiger({k:len(v) for k,v in brut.items()} == obs['lectures_mmio'], 'Décompte MMIO indépendant')
    exiger(not brut['vtd_reg_read'], 'Lecture VT-d sans aperture')
    if cas == 'sans-dmar':
        exiger(not any(brut.values()) and any('ECAM ou DMAR indisponible' in s for s in log),
               'Registre lu dans le cas sans DRHD')
        return
    def registres(nom):
        resultat = {}
        for ligne in brut[nom]:
            m = re.fullmatch(nom+r' off (0x[0-9a-f]+), ret (0x[0-9a-f]+)', ligne)
            exiger(m, 'Syntaxe de trace '+nom)
            offset, valeur = (int(x,16) for x in m.groups())
            exiger(resultat.setdefault(offset,valeur) == valeur, 'Registre instable')
        return resultat
    cap = registres('usb_xhci_cap_read')
    if cas == 'origine':
        verifier_pages_cpu(obs['pages_cpu'], cap[0x18])
    op = registres('usb_xhci_oper_read')
    ir = registres('usb_xhci_runtime_read')
    ports = {}
    for ligne in brut['usb_xhci_port_read']:
        m = re.fullmatch(r'usb_xhci_port_read port (\d+), off 0x0000, ret (0x[0-9a-f]+)',ligne)
        exiger(m, 'Syntaxe PORTSC')
        numero = int(m[1])
        exiger(numero not in ports, 'Lecture PORTSC dupliquée')
        ports[numero] = int(m[2],16)
    n = cap[4] >> 24
    exiger(n and set(ports)==set(range(1,n+1)), 'Ports non couverts')
    connectes = sum(v&1 for v in ports.values())
    changements = sum(bool(v & 0x80fe0010) for v in ports.values())
    exiger(connectes == obs['usb_apres'].count('Port '), 'Désaccord QMP/PORTSC')
    exiger(bool(changements) == (cas in ('deconnexion','reconnexion','lun-change')),
           'Changement de port injecté')
    def bit(valeur, masque):
        return str(bool(valeur & masque)).lower()
    ligne = (f'ports {n} connectes {connectes} changements {changements} '
             f'RUN {bit(op[0],1)} HALT {bit(op[4],1)}')
    etat = (f'CRR {bit(op[0x18],8)} DCBAA '
            f'{str(bool(op[0x30]&~63 or op.get(0x34,0))).lower()} EINT {bit(op[4],8)}')
    exiger(any(ligne in s and etat in s for s in log), 'État xHCI du noyau')
    exiger(not op[0]&1 and op[4]&1 and ir[0x20]&3 == 3, 'Arrêt et interruption héritée')
    table = bool(ir[0x30]&~63 or ir[0x34])
    dequeue = bool(ir[0x38]&~15 or ir[0x3c])
    champs = (f'IE {bit(ir[0x20],2)} IP {bit(ir[0x20],1)} ERSTSZ {ir[0x28]} '
              f'ERSTBA {str(table).lower()} ERDP {str(dequeue).lower()} EHB {bit(ir[0x38],8)}')
    exiger(any('xHCI IR0 RO | '+champs in s for s in log), 'État IR0 du noyau')
    if cas == 'pont-nvme':
        pont = obs['pont_qmp']
        bus, _, secondaire, _ = pont['nvme_aval']
        exiger(bus == 0 and secondaire == pont['fenetres']['secondary'] and secondaire > 0,
               'Position du témoin NVMe selon QMP')
        exiger(pont['configuration'][9:12]==[0x0001fff1,0xffffffff,0],
               'Fenêtre préchargeable inactive vue par QMP')

def archiver(root, path, remise=False):
    with zipfile.ZipFile(path, 'x', zipfile.ZIP_DEFLATED) as z:
        z.write(root/'releve.json','releve.json')
        traces = set()
        releve = json.loads((root/'releve.json').read_text())
        cas_enregistres = list(matrice(releve))
        if 'temoin_mappings' in releve:
            cas_enregistres.append('temoin')
        for cas in cas_enregistres:
            z.write(root/cas/'serie.log',cas+'/serie.log')
            trace = (root/cas/'transactions.log').read_bytes()
            nom = f'traces/{h(trace)}.log'
            if nom not in traces:
                z.writestr(nom,trace)
                traces.add(nom)
    verifier(path, remise)

def verifier(path, remise=False):
    with zipfile.ZipFile(path) as z:
        exiger(z.testzip() is None, 'CRC ZIP')
        d = json.loads(z.read('releve.json'))
        ordre = matrice(d)
        exiger(not remise or ordre == REMISE, 'La matrice de remise native est requise')
        exiger(d['copie_supprimee'] and d['original']=='8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0',
               'Magasin original ou clôture')
        precedent = d['original']
        origines = []
        membres = {'releve.json'}
        for cas in ordre:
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
            if ordre == DECODEURS:
                exiger(d.get('politique_aperture') == 'decodeur-natif-v1', 'Politique native requise')
                temoin = obs['temoin_vtd']
                debut = obs['debut_temoin']
                exiger(0 < debut <= a, 'Intervalle du témoin externe')
                if cas == 'sans-dmar':
                    exiger(temoin is None and b'vtd_reg_read ' not in traces[debut:a], 'Unité inattendue')
                else:
                    exiger(temoin['pont']['ident'] == 0x29c08086 and temoin['pont']['classe_revision'] == 0x06000000 and
                           temoin['pont']['mchbar'] == 0 and temoin['pont']['pciexbar'] & 7 == 1 and
                           temoin['pont']['pciexbar'] & ~7 == temoin['ecam'][0], 'Pont Q35')
                    regs = temoin['registres']
                    attendus = {'VER','CAP','ECAP','GSTS','FSTS','RTADDR'}
                    if regs['ECAP'] & 2: attendus.add('IQA')
                    if regs['ECAP'] & 8: attendus.add('IRTA')
                    exiger(set(regs) == attendus and regs['VER'] >> 4 in (1,2), 'Registres annoncés')
                    commandes = {'VER':(0,4),'CAP':(8,8),'ECAP':(16,8),'GSTS':(0x1c,4),
                                 'RTADDR':(0x20,8),'FSTS':(0x34,4),'IQA':(0x90,8),'IRTA':(0xb8,8)}
                    observe = []
                    for l in traces[debut:a].splitlines():
                        m = re.fullmatch(rb'vtd_reg_read addr (0x[0-9a-f]+) size (0x[0-9a-f]+)',l)
                        exiger(m, 'Accès inattendu pendant la contrelecture')
                        observe.append(tuple(int(v,16) for v in m.groups()))
                    exiger(observe == [v for k,v in commandes.items() if k in attendus],
                           'Offsets, largeurs ou nombre de lectures du témoin')
                    base, dernier = temoin['aperture']
                    exiger(base % 4096 == 0 and base > 0 and 0xc0 <= dernier-base+1 <= 4096 and
                           any(f'DRHD {base:x} | registres non etablis : decodeur VT-d independant absent'
                               in l for l in log), 'Aperture QMP et refus du noyau')
            if ordre in (REMISE, DECODEURS):
                lectures_natives(cas,obs,lignes,log)
            ecritures_xhci = ('usb_xhci_oper_write','usb_xhci_port_write','usb_xhci_runtime_write')
            if ordre in (REMISE, DECODEURS):
                # OVMF utilise chaque chemin avant l'arrêt à nova_start. Ceci
                # distingue un compteur réellement armé d'un tracepoint muet.
                for nom in ecritures_xhci:
                    exiger(any(l.startswith(nom.encode()+b' ') for l in traces[:a].splitlines()),
                           'Témoin d’écriture pré-EBS absent '+nom)
            for nom in TRACE + (ecritures_xhci if ordre in (REMISE, DECODEURS) else ()):
                exiger(obs['evenements_apres'][nom] == 0 and
                       not any(l.startswith(nom.encode()+b' ') for l in lignes), 'Commande après entrée')
            cle = lambda s: s.split('A8 Origine USB EFI ',1)[1]
            origine, = [cle(s) for s in log if 'A8 Origine USB EFI ' in s]
            exiger(origine.startswith(obs['qmp_bdf']+' ') and 'route [(0, 0)]' in origine, 'BDF / route')
            origines.append(origine)
            exiger('Port 1,' in obs['usb_avant'] and 'cle1' in obs['usb_avant'] and
                   ('cle1' in obs['usb_apres'])==(cas not in ('deconnexion','reconnexion','lun-change')) and
                   ('cle2' in obs['usb_avant'])==(cas=='clone'),'Présence des supports QMP')
            if cas in ('reconnexion','lun-change'):
                exiger(not obs['usb_intermediaire'].strip() and
                       'Port 1,' in obs['usb_apres'] and 'cle-rebranchee' in obs['usb_apres'],
                       'Retrait puis nouvelle incarnation sur le port original')
            if cas == 'lun-change':
                exiger(obs['lun_remplacement']==1, 'LUN du remplaçant')
            for texte in ('RUN 1 HALT 0','NOVALOGS REFUS','NVQR ','Collecte PCI QR terminee','VERDICT PASSIF OK'):
                exiger(any(texte in s for s in log),texte)
            politique = d.get('politique_aperture')
            exiger(politique in (None, 'decodeur-natif-v1'), 'Politique de preuve inconnue')
            raison = 'decodeur VT-d independant absent' if politique else 'aucune aperture PI attribuable'
            if cas == 'sans-dmar':
                raison = 'DRHD non resolue'
            exiger(any('NOVALOGS REFUS | ' + raison in s for s in log), 'Motif de refus')
            exiger(not any('export verifie' in s for s in log),'Annonce de dépôt')
            attendu = {'diagnostic.img': d['image'],'interne.raw':h(bytes(4<<20)),'nvme.raw':h(bytes(4<<20))}
            if cas in ('clone','reconnexion','lun-change'): attendu['clone.img']=d['image']
            exiger(obs['supports_apres']==attendu,'SHA des supports')
            presents = {'interne', 'temoin_nvme', 'media1'}
            if cas == 'clone':
                presents.add('media2')
            if cas in ('reconnexion','lun-change'): presents.add('remplacement')
            exiger(set(obs['entree']) == presents, 'Périphériques au point d’entrée')
            exiger(set(obs['terminal']) == (presents - {'media1'} if cas in ('deconnexion','reconnexion','lun-change') else presents),
                   'Périphériques au point terminal')
            exiger(all(c['wr_bytes'] == 0 for c in obs['entree'].values()), 'Écriture avant le noyau')
            for dev, avant in obs['entree'].items():
                fin = obs['terminal'].get(dev)
                if dev=='media1' and fin is None and cas in ('deconnexion','reconnexion','lun-change'): continue
                exiger(avant==fin and fin['wr_bytes']==0, 'Compteurs média '+dev)
        if 'temoin_mappings' in d or 'banque_temoin' in d:
            import temoin_aperture
            exiger(ordre == DECODEURS and 'temoin_mappings' in d and 'banque_temoin' in d,
                   'Témoin réservé à la campagne décodeurs')
            b = d['banque_temoin']
            exiger(b['avant']['fichier']==precedent and b['avant']['bases']==b['apres']['bases']
                   and {'PK','KEK','db','dbx'} <= set(b['avant']['bases']), 'Banque du témoin')
            obs = d['temoin_mappings']
            ref = 'traces/'+obs['trace_sha256']+'.log'
            membres.update(('temoin/serie.log',ref))
            temoin_aperture.verifier(obs,z.read(ref),z.read('temoin/serie.log').decode())
        exiger(len(set(origines))==1,'Comparaison des chemins hérités')
        exiger(len(z.infolist())==len(membres) and set(z.namelist())==membres, 'Membres inattendus')
    print(f'{len(ordre)} démarrages du diagnostic, traces, empreintes et banques vérifiés')
    if 'temoin_mappings' in d:
        print('Témoin VT-d distinct : feuillet unique, PAT, retrait et lectures vérifiés')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive', type=Path)
    p.add_argument('--depuis', type=Path)
    p.add_argument('--remise', action='store_true', help='Exiger la matrice native et les lectures MMIO indépendantes')
    p.add_argument('--fichiers-historiques', type=Path)
    a = p.parse_args()
    if a.depuis is None:
        verifier(a.archive,a.remise)
    else:
        archiver(a.depuis,a.archive,a.remise)
    if a.fichiers_historiques:
        relire_fichiers_historiques(a.fichiers_historiques)
