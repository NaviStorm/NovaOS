"""Archive déterministe des observations MMIO, des pixels et du port Ethernet Q35."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
from zipfile import Path as ZipPath, ZipFile

from archives import FICHIERS, empreinte, json_bytes, membre, trace_publique
from archives_multi import PASSIF_FICHIERS, chaine, verifier_banque, verifier_passif
from qualifier import exiger, trames, verifier

BASE = '31c0878d1eb61bb95d6aa94a88137b25edc624ad'
OCTETS = 4_005_560_320
CAS = {'mono': 1, 'duo': 2, 'quad': 4, 'discontinu': 6, 'nouveau-irq0': 8, 'efi-inactif': 1}
PORTS = {'ethernet': 'portfinal', 'terminal': 'nshconsole'}
HOTES = ('mmio', 'registres', 'remise', 'resolution', 'port')
SERIE = 'livraisonfinale'


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def profils():
    for cas, n in CAS.items():
        yield f'candidat/{cas}', 'final', cas, n
    yield 'temoin/quad', 'temoin', 'quad', 4


def sources():
    fichiers = {'ovmf.json': 'retrait.json', 'acs.json': 'acs-q35.json', 'flatview.json': 'flatview.json',
                'historique.txt': 'historique.txt', 'abi.txt': 'abi.txt'}
    for arch in ('aarch64', 'x86_64'):
        for suite in HOTES:
            fichiers[f'hotes/{arch}/{suite}.txt'] = f'{suite}-{arch}.txt'
    for nom, image, cas, _ in profils():
        run = f'inactif/mmio-{image}-{cas}-{SERIE}'
        for f in PASSIF_FICHIERS:
            fichiers[f'{nom}/{f}'] = run + '-controle.json' if f == 'controle.json' else f'{run}/{f}'
    for profil, run in PORTS.items():
        for f in (*FICHIERS, 'netctl.json'):
            fichiers[f'{profil}/{f}'] = f'{run}/{f}'
    return fichiers


def construction(root):
    images = {}
    for nom in ('final', 'reproduction', 'temoin'):
        p = root / (nom + '.img')
        exiger(p.stat().st_size == OCTETS, 'Taille de la livraison')
        images[nom] = digest(p)
    exiger(images['final'] == images['reproduction'] != images['temoin'], 'Indépendance des profils')
    stage = {}
    for f in ('BOOTX64.EFI', 'NOVAOS.ELF', 'limine.conf', 'TIERS.TXT'):
        p = root / 'final/stage' / f
        exiger(p.read_bytes() == (root / 'reproduction/stage' / f).read_bytes(), 'Reconstruction du composant ' + f)
        stage[f] = {'sha256': digest(p), 'octets': p.stat().st_size}
    ports = {}
    for profil, run in PORTS.items():
        active = root / run
        kernel = (active / 'stage/NOVAOS.ELF').read_bytes()
        acteurs = {}
        noms = ['82574-natif.elf', '82574-client.elf', '82574-service.elf']
        if profil == 'terminal':
            noms.append('nsh.elf')
        for f in noms:
            matches = {p.read_bytes() for p in (root/'cargo').glob('x86_64-unknown-none/release/build/novaos-*/out/' + f)}
            elf, = [b for b in matches if b and b in kernel]
            acteurs[f] = {'sha256': empreinte(elf), 'octets': len(elf)}
        ports[profil] = dict(image=digest(active/'demarrage.img'), noyau=empreinte(kernel), acteurs=acteurs)
    return dict(base=BASE, octets=OCTETS, images=images, stage=stage, compact=digest(root/'compact.img'),
                arm=digest(root/'cargo-arm/aarch64-unknown-none-softfloat/release/novaos'),
                ports=ports,
                rustc=subprocess.check_output(['rustup','run','stable','rustc','--version'],text=True).strip(),
                qemu=subprocess.check_output(['qemu-system-x86_64','--version'],text=True).splitlines()[0])


def creer(root, archive):
    data = {'construction.json': json_bytes(construction(root))}
    console = (root / PORTS['terminal'] / 'serie.log').read_bytes()
    exiger(len(console) < 2 << 20 and not re.search(
        rb'/Users/|/Volumes/|-----BEGIN [^-]*PRIVATE KEY|github_pat_|ghp_', console), 'Confidentialité de la console')
    for nom, rel in sources().items():
        raw = (root/rel).read_bytes()
        data[nom] = trace_publique(raw) if nom.endswith('qemu.log') else raw
    with ZipFile(archive, 'x') as z:
        for nom, raw in sorted(data.items()):
            membre(z, nom, raw)
    sortie = archive.with_name('nsh-serie.log.gz')
    with sortie.open('xb') as fichier, gzip.GzipFile(filename='', fileobj=fichier, mode='wb', mtime=0) as f:
        f.write(console)


def verifier_registres(r, temoin, fenetre):
    c = r['confinement']
    journal = r['journal']
    b, n = fenetre
    exiger(0xc0 <= n <= 4096 and b > 0 and int(c['drhd'],16) == b and b % 4096 == 0,
           'Base DRHD indépendante')
    for rid in ('0010', '0018'):
        attendu = f'A8 ECAM {rid} ACS absent ATS/PRI/PASID 0/0'
        exiger(attendu in c['ecam_natif_verifie'] and any(l in (attendu, attendu+' | taille inconnue ailleurs')
               for l in journal), 'ECAM du candidat')
    q = c['lectures_independantes']
    noms = {'VER','CAP','ECAP','GSTS','FSTS','RTADDR'}
    for k, bit in (('IQA',2), ('IRTA',8)):
        if q['ECAP'] & bit:
            noms.add(k)
    premier = c['registres_qmp']
    exiger(set(q) == noms and set(premier) == {'ver','cap','ecap','gsts','rtaddr'}
           and all(q[k.upper()] == v for k,v in premier.items()), 'Registres annoncés')
    if temoin:
        def present(k):
            return str(int(bool(q[k] & ~4095))) if k in q else 'n/a'
        exiger(f'A8 Reservation MMIO {b:x} FlatView Q35 labo | CPU RO UC NX' in journal
               and f"A8 CAP {q['CAP']:016x} ECAP {q['ECAP']:016x}" in journal
               and f"A8 GSTS {q['GSTS']:08x} FSTS {q['FSTS']:08x}" in journal
               and f"A8 DRHD {b:x} v{q['VER']:x} TES {q['GSTS']>>31} IRES {(q['GSTS']>>25)&1}" in journal
               and f"A8 Ressources programmees RT {present('RTADDR')} IQ {present('IQA')} IR {present('IRTA')} | propriete inconnue" in journal,
               'Lecture effective des registres et des présences')
    else:
        exiger(f'A8 DRHD {b:x} | registres non etablis : aucune aperture PI attribuable' in journal
               and not any(l.startswith('A8 Reservation MMIO ') for l in journal), 'Attribution générique hors preuve')


def verifier_netctl(c, probe, pcap):
    status = c['ovmf']['mac_status_qmp']
    frames = trames(pcap)
    exiger(probe['mac_status_qmp'] == status and status & 2 and (status >> 6) & 3 != 3,
           'État du lien indépendant')
    vitesse = (10,100,1000)[(status >> 6) & 3]
    duplex = 'full-duplex' if status & 1 else 'half-duplex'
    exiger(probe['rx'] == probe['tx'] == 1 and len(frames) == 2 and probe['sorties'] == [
        f'net1 {s} {vitesse} Mb/s {duplex} | RX 1 TX 1\n' for s in ('lien à l’ouverture','link at open')],
        'Sorties de la commande et compteurs indépendants')


def verifier_console(serie, sortie):
    texte = serie.replace(b'\r', b'')
    marque = sortie.encode()
    refus = b'error: access denied (5)\nnsh> '
    fin = b'VTDM nsh Exit(0)'
    exiger(bool(marque) and texte.count(marque) == 2 and texte.count(refus) == 1 and texte.count(fin) == 1,
           'Témoins de la console nsh')
    exiger(texte.index(marque) < texte.index(refus) < texte.rindex(marque) < texte.index(fin),
           'Ordre du dialogue nsh')


def relire(archive, police):
    with ZipFile(archive) as z:
        exiger(sorted(z.namelist()) == sorted([*sources(), 'construction.json']) and z.testzip() is None, 'Membres ou CRC')
        doc = lambda n: json.loads(z.read(n))
        info, ovmf, flat = (doc(n) for n in ('construction.json', 'ovmf.json', 'flatview.json'))
        ouvertures = chaine(ovmf)
        exiger(info['base'] == BASE and info['octets'] == OCTETS and info['images']['final'] == info['images']['reproduction']
               and info['images']['temoin'] != info['images']['final'], 'Provenance des images')
        exiger(flat['verrou_libere'] and flat['cpu_demarre'] is False, 'FlatView avant le premier CPU')
        acs = doc('acs.json')
        exiger(acs['acs'] == dict(cap=0x5f, avant=0, apres=0x1f) and acs['verrou_libere'] and
               not (acs['cpu_demarre'] or acs['enfant'] or acs['disque']), 'Transition ACS du pont vide')
        resultats = []
        for nom, image, cas, n in profils():
            run = ZipPath(z, nom+'/')
            c = doc(nom+'/controle.json')
            exiger('liberation' in c['verrou'] and ovmf['archive_originale'] in c['originaux'], 'Original et verrou')
            verifier_banque(f'mmio-{image}-{cas}-{SERIE}', c['banque'], ovmf, ouvertures)
            resultats.append(verifier_passif(run, cas, police, image=info['images'][image], vcpu=n))
            if cas != 'efi-inactif':
                verifier_registres(doc(nom+'/resultat.json'), image == 'temoin', flat['fenetre'])
        for profil, session in PORTS.items():
            c = doc(profil+'/controle.json')
            verifier_banque(session, c['ovmf'], ovmf, ouvertures)
            exiger(all(c[k] == info['ports'][profil][k] for k in ('noyau','image')), 'Acteurs et noyau du port')
            resultats.append(verifier(ZipPath(z, profil+'/')))
            probe = doc(profil+'/netctl.json')
            verifier_netctl(c, probe, z.read(profil+'/ethernet.pcap'))
            if profil == 'terminal':
                o = c['ovmf']
                exiger(o['nsh']['sortie'] in probe['sorties'] and o['nsh']['configuration_refusee']
                       and o['nsh']['commandes'] == ['netctl port','netctl address set 192.0.2.4/29','netctl port','exit']
                       and 'VTDM nsh Exit(0)' in o['noyau'], 'Session nsh ou refus de configuration')
                with gzip.open(archive.with_name('nsh-serie.log.gz'), 'rb') as serie:
                    verifier_console(serie.read(), o['nsh']['sortie'])
        return dict(image=info['images']['final'], ouvertures=len(ouvertures), resultats=resultats)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive', type=Path)
    cli.add_argument('police', type=Path)
    cli.add_argument('--depuis', type=Path)
    args = cli.parse_args()
    if args.depuis:
        creer(args.depuis, args.archive)
    print(json.dumps(relire(args.archive, args.police), ensure_ascii=False))
