"""Observateur de l'origine USB. Aucune signature, écriture RAM invitée ou décision d'admission."""
from contextlib import ExitStack
from pathlib import Path
import json
import os
import re
import shutil
import sys
import time
import tempfile
import pages_cpu

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from q35 import (NOVA, FW, FW_SHA, OFF, construire, debugger, etat_banque, h, live,
                 originaux, records, require, utilisation)

EVENEMENTS = ("usb_msd_cmd_submit", "scsi_req_parsed", "usb_xhci_doorbell_write",
              "usb_xhci_stop", "usb_xhci_reset", "ide_bus_exec_cmd", "vtd_reg_write")

LECTURES = ("vtd_reg_read", "usb_xhci_cap_read", "usb_xhci_oper_read", "usb_xhci_port_read", "usb_xhci_runtime_read")
ECRITURES_XHCI = ("usb_xhci_oper_write", "usb_xhci_port_write", "usb_xhci_runtime_write")

def statistiques(q):
    return {r['device']: {k: r['stats'][k] for k in ('rd_bytes','wr_bytes','flush_operations')}
            for r in q.call('query-blockstats') if r.get('device') in
            ('media1', 'media2', 'interne', 'temoin_nvme', 'remplacement')}

def observer_pont(q):
    """Observateur externe arrêté à nova_start. Les valeurs ne sont jamais remises au noyau."""
    racines = [dev for b in q.call('query-pci') for dev in b['devices']]
    pont, = [dev for dev in racines if dev['qdev_id'] == 'port-nvme']
    nvme, = [dev for dev in pont['pci_bridge']['devices'] if dev['qdev_id'] == 'nvme']
    require(pont['bus'] == 0 and nvme['bus'] > 0, 'NVMe attendu en aval du pont')
    hmp = lambda cmd:q.call('human-monitor-command', **{'command-line':cmd})
    ranges = set(re.findall(r'([0-9a-f]{16})-([0-9a-f]{16})[^\n]*: pcie-mmcfg\b',hmp('info mtree')))
    require(len(ranges)==1,'Aperture ECAM de l’observateur QMP')
    base,limite = (int(s,16) for s in ranges.pop())
    fonction = base+(pont['slot']<<15)+(pont['function']<<12)
    require(fonction+63<=limite,'Bornes ECAM du pont QMP')
    lecture = hmp(f'xp /16wx 0x{fonction:x}')
    mots = [int(s,16) for s in re.findall(r'\b0x([0-9a-f]{8})\b',lecture)]
    require(len(mots)==16 and mots[0]==pont['id']['vendor']+(pont['id']['device']<<16),
            'Identité du pont QMP')
    return dict(nvme_aval=[0,pont['slot'],nvme['bus'],nvme['slot']], configuration=mots,
                fenetres=pont['pci_bridge']['bus'])

def temoin_decodeurs(q):
    """Étalon externe, au point d'entrée arrêté, avant la fenêtre de mesure invitée."""
    from sonde import _register, cpu_flatview, hmp, windows
    require(not q.call('query-status')['running'], 'BSP en marche')
    vue = cpu_flatview(hmp(q, 'info mtree -f'))
    regs = windows(vue, 'intel_iommu')
    if not regs:
        return None
    unite, = regs
    ecam, = windows(vue, 'pcie-mmcfg-mmio')
    host = {nom: _register(q, ecam, off, taille) for nom, off, taille in
            [('ident',0,4), ('classe_revision',8,4), ('mchbar',0x48,8), ('pciexbar',0x60,8)]}
    lectures = {nom: _register(q, unite, off, taille) for nom, off, taille in
                [('VER',0,4), ('CAP',8,8), ('ECAP',16,8), ('GSTS',0x1c,4), ('RTADDR',0x20,8), ('FSTS',0x34,4)]}
    for nom, off, bit in [('IQA',0x90,1), ('IRTA',0xb8,3)]:
        if lectures['ECAP'] & (1 << bit):
            lectures[nom] = _register(q, unite, off, 8)
    return dict(pont=host, aperture=unite, ecam=ecam, registres=lectures)

def essai(root, image, digest, bank, fd, cas, observer_mmio=False, decodeurs=False):
    run = root / cas
    elf = root.parent/'diagnostic/cargo/x86_64-unknown-none/release/novaos'
    sym = live.symboles(elf, ['nova_a8_terminal'])
    fichiers = [image]
    if cas == 'clone':
        clone = root/'clone.img'
        with image.open('rb') as src, clone.open('xb') as dst:
            shutil.copyfileobj(src, dst)
        fichiers.append(clone)
    with ExitStack() as stack:
        media = [stack.enter_context(f.open('r+b')) for f in fichiers]
        lectures = [stack.enter_context(f.open('rb')) for f in fichiers]
        remplacement = None
        if cas in ('reconnexion','lun-change'):
            remplacement = stack.enter_context((root/'clone.img').open('rb'))
        q = stack.enter_context(live.machine(run, image, FW, bank, 384, 1, iommu=cas != 'sans-dmar',
            profil_a8=True, cpu_model='max,vendor=GenuineIntel,-x2apic', banque_a8=fd,
            dimensions=(640,480), supports=media, lectures_novalogs=lectures, reserve=remplacement, remap_irq=cas=="irq-remappee",
            pont_nvme=cas=="pont-nvme"))
        d = stack.enter_context(debugger())
        surveilles = EVENEMENTS + ECRITURES_XHCI if observer_mmio else EVENEMENTS
        for nom in surveilles:
            q.call('trace-event-set-state', name=nom, enable=True)
        depart = statistiques(q)
        live.atteindre(d, sym['nova_start'])
        avant = statistiques(q)
        pont = observer_pont(q) if cas == 'pont-nvme' else None
        if pont:
            Path('pont-qmp.json').write_text(json.dumps(pont,sort_keys=True,indent=2)+'\n')
        attendus = {'interne','temoin_nvme',*(f'media{i+1}' for i in range(len(media)))}
        if remplacement: attendus.add('remplacement')
        require(set(avant) == attendus
                and avant['media1']['rd_bytes'] > depart['media1']['rd_bytes'], 'Lecture EFI du support')
        trace = Path('transactions.log')
        if observer_mmio:
            for nom in LECTURES:
                q.call('trace-event-set-state', name=nom, enable=True)
        debut_temoin = trace.stat().st_size
        temoin = temoin_decodeurs(q) if decodeurs else None
        debut_trace = trace.stat().st_size
        require(b'usb_msd_cmd_submit' in trace.read_bytes(), 'Temoin BOT pre-EBS absent')
        arbre = lambda: q.call('human-monitor-command', **{'command-line':'info usb'})
        usb_avant = arbre()
        intervalle = None
        lun = None
        if cas in ('deconnexion', 'reconnexion', 'lun-change'):
            q.call('device_del', id='cle1')
            if remplacement:
                intervalle = arbre()
                require('cle1' not in intervalle, 'Retrait non confirme par QMP')
                if cas == 'lun-change':
                    q.call('device_add', driver='usb-bot', bus='usb.0', port='1', id='cle-rebranchee', attached=False)
                    q.call('device_add', driver='scsi-hd', bus='cle-rebranchee.0', drive='remplacement',
                           id='cible-lun', lun=1, **{'scsi-id':0})
                    lun = q.call('qom-get', path='/machine/peripheral/cible-lun', property='lun')
                    require(lun == 1, 'LUN de remplacement')
                    q.call('qom-set', path='/machine/peripheral/cle-rebranchee', property='attached', value=True)
                else:
                    q.call('device_add', driver='usb-storage', bus='usb.0', port='1',
                           id='cle-rebranchee', drive='remplacement')
                require('cle-rebranchee' in arbre(), 'Reconnexion non confirmee')

        debut = time.monotonic()
        d.sock.settimeout(180)
        pages = None
        if observer_mmio and cas == 'origine':
            pages = pages_cpu.observer(q, d, elf, live.atteindre, 384)
        live.atteindre(d, sym['nova_a8_terminal'])
        temps = time.monotonic() - debut
        if pages is not None:
            pages['terminal'] = {'page':pages_cpu.photographie(q, 384)}
        fin = statistiques(q)
        usb_apres = arbre()
        fin_trace = trace.stat().st_size
        journal = Path('serie.log').read_text(errors='replace').splitlines()
        selection = [s for s in journal if any(t in s for t in
            ('Origine USB EFI','USBLEGSUP','xHCI EFI','USB ', 'xHCI DRHD','xHCI BAR GCD','xHCI natif RO','xHCI IR0',
             'NOVALOGS REFUS','Collecte PCI QR terminee','VERDICT PASSIF','Console RAM UTF-8'))]
        racines = [dev for b in q.call('query-pci') for dev in b['devices']]
        pci = [dev for dev in racines if dev['qdev_id'] == 'usb']
        require(len(pci) == 1, 'Controleur QMP')
        x, = pci
        bdf = f"0000:{x['bus']:02x}:{x['slot']:02x}.{x['function']}"
        require(all(avant[k] == fin.get(k) for k in avant if k != 'media1' or cas not in ('deconnexion','reconnexion','lun-change')),
                'E/S apres entree noyau')
        require(all(v['wr_bytes'] == 0 for v in fin.values()), 'Ecriture observee')
    traces = (run/'transactions.log').read_bytes()
    apres = traces[debut_trace:fin_trace].splitlines()
    compte = {e: sum(l.startswith(e.encode()+b' ') for l in apres) for e in surveilles}
    require(not any(compte.values()), 'Activite inattendue apres entree noyau')
    lectures_mmio = {e: sum(l.startswith(e.encode()+b' ') for l in apres) for e in LECTURES} if observer_mmio else {}
    if observer_mmio and cas != 'sans-dmar':
        require(any('xHCI natif RO | ports ' in s for s in selection) and lectures_mmio['usb_xhci_port_read'] > 0,
                'Lecture native xHCI non démontrée')
        require(lectures_mmio['vtd_reg_read'] == 0, 'Lecture VT-d sans aperture indépendante')
    supports = {p.name:live.digest(p) for p in fichiers}
    if cas in ('reconnexion','lun-change'):
        supports['clone.img'] = live.digest(root/'clone.img')
    require(all(v == digest for v in supports.values()), 'Modification USB')
    vide = h(bytes(4 << 20))
    for nom in ('interne.raw','nvme.raw'):
        supports[nom] = live.digest(run/nom)
        require(supports[nom] == vide, 'Modification stockage interne')
    return dict(temoin_vtd=temoin, debut_temoin=debut_temoin, serie=selection, pages_cpu=pages, usb_avant=usb_avant, usb_apres=usb_apres,
                usb_intermediaire=intervalle, lun_remplacement=lun, pont_qmp=pont, lectures_mmio=lectures_mmio, qmp_bdf=bdf, entree=avant, terminal=fin, evenements_apres=compte,
                trace_sha256=h(traces), trace_intervalle=[debut_trace,fin_trace], supports_apres=supports, secondes=temps)

def main(root, remise=False, pont_seul=False, decodeurs=False, temoin=False):
    root = root.resolve(strict=True)
    espace = (NOVA.parent.parent/'OS-build/novalogs-usb-physique').resolve(strict=True)
    require(espace in root.parents and root.stat().st_mode & 0o077 == 0 and
            shutil.disk_usage(root).free > 31<<30, 'Repertoire prive et reserve')
    stage = root/'diagnostic/stage'
    root = Path(tempfile.mkdtemp(prefix='qualification-', dir=root))
    image = root/'diagnostic.img'
    empreinte = construire(image, stage)
    original = originaux()['inactif']
    initial = records(original)
    db, = (h(data) for (nom,_),(_,data) in initial.items() if nom == 'db')
    require(h(original) == OFF and live.digest(FW) == FW_SHA, 'Firmware original')
    bank = root/'admission.fd'
    sortie = dict(politique_aperture='decodeur-natif-v1', image=empreinte, original=OFF, firmware=FW_SHA, cas={}, banques={})
    with live.qualification(NOVA.parent.parent/'OS-worktrees', {}, action='Origine USB sans autorite Q35'):
        with bank.open('xb') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(original)
        try:
            precedent = OFF
            cas_prevus = ['origine','clone','deconnexion','sans-dmar']
            if remise: cas_prevus.extend(('reconnexion', 'irq-remappee', 'lun-change', 'pont-nvme'))
            if pont_seul: cas_prevus = ['pont-nvme']
            if decodeurs: cas_prevus = ['origine', 'sans-dmar', 'pont-nvme', 'irq-remappee']
            for cas in cas_prevus:
                suivi = sortie['banques'][cas] = {}
                with utilisation(bank, suivi, attendu=precedent, inscriptible=True,
                                 verifier_politique=lambda p:etat_banque(p, initial, db)) as fd:
                    sortie['cas'][cas] = essai(root,image,empreinte,bank,fd,cas,remise or pont_seul or decodeurs,decodeurs)
                precedent = suivi['apres']['fichier']
            if temoin:
                import temoin_aperture
                suivi = sortie['banque_temoin'] = {}
                with utilisation(bank, suivi, attendu=precedent, inscriptible=True,
                                 verifier_politique=lambda p:etat_banque(p, initial, db)) as fd:
                    sortie['temoin_mappings'] = temoin_aperture.essai(
                        root,bank,fd,statistiques,temoin_decodeurs,EVENEMENTS + ECRITURES_XHCI)
        finally:
            bank.unlink()
            require(h(originaux()['inactif']) == OFF and live.digest(FW) == FW_SHA, 'Originaux apres essais')
            sortie['copie_supprimee'] = not bank.exists()
            (root/'releve.json').write_text(json.dumps(sortie,indent=2,sort_keys=True)+'\n')

    for cas, observation in sortie['cas'].items():
        selection = observation['serie']
        bdf = observation['qmp_bdf']
        usb_avant, usb_apres = observation['usb_avant'], observation['usb_apres']
        require(any('Origine USB EFI' in s for s in selection) and
                all(any(m in s for s in selection) for m in
                    ('NOVALOGS REFUS','secours QR','Collecte PCI QR terminee','VERDICT PASSIF OK')),
                'Provenance, refus ou secours absent')
        require(any('Origine USB EFI '+bdf in l for l in selection), 'BDF QMP et origine EFI')
        require('cle1' in usb_avant and ('cle1' in usb_apres) == (cas not in ('deconnexion','reconnexion','lun-change')), 'Topologie QMP')
        require(cas != 'clone' or 'cle2' in usb_avant, 'Clone absent')

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('racine', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--remise', action='store_true', help='Matrice complète de remise et contrôle des registres')
    mode.add_argument('--pont-seul', action='store_true', help='Reproduire séparément le cas du NVMe derrière le pont')
    mode.add_argument('--decodeurs', action='store_true', help='Contrelecture VT-d QMP avant la mesure native')
    parser.add_argument('--temoin-mappings', action='store_true', help='Ajouter le binaire témoin FlatView distinct')
    options = parser.parse_args()
    if options.temoin_mappings and not options.decodeurs:
        parser.error('--temoin-mappings exige --decodeurs')
    main(options.racine, options.remise, options.pont_seul, options.decodeurs, options.temoin_mappings)
