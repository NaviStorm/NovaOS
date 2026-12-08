# Catalogue et registre · Catalogue and registry

[FR](README.md) · [EN](README.en.md) · [Rejeu / Replay](offline.md)

## Diagnostic et portée

À la [base B](https://github.com/NaviStorm/NovaOS/tree/accf28479ba381577ac6ab9e572b28e95fdbc26c), le tri des fiches cherchait toute édition NovaOS dans les quatre instantanés Git. Le [premier ajout UDP](https://github.com/NaviStorm/NovaOS/commit/8e9377945125e0718e36e6c7e00efd135fb5b013) a étendu les observations sans étendre ce tri. `ValueError` interrompait le parcours. La correction suit les instantanés puis l’ordre historique des éditions de laboratoire, UDP, TCP, configuration et automatique. Une édition inconnue reste une erreur. Les tris secondaires et les autres fournisseurs restent inchangés.

Le premier rendu corrigé révèle une seconde erreur. Le test exigeait une fiche pour toute correspondance, alors que 130 observations désignent 44 lignes du registre sans fiche historique. L’interface affichait leur nom sans lien. Chaque renvoi conserve `native_ids`. Seul un identifiant explicitement recensé dans [les lignes épinglées](../../novaOS/scripts/inventaire_externe/reference_registry.csv) peut viser le registre pour ces éditions. Le préfixe de présentation `nova.` est retiré pour retrouver l’identifiant réel. Le numéro et le SHA-256 portent sur la ligne de B, fin de ligne incluse. Les 44 lignes sont identiques dans le registre courant. Les remplacements et les autres renvois internes exigent toujours une fiche. La révision consultée ne date aucune disponibilité antérieure.

Les seuls ajouts sont 35, 51, 30 et 14 observations distinctes. Les fiches passent de 9 257 à 9 387 identifiants, de 22 379 à 22 509 observations et de 479 à 609 entrées natives par manuel. La recherche complète passe de 1 521 083 à 1 521 213 identifiants et de 4 737 688 à 4 737 818 observations. Le découpage par blocs de 6 000 et les indices de profils expliquent la diffusion du changement. Le [comparateur](compare_reference.py) décode les profils et les segments avant de comparer les anciennes entrées dans l’ordre. Les 256 fichiers de détails externes restent identiques. Les libellés, le lecteur commun et les deux manuels distinguent les deux destinations.

Le [reclassement GPU](../../novaOS/docs/api-publiques/gpu-devices.fr.md) ne change que quatre champs de la ligne 123 sur 257 lignes. Les comptes passent de 39 à 38 partiels et de 131 à 132 propositions. La fiche historique conserve son évaluation. Les [preuves 09B](https://github.com/NaviStorm/NovaOS/tree/86942c20123ca37da584fd06e4e4466c6173f367/components/raccordement/novakeystore) et [09C](https://github.com/NaviStorm/NovaOS/tree/accf28479ba381577ac6ab9e572b28e95fdbc26c/components/raccordement/novakeystore/retrait) gardent leur échec historique. Leur comparateur exige cet échec à sa révision. La vérification locale ne publie rien sur Pages et ne teste pas la disponibilité des liens externes.

## Diagnosis and scope

At B the card sorter looked up every native edition in the four Git snapshots. The first UDP observations introduced another edition and triggered a `ValueError`. The sorter now appends the laboratory editions in historical order (UDP, TCP, configuration, automatic), preserving secondary keys and other providers. Unknown editions still fail.

The first corrected render exposed a second issue. A test required a historical card for every mapping, while the interface silently displayed text for missing cards. The 130 observations map to 44 registry rows without historical cards. Each mapping retains `native_ids`. Only explicitly pinned native targets in the laboratory editions may link to the public registry at B. Remove the presentation prefix `nova.` to obtain the registry identifier. Each pin checks the physical line number and SHA-256 including the line ending. All 44 rows match the current registry. Replacements and internal mappings still require cards. A registry link makes no claim about availability at the time of the observation.

The four editions add 35, 51, 30 and 14 distinct observations. Card counts rise from 9,257 to 9,387 identifiers and from 22,379 to 22,509 observations. Each manual grows from 479 to 609 native entries. Combined search grows from 1,521,083 to 1,521,213 identifiers and from 4,737,688 to 4,737,818 observations. Blocks of 6,000 entries and profile indices spread the change across search files. The comparator expands profiles and checks the retained sequence. All 256 external detail files remain byte-identical. Shared labels, the reader and both manuals distinguish registry references from internal cards.

The [GPU correction](../../novaOS/docs/api-publiques/gpu-devices.en.md) affects four fields in row 123 alone. Of 257 rows, partial assessments fall from 39 to 38 and proposals rise from 131 to 132. The historical card keeps its assessment. The original 09B and 09C checks above retain their historical failure. Run their failure comparator only at its recorded revision. Local verification neither deploys Pages nor checks external website availability.

## Comparaison · Comparison

`BASE` désigne une restitution de B avec ses documents et CSV. `FINAL` désigne la révision examinée. Both roots must contain the registry and catalogue sources alongside the reference directory.

```sh
p=novaOS/docs/api-publiques/reference
python3 -B "$FINAL/components/consolidation/compare_reference.py" "$BASE/$p" "$FINAL/$p"
```

[Inventaire des rendus, tailles et SHA-256 / Rendered files, sizes and SHA-256](views.tsv)

| Famille / Family | Fichiers / Files | Octets B / Bytes at B | Octets modifiés / New bytes |
|---|---:|---:|---:|
| cards | 100 | 8450504 | 8602324 |
| catalogue.en.html | 1 | 2346 | 2346 |
| catalogue.fr.html | 1 | 2457 | 2457 |
| couverture.en.html | 1 | 1180065 | 1180065 |
| couverture.fr.html | 1 | 1180482 | 1180482 |
| data/index.js | 1 | 696105 | 708028 |
| data/ui.en.js | 1 | 4179 | 4333 |
| data/ui.fr.js | 1 | 4629 | 4793 |
| index.en.html | 1 | 2346 | 2346 |
| index.html | 1 | 2457 | 2457 |
| integral/meta.js | 1 | 1491352 | 1498056 |
| interface.js | 1 | 5630 | 6158 |
| manuel.en.md | 1 | 1894680 | 2204857 |
| manuel.fr.md | 1 | 2109113 | 2445924 |
| search | 254 | 59656544 | 59658396 |
| Total | 367 | 76682889 | 77503022 |
