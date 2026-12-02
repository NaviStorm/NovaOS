"""Observateur de l'origine USB. Aucune signature, écriture RAM invitée ou décision d'admission."""
from contextlib import ExitStack
from pathlib import Path
import json
import os
import shutil
import sys
import time
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from q35 import (NOVA, FW, FW_SHA, OFF, construire, debugger, etat_banque, h, live,
                 originaux, records, require, utilisation)

EVENEMENTS = ("usb_msd_cmd_submit", "scsi_req_parsed", "usb_xhci_doorbell_write",
              "usb_xhci_stop", "usb_xhci_reset", "ide_bus_exec_cmd", "vtd_reg_write")

def statistiques(q):
    return {r['device']: {k: r['stats'][k] for k in ('rd_bytes','wr_bytes','flush_operations')}
            for r in q.call('query-blockstats') if r.get('device') in
            ('media1', 'media2', 'interne', 'temoin_nvme')}

def essai(root, image, digest, bank, fd, cas):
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
        q = stack.enter_context(live.machine(run, image, FW, bank, 384, 1, iommu=cas != 'sans-dmar',
            profil_a8=True, cpu_model='max,vendor=GenuineIntel,-x2apic', banque_a8=fd,
            dimensions=(640,480), supports=media, lectures_novalogs=lectures))
        d = stack.enter_context(debugger())
        for nom in EVENEMENTS:
            q.call('trace-event-set-state', name=nom, enable=True)
        depart = statistiques(q)
        live.atteindre(d, sym['nova_start'])
        avant = statistiques(q)
        require(set(avant) == {'interne','temoin_nvme',*(f'media{i+1}' for i in range(len(media)))}
                and avant['media1']['rd_bytes'] > depart['media1']['rd_bytes'], 'Lecture EFI du support')
        trace = Path('transactions.log')
        debut_trace = trace.stat().st_size
        require(b'usb_msd_cmd_submit' in trace.read_bytes(), 'Temoin BOT pre-EBS absent')
        arbre = lambda: q.call('human-monitor-command', **{'command-line':'info usb'})
        usb_avant = arbre()
        if cas == 'deconnexion':
            q.call('device_del', id='cle1')
        debut = time.monotonic()
        d.sock.settimeout(180)
        live.atteindre(d, sym['nova_a8_terminal'])
        temps = time.monotonic() - debut
        fin = statistiques(q)
        usb_apres = arbre()
        fin_trace = trace.stat().st_size
        journal = Path('serie.log').read_text(errors='replace').splitlines()
        selection = [s for s in journal if any(t in s for t in
            ('Origine USB EFI','USBLEGSUP','xHCI EFI','USB ', 'xHCI DRHD',
             'NOVALOGS REFUS','Collecte PCI QR terminee','VERDICT PASSIF','Console RAM UTF-8'))]
        pci = [dev for b in q.call('query-pci') for dev in b['devices'] if dev['qdev_id'] == 'usb']
        require(len(pci) == 1, 'Controleur QMP')
        x, = pci
        bdf = f"0000:{x['bus']:02x}:{x['slot']:02x}.{x['function']}"
        require(all(avant[k] == fin.get(k) for k in avant if k != 'media1' or cas != 'deconnexion'),
                'E/S apres entree noyau')
        require(all(v['wr_bytes'] == 0 for v in fin.values()), 'Ecriture observee')
    traces = (run/'transactions.log').read_bytes()
    apres = traces[debut_trace:fin_trace].splitlines()
    compte = {e: sum(l.startswith(e.encode()+b' ') for l in apres) for e in EVENEMENTS}
    require(not any(compte.values()), 'Activite inattendue apres entree noyau')
    supports = {p.name:live.digest(p) for p in fichiers}
    require(all(v == digest for v in supports.values()), 'Modification USB')
    vide = h(bytes(4 << 20))
    for nom in ('interne.raw','nvme.raw'):
        supports[nom] = live.digest(run/nom)
        require(supports[nom] == vide, 'Modification stockage interne')
    return dict(serie=selection, usb_avant=usb_avant, usb_apres=usb_apres,
                qmp_bdf=bdf, entree=avant, terminal=fin, evenements_apres=compte,
                trace_sha256=h(traces), trace_intervalle=[debut_trace,fin_trace], supports_apres=supports, secondes=temps)

def main(root):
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
    sortie = dict(image=empreinte, original=OFF, firmware=FW_SHA, cas={}, banques={})
    with live.qualification(NOVA.parent.parent/'OS-worktrees', {}, action='Origine USB sans autorite Q35'):
        with bank.open('xb') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(original)
        try:
            precedent = OFF
            for cas in ('origine','clone','deconnexion','sans-dmar'):
                suivi = sortie['banques'][cas] = {}
                with utilisation(bank, suivi, attendu=precedent, inscriptible=True,
                                 verifier_politique=lambda p:etat_banque(p, initial, db)) as fd:
                    sortie['cas'][cas] = essai(root,image,empreinte,bank,fd,cas)
                precedent = suivi['apres']['fichier']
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
        require('cle1' in usb_avant and ('cle1' in usb_apres) == (cas != 'deconnexion'), 'Topologie QMP')
        require(cas != 'clone' or 'cle2' in usb_avant, 'Clone absent')

if __name__ == '__main__':
    main(Path(sys.argv[1]))
