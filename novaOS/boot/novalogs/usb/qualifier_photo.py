# SPDX-License-Identifier: MIT
"""Qualification de l'image exacte, par défaut et par sélection réelle du secours."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
from pathlib import Path
import shutil
import tempfile
import time

from q35_natif import (EVENEMENTS, ECRITURES_XHCI, FW, FW_SHA, NOVA, OFF, construire,
                       debugger, etat_banque, h, live, originaux, records, require,
                       statistiques, utilisation)
from pixels_regression import comparer
from regression import attendre, lire_serie

TAILLE = 4_005_560_320


def demarrer(dossier, image, digest, banque, fd, elf, qr):
    n = 2 if qr else 4
    sym = live.symboles(elf, ['nova_a8_terminal'])
    with image.open('r+b') as media, image.open('rb') as ro, live.machine(
            dossier, image, FW, banque, 384, n, iommu=True, profil_a8=True, banque_a8=fd,
            cpu_model='max,vendor=GenuineIntel,-x2apic', dimensions=(1024,768),
            supports=[media], lectures_novalogs=[ro]) as q, debugger() as d:
        evenements = tuple(dict.fromkeys(EVENEMENTS + ECRITURES_XHCI + live.TRACE + ('vtd_reg_read',)))
        for e in evenements:
            q.call('trace-event-set-state', name=e, enable=True)
        d.sock.settimeout(180)
        if qr:
            def choisir():
                attendre(b'Booting automatically',45)
                q.call('send-key', keys=[{'type':'qcode','data':'2'}])
            with ThreadPoolExecutor(max_workers=1) as pool:
                choix=pool.submit(choisir)
                live.atteindre(d,sym['nova_start'])
                choix.result()
        else:
            live.atteindre(d,sym['nova_start'])
        avant=statistiques(q)
        require(set(avant)=={'media1','interne','temoin_nvme'} and avant['media1']['rd_bytes']>0,
                'Origine USB du démarrage')
        trace=Path('transactions.log')
        debut=trace.stat().st_size
        if qr:
            def photographier():
                def attendre_page(marque):
                    fin=time.monotonic()+60
                    while time.monotonic()<fin:
                        texte=lire_serie()
                        if marque in texte: return texte
                        time.sleep(0.04)
                    raise ValueError(f'Page QR absente {marque!r}')
                serie=attendre_page(b'NVQR 1/')
                total=int(re.search(rb'NVQR 1/(\d+)',serie).group(1))
                for i in range(1,total+1):
                    attendre_page(f'NVQR {i}/{total}'.encode())
                    q.call('screendump',filename=f'qr-{i:04d}.png',format='png')
            with ThreadPoolExecutor(max_workers=1) as pool:
                photos=pool.submit(photographier)
                live.atteindre(d,sym['nova_a8_terminal'])
                photos.result()
        else:
            live.atteindre(d,sym['nova_a8_terminal'])
        fin=statistiques(q)
        require(len(q.call('query-cpus-fast'))==n,'Topologie CPU QMP')
        q.call('screendump',filename='photo.ppm')
        lignes=Path('serie.log').read_text(errors='replace').splitlines()
        selection=[s for s in lignes if s.startswith(('A8 ','NVQR '))]
        require(any(s.startswith('NVQR ') for s in lignes)==qr and
                ('A8 Collecte PCI QR terminee' in lignes)==qr,'Mode QR')
        for s in ('Pont 8086:29c0 rev 00','Q35 | aucun VT BAR','DRHD ','decodeur VT-d independant absent',
                  'Pilotes actifs 0','VERDICT PASSIF OK',f'CPU en ligne {(1<<n)-1:04x} / {n}'):
            require(any(s in l for l in selection),s)
        require(avant==fin and all(v['wr_bytes']==0 for v in fin.values()),'E/S des supports')
        brut=trace.read_bytes()
        for e in evenements:
            require(not any(l.startswith(e.encode()+b' ') for l in brut[debut:].splitlines()),e)
        police,=Path.home().glob('.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs')
        pixels=comparer(Path('photo.ppm').read_bytes(),selection,police)
        require(pixels['divergents']==0,'Différence de pixels')
        require(all(Path(p).stat().st_size==24 for p in ('intel.pcap','inconnu.pcap')),'Trames Ethernet')
    empreintes={p:live.digest(dossier/p) for p in ('interne.raw','nvme.raw')}
    require(set(empreintes.values())=={h(bytes(4<<20))} and live.digest(image)==digest,'Empreintes des supports')
    return dict(cpu=n,avant=avant,terminal=fin,empreintes=empreintes,image=digest,pixels=pixels,
                serie=selection,debut_trace=debut,trace_sha256=h(brut))


def campagne(root):
    root=root.resolve(strict=True)
    require((NOVA.parent.parent/'OS-build/novalogs-usb-physique').resolve() in root.parents
            and not root.stat().st_mode & 0o077 and shutil.disk_usage(root).free>32<<30,'Répertoire privé')
    stage=root/'diagnostic/stage'
    d=Path(tempfile.mkdtemp(prefix='photo-',dir=root))
    image=d/'novaos-vtd.img'
    digest=construire(image,stage,TAILLE)
    original=originaux()['inactif']
    initial=records(original)
    db,=(h(data) for (nom,_),(_,data) in initial.items() if nom=='db')
    require(h(original)==OFF and live.digest(FW)==FW_SHA,'Originaux')
    result={'image':digest,'taille':TAILLE,'banques':{},'cas':{}}
    with live.qualification(NOVA.parent.parent/'OS-worktrees',{},action='Photographie passive VT-d'):
        bank=d/'admission.fd'
        with bank.open('xb') as f:
            os.fchmod(f.fileno(),0o400)
            f.write(original)
        try:
            precedent=OFF
            for cas in ('standard','qr'):
                suivi=result['banques'][cas]={}
                with utilisation(bank,suivi,attendu=precedent,inscriptible=True,
                                 verifier_politique=lambda p:etat_banque(p,initial,db)) as fd:
                    result['cas'][cas]=demarrer(d/cas,image,digest,bank,fd,
                        root/'diagnostic/cargo/x86_64-unknown-none/release/novaos',cas=='qr')
                precedent=suivi['apres']['fichier']
        finally:
            bank.unlink()
            require(h(originaux()['inactif'])==OFF and live.digest(FW)==FW_SHA,'Originaux après campagne')
            result.update(copie_supprimee=not bank.exists(),original=OFF,firmware=FW_SHA)
            (d/'qualification.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(d)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('racine',type=Path)
    campagne(p.parse_args().racine)
