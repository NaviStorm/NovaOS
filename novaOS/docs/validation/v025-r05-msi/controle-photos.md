# Contrôle des 51 QR · Checking all 51 symbols

[FR](physique.md) · [EN](physical.md) · [Empreintes par page / Per-page digests](empreintes-qr.json)

| Planche / Sheet | Encodage / Encoding | Pages complètes / Complete pages | Octets transportés hors en-têtes / Payload bytes | Octets reconstruits / Recovered bytes |
|---|---|---:|---:|---:|
| IMG_5723 | Zstd | 3/3 | 3 646 | 15 225 |
| IMG_5724 | Brut / Raw | 20/20 | 15 225 | 15 225 |
| IMG_5726 | Zstd | 3/3 | 4 494 | 19 424 |
| IMG_5727 | Brut / Raw | 25/25 | 19 424 | 19 424 |

SHA-256 des deux reconstructions indépendantes par machine / SHA-256 of both independent reconstructions per machine

- MSI `51852d0969e4bc7638b5bfef829b0efea2ca77e36d55fadb69b5447a48605ba7`
- Dynabook `52a257efaa4d2d2f01caa119df223ada261858c8585bbb3dbe38238eee3b0d7f`

Chaque paire concorde octet par octet. Les SHA par case portent sur la trame NVP2 binaire entière, en-tête inclus. Le lecteur vérifie index, cohérence, bornes, décompression, SHA embarqué et structure. Les six HEIC, leurs empreintes, les pages et les deux rapports restent dans l’archive privée `OS-archives/v025-r05-physique/`. Les photos STANDARD 5722 et 5725 se lisent visuellement. Les empreintes vérifient le contenu. L’association à chaque démarrage repose sur les relevés de la MOA.

Each pair matches byte for byte. Per-symbol hashes cover the whole binary NVP2 frame including its header. The reader checks indices, consistency, bounds, decompression, embedded digest and record structure. The private archive above holds all six HEICs, their hashes, frames and reports. Inspect STANDARD photos 5722 and 5725 visually. Hashes check content. The owner supplied boot attribution.

Le rapport Dynabook concorde également par comparaison binaire avec IMG_5719. Les données PCI encodées sont stables malgré le changement de noyau. Sur MSI, le préfixe EFI est identique octet par octet à celui d’IMG_5712. L’annexe native passe de v2 à v3, de 996 à 4 999 retraits et inclut désormais les deux lectures isolées. La différence entre campagnes est attendue. [Historique](releves.txt)

The Dynabook report also matches IMG_5719 byte for byte. Encoded PCI data stayed stable across kernels. The MSI EFI prefix matches IMG_5712 byte for byte. The native appendix moves from v2 to v3, records 4,999 withdrawals instead of 996 and now includes both isolated reads. This accounts for the cross-campaign change.

## Relecture locale / Local replay

Depuis la racine, fournir le dossier privé via PHOTOS. Utiliser macOS, Swift/Vision, ImageMagick, Python et libzstd. Les centres sont mesurés sur des aperçus de largeur 650 puis reportés sur les originaux 4032 × 3024. Le redressement spécifique à la case 23 d’IMG_5720 était sélectionné par le seul nombre de cases. Le lecteur documentaire le réserve désormais à cette ancienne photo. IMG_5727 possède aussi 25 cases avec une autre perspective.

From the repository root set PHOTOS to the private directory. Use macOS, Swift/Vision, ImageMagick, Python and libzstd. Centers measured on 650-wide previews map back to the 4032 × 3024 originals. The historical correction for tile 23 of IMG_5720 previously depended on sheet size alone. The replay tool now applies it only to that photograph. IMG_5727 also has 25 tiles with different perspective.

```sh
set -eu
umask 077
d=novaOS/docs/validation/v025-r05-msi
p=../OS-build
test "$(df -k "$p" | tail -1 | awk '{print $4}')" -gt 33554432
tmp=$(mktemp -d "$p/r05-photos.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
xcrun swiftc -O -module-cache-path "$tmp/modules" novaOS/boot/collecte-pci/lire-qr.swift -o "$tmp/lecteur"
python3 -B - "$d" "${PHOTOS:?}" "$tmp/lecteur" <<'PY'
import hashlib, json, sys, tempfile
from pathlib import Path

dossier, originaux, lecteur = map(Path, sys.argv[1:])
sys.path.insert(0, str(dossier))
from photos import planche
from relire import assembler, decoder, page

geometries = {
    5723: (3, 129, 230, 193, 192, 1, 0),
    5724: (20, 87.5, 149, 71.3, 71, .47, 0),
    5726: (3, 136, 201, 199, 197, -4, 0),
    5727: (25, 72, 98, 76.9, 77.5, -.2, -.1),
}
attendus = json.loads((dossier / 'empreintes-qr.json').read_text())
if [r['photo'] for r in attendus] != list(geometries):
    raise ValueError('Index incomplet')
rapports = {}
for attendu in attendus:
    n = attendu['photo']
    with tempfile.TemporaryDirectory(dir=lecteur.parent) as tmp:
        codes = list(planche(originaux / f'IMG_{n}.HEIC', lecteur,
                             Path(tmp), *geometries[n]))
    trames = [page(c) for c in codes]
    version, sha, total, codec, pas, taille, brut = trames[0][0]
    if version != 2 or [t[1] for t in trames] != list(range(total)):
        raise ValueError(n)
    contenu = assembler(codes)
    rapport = decoder(contenu)
    mesures = dict(photo=n, codec=codec, pages=total, transport=taille,
                   octets=len(contenu), sha256=rapport['sha256'],
                   sha256_efi=rapport['sha256_efi'],
                   sha256_pages=[hashlib.sha256(bytes.fromhex(c[5:])).hexdigest()
                                 for c in codes])
    if mesures != attendu or rapport['budget_epuise']:
        raise ValueError(n)
    rapports[n] = contenu
    for r in rapport['enregistrements']:
        if r['type'] == 'unite_native':
            print(r['base'], {k: hex(v) for k,v in r['lecture_passive'].items()})
        if r['type'] == 'bilan_natif':
            print(n, total, rapport['sha256'], r['fonctions'], r['retraits'],
                  r['retrait_incertain'], r['veto'])
for a, b in [(5723, 5724), (5726, 5727)]:
    if rapports[a] != rapports[b]:
        raise ValueError((a, b))
print('51/51 OK')
PY
```
