# Relecture des originaux · Original verification

Les six HEIC, quatre séquences de pages, binaires et JSON complets restent dans l’archive privée. Le [manifeste public](preuves-physiques.json) exclut les photos et leurs métadonnées. Chaque empreinte de page couvre la trame binaire complète NVP2. Les coordonnées sont celles des photos de 4 032 pixels, exprimées sur la grille du lecteur historique. Lire visuellement les deux pages STANDARD et les pieds des quatre planches. Depuis la racine, avec les originaux autorisés, macOS, Swift, ImageMagick et les dépendances habituelles du lecteur, exécuter sans désactiver les assertions Python.

The private archive retains all six HEIC files and four sets of pages, binaries and full JSON reports. The [public manifest](preuves-physiques.json) omits photos and metadata. Page hashes cover complete NVP2 binary frames. Coordinates refer to the existing reader grid for these 4,032-pixel originals. Inspect both STANDARD screens and all four footers visually. Run from the repository root with authorized originals, macOS, Swift, ImageMagick and the usual reader dependencies. Keep Python assertions enabled.

```sh
set -eu
umask 077
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1
D=novaOS/docs/validation/v025-r05-msi
L=novaOS/docs/validation/v025-remise-ethernet
A=../OS-archives/v025-remise-ethernet/physique
test "$(df -k ../OS-build | awk 'END{print $4}')" -gt 33554432
B=$(mktemp -d ../OS-build/relecture.XXXXXXXX)
trap 'rm -rf -- "$B"' EXIT
xcrun swiftc -O -module-cache-path "$B/modules" novaOS/boot/collecte-pci/lire-qr.swift -o "$B/lire"
python3 - "$D" "$A" "$B" >"$B/resultat" <<'PY'
import hashlib,json,sys,tempfile
from pathlib import Path
d,a,b=map(Path,sys.argv[1:4])
sys.path.insert(0,str(d))
from photos import planche
from relire import assembler,decoder,page
def sha(x):return hashlib.sha256(x).hexdigest()
geom={5729:(3,154,220,175,175,1.4,0),5730:(21,105,146,68,68,-.1,0),5732:(3,161,182,193,192,2,0),5734:(26,80,130,70,69,.8,.4)}
out=dict(heic={p.name:sha(p.read_bytes()) for p in
    [a/f'IMG_{i}.HEIC' for i in (5728,5729,5730,5731,5732,5734)]},qr={},machines={})
raw={}
for n,g in geom.items():
    with tempfile.TemporaryDirectory(dir=b) as t:
        codes=list(planche(a/f'IMG_{n}.HEIC',b/'lire',Path(t),*g))
    frames=list(map(page,codes))
    v,h,total,codec,pas,size,length=frames[0][0]
    assert v==2 and total==g[0] and [f[1] for f in frames]==list(range(total))
    assert codec==int(n in (5729,5732))
    x=raw[n]=assembler(codes)
    doc=decoder(x)
    assert not doc['budget_epuise'] and len(x)==length and sha(x)==h.hex()==doc['sha256']
    out['qr'][n]=dict(codec=codec,transport=size,octets=length,sha256=sha(x),
        sha256_efi=doc['sha256_efi'],pages=[sha(bytes.fromhex(c[5:])) for c in codes])
for nom,i,j,count,units,withdraw,addr in [('MSI',5729,5730,16,2,4999,'0000:03:00.0'),
                                           ('Dynabook',5732,5734,21,4,8860,'0000:00:1f.6')]:
    assert raw[i]==raw[j]
    rows=decoder(raw[i])['enregistrements']
    select=lambda t:[r for r in rows if r['type']==t]
    bilan,=select('bilan_natif')
    nic,=select('remise_ethernet')
    assert nic['bdf']==addr and nic['activation_autorisee'] is False
    assert bilan['fonctions']==len(select('fonction_native'))==count
    assert bilan['retraits']==withdraw and not bilan['retrait_incertain']
    regs={r['base']:{k:hex(v) for k,v in r['lecture_passive'].items()} for r in select('unite_native')}
    assert len(regs)==units==bilan['unites']
    bar,=[r['champs'] for r in select('descripteur') if r['contexte'].get('bdf')==addr
          and r['contexte'].get('index_bar')==0]
    root,=[r['champs'] for r in select('descripteur') if r['contexte']['protocole']=='racine'
           and r['champs'].get('espace')==0 and r['champs']['minimum']<=bar['minimum']
           and r['champs']['maximum']>=bar['maximum']]
    assert all(t['translation_brute']==0 and t['minimum']+t['longueur']==t['maximum']+1
               for t in (root,bar))
    if nom=='Dynabook':
        assert (root['minimum'],root['longueur'],bar['minimum'],bar['longueur'])==(0x6a000000,0x1a420000,0x84400000,0x20000)
        assert 'PI 6a000000+1a420000 type 3 titulaire 1 attr 1 caps c300000000026001' in nic['diagnostic']
    out['machines'][nom]=dict(pci=count,retraits=withdraw,incertain=False,activation=False,
        drhd=regs,diagnostic=nic['diagnostic'],fenetre=root,bar0=bar)
print(json.dumps(out,indent=2,ensure_ascii=False,sort_keys=True))
PY
cmp "$B/resultat" "$L/preuves-physiques.json"
```
