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


def demarrer(dossier, image, digest, banque, fd, elf, qr, *, n=None, topo=None, ram=384, x2=False, fragment=False, ancien=False, pairs=False, pages=False, haute=False, manque=False, placement_test=False, dimensions=(1024,768)):
    n = n or (2 if qr else 4)
    from fragmentation_r02 import observer, partage, symboles_image
    sym = symboles_image(image) if ancien else live.symboles(elf, ['nova_a8_terminal']+(['novaos::boot::HHDM','novaos::boot::EFI_MAP'] if haute else []))
    with image.open('r+b') as media, image.open('rb') as ro, live.machine(
            dossier, image, FW, banque, ram, topo or n, iommu=True, profil_a8=True, banque_a8=fd,
            cpu_model='max,vendor=GenuineIntel,'+('+' if x2 else '-')+'x2apic', dimensions=dimensions, ram_haute=haute,
            supports=[media], lectures_novalogs=[ro]) as q, debugger() as d:
        evenements = tuple(dict.fromkeys(EVENEMENTS + ECRITURES_XHCI + live.TRACE + ('vtd_reg_read',)))
        for e in evenements:
            q.call('trace-event-set-state', name=e, enable=True)
        if pages:
            import pages_cpu
            q.call('trace-event-set-state', name='usb_xhci_cap_read', enable=True)
        d.sock.settimeout(100)
        if pairs:
            slots=q.call('query-hotpluggable-cpus')
            for slot in slots:
                props=slot['props']
                if 'qom-path' not in slot and props['thread-id']==0:
                    q.call('device_add',driver=slot['type'],id='ap'+str(props['core-id']),**props)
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
        carte=observer(d,live.gmem,sym['novaos::boot::MAP'])
        frontiere=None
        if haute:
            from fragmentation_r02 import frontiere as relever
            frontiere=relever(q,d,live.gmem,sym,carte)
            if placement_test:
                from fragmentation_r02 import instantane_test
                frontiere["instantane"] = instantane_test(q,carte)
            require(frontiere["va"]==0xffff800100000000 and
                    frontiere["physique"]==(None if manque else 1<<32),"Traduction haute à nova_start")
        fixture=partage(d,live.gmem,sym['novaos::boot::MAP']) if fragment else None
        if manque:
            q.call("cont")
            limite=time.monotonic()+75
            while not all(x in lire_serie() for x in (b"Missing",b"refus=R02")):
                if time.monotonic()>limite:
                    raise ValueError("Témoin Missing absent "+repr(lire_serie()[-350:]))
                time.sleep(.05)
            q.call("stop")
            fin=statistiques(q)
            journal=lire_serie().decode(errors="replace")
            require("HHDM herite" in journal and (str(frontiere["va"]) in journal or
                    "ffff800100000000" in journal.lower()),"Adresse R02 Missing")
            require(avant==fin and all(v["wr_bytes"]==0 for v in fin.values()),"Supports Missing")
            q.call("screendump",filename="refus.png",format="png")
            return dict(carte=carte,frontiere=frontiere,image=digest,avant=avant,terminal=fin,
                        panique=journal.splitlines()[-6:])
        if ancien and fragment:
            q.call('cont')
            fin_attente=time.monotonic()+40
            while b'Occupied' not in lire_serie():
                if time.monotonic()>fin_attente:
                    raise ValueError('R02 Occupied absent : '+repr(lire_serie()[-320:]))
                time.sleep(.05)
            q.call('stop')
            fin=statistiques(q)
            require(avant==fin and all(v['wr_bytes']==0 for v in fin.values()),'Supports ancien R02')
            q.call('screendump',filename='refus.png',format='png')
            return dict(carte=carte,fixture=fixture,image=digest,avant=avant,terminal=fin,
                        panique=lire_serie().decode(errors='replace').splitlines()[-4:])
        ptes=pages_cpu.observer(q,d,elf,live.atteindre,ram) if pages else None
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
        if pages:
            ptes["terminal"]={"page":pages_cpu.photographie(q,ram)}
        fin=statistiques(q)
        hw=q.call('query-hotpluggable-cpus')
        apics=sorted(q.call('qom-get',path=c['qom-path'],property='apic-id') for c in hw if 'qom-path' in c)
        if pairs or (n==6 and topo):
            require(apics==([0,2,4,6] if pairs else [0,1,2,4,5,6]),'Identifiants APIC')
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
        if pages:
            offsets={int(v,16) for off,v in re.findall(
                rb"(?m)^usb_xhci_cap_read off (0x[0-9a-f]+), ret (0x[0-9a-f]+)$",brut[debut:])
                if int(off,16)==0x18}
            require(len(offsets)==1,"RTSOFF absent ou instable")
            ptes["rtsoff"]=offsets.pop()
            pages_cpu.verifier(ptes,ptes["rtsoff"])
        for e in evenements:
            require(not any(l.startswith(e.encode()+b' ') for l in brut[debut:].splitlines()),e)
        police,=Path.home().glob('.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs')
        pixels=comparer(Path('photo.ppm').read_bytes(),selection,police)
        require(pixels['divergents']==0,'Différence de pixels')
        require(all(Path(p).stat().st_size==24 for p in ('intel.pcap','inconnu.pcap')),'Trames Ethernet')
    empreintes={p:live.digest(dossier/p) for p in ('interne.raw','nvme.raw')}
    require(set(empreintes.values())=={h(bytes(4<<20))} and live.digest(image)==digest,'Empreintes des supports')
    return dict(cpu=n,ram=ram,frontiere=frontiere,pages_cpu=ptes,topologie=topo or str(n),carte=carte,fixture=fixture,
                apics=apics,lapic=[l for l in lignes if 'SMP LAPIC' in l],identifiants=[l for l in lignes if 'materiel=' in l],avant=avant,terminal=fin,empreintes=empreintes,image=digest,pixels=pixels,
                serie=selection,debut_trace=debut,trace_sha256=h(brut))


def campagne(root, r02=False, cas_demandes=None, haute=False):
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
            profils={'standard':{'pages':True},'qr':{}}
            if r02:
                historique=NOVA.parent.parent/'OS-archives/vtd-collecte-decodeurs-physiques/novaos-vtd-passif-4005560320.img'
                old=d/'ancien.img'
                shutil.copyfile(historique,old)
                old_hash=live.digest(old)
                require(old_hash=='f34db95b5f12cfc2575754a67d04a03c6bdf2c0786aec31b0d91667cd78a4025','Ancienne image')
                pairs=dict(n=4,topo='1,maxcpus=8,sockets=1,cores=4,threads=2',pairs=True,ram=384)
                profils.update(ancien_standard=dict(ancien=True,**pairs),qr_ancien=dict(ancien=True,**pairs),mono=dict(n=1,ram=384),six=dict(n=6,topo='6,sockets=2,cores=3,threads=1',ram=512),
                               huit=dict(n=8,topo='8,sockets=1,cores=4,threads=2',x2=True,ram=640),
                               ancien_fragment=dict(ancien=True,fragment=True,**pairs),
                               standard_fragment=dict(fragment=True,**pairs),
                               qr_fragment=dict(fragment=True,**pairs))
            if haute:
                profils.update(standard_haut=dict(n=4,ram=1536,haute=True,dimensions=(1920,1080)),
                               qr_haut=dict(n=2,ram=768,haute=True,dimensions=(1280,720)))
            if cas_demandes:
                profils={cas:profils[cas] for cas in cas_demandes}
            for cas,params in profils.items():
                suivi=result['banques'][cas]={}
                with utilisation(bank,suivi,attendu=precedent,inscriptible=True,
                                 verifier_politique=lambda p:etat_banque(p,initial,db)) as fd:
                    try:
                        result['cas'][cas]=demarrer(d/cas,old if params.get('ancien') else image,
                            old_hash if params.get('ancien') else digest,bank,fd,
                            root/'diagnostic/cargo/x86_64-unknown-none/release/novaos',cas.startswith('qr'),**params)
                    except (ValueError,RuntimeError,TimeoutError) as err:
                        # Les vérifications du magasin sont hors de ce bloc.
                        result['cas'][cas]={'erreur':str(err)}
                        raise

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
    p.add_argument('--r02',action='store_true')
    p.add_argument('--cas',nargs='+',help='Sélection pour la reprise ciblée d’une campagne')
    p.add_argument("--haute",action="store_true")
    args=p.parse_args()
    campagne(args.racine,args.r02,args.cas,args.haute)
