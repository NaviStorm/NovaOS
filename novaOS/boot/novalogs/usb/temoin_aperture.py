# SPDX-License-Identifier: MIT
"""Contre-épreuve positive du binaire de laboratoire distinct. Aucune entrée dans l'invité."""
import base64
import collections
from contextlib import ExitStack
from pathlib import Path
import re
import struct
import zlib

from hashlib import sha256

import pages_cpu
from pages_cpu import exiger as require

def h(data):
    return sha256(data).hexdigest()


def ouvrir_table(texte):
    """Le banc archive exactement un feuillet de 4 Kio par entrée."""
    require(isinstance(texte,str) and len(texte) <= 8192, 'Taille du bloc de table')
    moteur = zlib.decompressobj()
    brut = moteur.decompress(base64.b64decode(texte,validate=True), 4097)
    require(len(brut)==4096 and moteur.eof and not moteur.unused_data, 'Page de table compressée')
    return brut


def aperture(q):
    from sonde import cpu_flatview, hmp, windows
    vue = cpu_flatview(hmp(q, 'info mtree -f'))
    (base, fin), = windows(vue, 'intel_iommu')
    require(base and base % 4096 == 0 and 0xc0 <= fin-base+1 <= 4096, 'Géométrie du modèle')
    voisins = [(int(a,16),int(b,16)) for a,b in re.findall(
        r'(?m)^\s*([0-9a-f]+)-([0-9a-f]+) \(prio ', vue)
        if int(a,16) < base+4096 and base <= int(b,16)]
    require(voisins == [(base,fin)], 'Décodeur voisin sur la page du témoin')
    return base,fin


def alias_cpu(instant, cible, table):
    """Marche indépendante sur toutes les entrées présentes depuis CR3, grandes pages incluses."""
    masque = pages_cpu.MASQUE
    ram = instant['ram_ordinaire']
    cache = {}

    def marcher(adresse, niveau, chemin):
        require(adresse not in chemin and sum(b <= adresse and adresse+4096 <= e for b,e in ram) == 1,
                'Cycle ou table CPU hors RAM')
        cle = (adresse,niveau)
        if cle in cache:
            return cache[cle]
        trouvees = []
        brut = table(adresse)
        require(len(brut) == 4096, 'Page de table incomplète')
        for i,(mot,) in enumerate(struct.iter_unpack('<Q',brut)):
            if not mot & 1:
                continue
            base = mot & masque
            virt = i << niveau
            if niveau == 12 or niveau < 39 and mot & 128:
                taille = 1 << niveau
                base &= -taille
                if base <= cible < base+taille:
                    trouvees.append(virt + cible-base)
            else:
                require(niveau != 39 or not mot & 128, 'PS réservé dans PML4')
                trouvees.extend(virt | v for v in marcher(base,niveau-9,chemin | {adresse}))
            require(len(trouvees) <= 1, 'Alias CPU du feuillet VT-d')
        cache[cle] = trouvees
        return trouvees
    return [v | (0xffff << 48 if v & (1<<47) else 0)
            for v in marcher(instant['cr3'] & masque,39,set())]


def tables(q, instant, page, destination):
    from sonde import hmp
    def lire(p):
        cle = hex(p)
        if cle in destination:
            return ouvrir_table(destination[cle])
        texte = hmp(q, f'xp /512gx {p:#x}')
        mots = []
        for l in texte.splitlines():
            adresse, sep, champs = l.partition(':')
            require(sep and int(adresse,16) == p+8*len(mots), 'Adresse de lecture QMP')
            for n in champs.split():
                require(re.fullmatch(r'0x[0-9a-fA-F]{16}',n), 'Mot de table CPU')
                mots.append(int(n,16))
        brut = struct.pack('<512Q',*mots)
        destination[cle] = base64.b64encode(zlib.compress(brut,9)).decode()
        return brut
    return alias_cpu(instant,page,lire)


def essai(root, bank, fd, stats, temoin, evenements):
    from q35 import construire, debugger, FW, live
    build = root.parent/'temoin'
    elf = build/'cargo/x86_64-unknown-none/release/novaos'
    image = root/'temoin.img'
    empreinte = construire(image,build/'stage')
    ref_base, taille = struct.unpack('<QQ',(root.parent/'aperture-q35.bin').read_bytes())
    noms = live.symboles(elf,['nova_a8_terminal','novaos::hardware::physical_dma::lecture::lire'])
    lecteur = noms['novaos::hardware::physical_dma::lecture::lire']
    pat = pages_cpu.retour_pat(elf,[(a,n) for a,n,s in pages_cpu.table_symboles(elf)
        if s.startswith('<novaos::heap::global::KernelAllocator>::with::') and
           'physical_dma::lecture::Capacites,' in s and 'Observation>::drhd::' in s])
    run = root/'temoin'
    with ExitStack() as stack:
        media = stack.enter_context(image.open('r+b'))
        ro = stack.enter_context(image.open('rb'))
        q = stack.enter_context(live.machine(run,image,FW,bank,384,1,iommu=True,profil_a8=True,
            cpu_model='max,vendor=GenuineIntel,-x2apic',banque_a8=fd,dimensions=(640,480),
            supports=[media],lectures_novalogs=[ro],remap_irq=True))
        require(not q.call('query-status')['running'], 'CPU déjà lancé')
        base, fin = aperture(q)
        require((ref_base,taille) == (base,fin-base+1),'Fenêtre du témoin avant démarrage')
        for e in evenements:
            q.call('trace-event-set-state',name=e,enable=True)
        d = stack.enter_context(debugger())
        live.atteindre(d,noms['nova_start'])
        avant = stats(q)
        q.call('trace-event-set-state',name='vtd_reg_read',enable=True)
        observation = temoin(q)
        require(aperture(q) == (base,fin),'Changement de placement')
        trace = Path('transactions.log')
        debut = trace.stat().st_size
        live.atteindre(d,pat)
        r = pages_cpu.registres(q)
        require(r['RCX']==0x277,'MSR attendu IA32_PAT')
        live.atteindre(d,lecteur)
        actif = pages_cpu.photographie(q,384)
        archive = {}
        require(tables(q,actif,base,archive) == [pages_cpu.VA], 'Mapping unique et actif')
        live.atteindre(d,noms['nova_a8_terminal'])
        terminal = pages_cpu.photographie(q,384)
        fin_tables = {}
        require(tables(q,terminal,base,fin_tables) == [], 'Mapping encore actif')
        apres = stats(q)
        require(avant == apres and set(avant) == {'interne','temoin_nvme','media1'}, 'E/S sur témoin')
    brut = (run/'transactions.log').read_bytes()
    disque_vide = h(bytes(4<<20))
    supports = {p.name:live.digest(p) for p in (image,run/'interne.raw',run/'nvme.raw')}
    require(supports == {'temoin.img':empreinte,'interne.raw':disque_vide,'nvme.raw':disque_vide}, 'Octets des supports')
    return dict(observation=observation, image=empreinte, supports=supports, entree=avant, terminal=apres,
                va=pages_cpu.VA,ram_mio=384,lecture=dict(page=actif,tables=archive,
                pat=(r['RDX']&0xffffffff)<<32 | (r['RAX']&0xffffffff),rip=lecteur,rip_pat=pat),
                retrait=dict(page=terminal,tables=fin_tables), trace_sha256=h(brut), debut=debut)


def verifier(obs, brut, log):
    positions = {'VER':(0,4),'CAP':(8,8),'ECAP':(16,8),'GSTS':(0x1c,4),
                 'RTADDR':(0x20,8),'FSTS':(0x34,4),'IQA':(0x90,8),'IRTA':(0xb8,8)}
    reg = obs['observation']['registres']
    require(set(reg) == set(positions) and reg['ECAP'] & 10 == 10, 'QI et IR du témoin')
    base = obs['observation']['aperture'][0]
    pages_cpu.verifier_feuillets(obs,[('lecture',base),('retrait',None)])
    for nom, attendu in [('lecture',[pages_cpu.VA]),('retrait',[])]:
        tables = obs[nom]['tables']
        vus = set()
        def lire(p):
            vus.add(hex(p))
            return ouvrir_table(tables[hex(p)])
        instant = obs[nom]['page']
        require(alias_cpu(instant,base,lire) == attendu and vus == set(tables),'Alias indépendant')
        for pa, mot in instant['mots']:
            require(struct.unpack_from('<Q',lire(pa & ~4095),pa & 4095)[0] == mot,
                    'Divergence entre les deux lectures de la PTE')
    refs = {f'A8 Reservation MMIO {base:x} FlatView Q35 labo | CPU RO UC NX',
            f"A8 DRHD {base:x} v{reg['VER']:x} TES {reg['GSTS']>>31} IRES {(reg['GSTS']>>25)&1}",
            f"A8 CAP {reg['CAP']:016x} ECAP {reg['ECAP']:016x}",
            f"A8 GSTS {reg['GSTS']:08x} FSTS {reg['FSTS']:08x}",
            f"A8 VT-d MGAW {((reg['CAP']>>16)&63)+1} bits SAGAW {(reg['CAP']>>8)&31:#x} SMTS {(reg['ECAP']>>43)&1} FLTS {(reg['ECAP']>>47)&1} SLTS {(reg['ECAP']>>46)&1}",
            f"A8 RTADDR.TTM {(reg['RTADDR']>>10)&3} | QI {(reg['ECAP']>>1)&1}/{(reg['GSTS']>>26)&1} IR {(reg['ECAP']>>3)&1}/{(reg['GSTS']>>25)&1} | domaines inconnus",
            f"A8 Ressources programmees RT {int(bool(reg['RTADDR']&~4095))} IQ {int(bool(reg['IQA']&~4095))} IR {int(bool(reg['IRTA']&~4095))} | propriete inconnue",
            'A8 VERDICT PASSIF OK | arret local | A8 ferme'}
    require(refs <= set(log.splitlines()),'Registres annoncés ou verdict divergents')
    require(h(brut)==obs['trace_sha256'] and 0<obs['debut']<len(brut), 'Trace du témoin')
    lectures = []
    for l in brut[obs['debut']:].splitlines():
        m = re.fullmatch(rb'vtd_reg_read addr (0x[0-9a-f]+) size (0x[0-9a-f]+)',l)
        require(m,'Transaction étrangère au lecteur VT-d')
        lectures.append(tuple(int(v,16) for v in m.groups()))
    attendu = collections.Counter({v:2 for v in positions.values()})
    attendu[positions['GSTS']]=3
    require(collections.Counter(lectures)==attendu, 'Offsets, largeurs ou nombre de lectures invitées')
    require(obs['entree']==obs['terminal'] and set(obs['entree'])=={'interne','media1','temoin_nvme'} and
            all(c['wr_bytes']==0 for c in obs['terminal'].values()),'Compteurs supports du témoin')
    vide=h(bytes(4<<20))
    require(obs['supports']=={'temoin.img':obs['image'],'interne.raw':vide,'nvme.raw':vide},'SHA des témoins')
