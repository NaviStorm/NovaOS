# Assainissement des worktrees et des compilations du 3 décembre 2026

Le point accepté du premier audit, `3b9b3c2a914476ff5e119f0aa54152074e39ffb2`, a été intégré par avance rapide dans `main` et relu sur GitHub. Cette seconde intervention utilise la même branche. [Premier audit Git](rapport-assainissement-git.md)

## Résultat

| Indicateur | Avant | Après |
|---|---:|---:|
| Branches locales | 72 | 69 |
| Branches GitHub | 52 | 49 |
| Branches de chantier actives hors main | 1 | 1 |
| Branches suspendues ou réservées à la reprise, noms distincts | 54 | 54 |
| Worktrees, dépôt principal compris | 57 | 43 |
| Worktrees actifs, dépôt principal compris | 1 | 1 |
| Worktrees secondaires actifs | 0 | 0 |
| Worktrees de chantiers suspendus | 47 | 36 |
| Worktrees UEFI terminés | 8 | 5 |
| Worktree au statut indéterminé | 1 | 1 |
| HEAD détachés dans un worktree | 7 | 3 |
| Worktrees avec modifications suivies ou non suivies | 20 | 20 |
| Anciens commits non publiés dont l’accessibilité a été contrôlée | 90 | 90 |
| Espace disponible interne selon `df -k`, Gio | 427,88 | 425,52 |

## Stockage

Tailles en Gio. Les blocs alloués sont comptés une fois par inode dans chaque racine. Un répertoire enfant est compris dans sa racine.

| Répertoire | Avant logique | Après logique | Avant alloué | Après alloué |
|---|---:|---:|---:|---:|
| `OS/` | 134,13 | 130,93 | 55,25 | 52,03 |
| `OS/.git/` | 1,29 | 1,29 | 1,30 | 1,30 |
| `OS-worktrees/` | 498,36 | 408,57 | 302,76 | 291,66 |
| `OS-build/` | 0,00 | 0,00 | 0,00 | 0,00 |
| `OS-archives/` | 69,32 | 69,34 | 2,36 | 2,37 |

L’occupation allouée cumulée de `OS/` et `OS-worktrees/` a diminué de **14,32 Gio**. Le volume APFS partage ses blocs entre clones et instantanés. Entre les deux relevés, l’espace effectivement disponible a diminué de **2,35 Gio**, tous utilisateurs du volume confondus. Dix-huit instantanés Time Machine étaient présents au relevé final. La quantité de blocs physiques libérés par ces seuls retraits demeure indéterminée. Le registre privé conserve les deux mesures et l’inventaire des instantanés.

La mesure initiale des archives exclut le dossier de preuves créé au début de cette intervention. Une fixture temporaire inaccessible au premier parcours avait disparu au second et ne figure dans aucun journal de suppression de ce mandat. Les mesures de racines précèdent le petit commit documentaire. Le SSD contient **21,96 Gio** d’archives NovaOS sur le budget de 100 Gio. Les quatorze paquets et leur kit vérifié y ont ajouté **2,60 Gio alloués**.

## Retraits et restauration

- Quatorze worktrees ont été retirés par `git worktree remove` après restauration de contrôle dans un répertoire indépendant. Onze paquets chiffrés contiennent l’arbre et son administration Git. Trois autres conservent l’administration et les métadonnées de worktrees NovaAuth propres dont les fichiers suivis ont été reconstruits à partir de l’index. Leurs branches de reprise sont conservées.
- Chaque reçu enregistre le commit, le SHA-256 chiffré, l’empreinte de l’index et le manifeste. La vérification a porté sur les octets, les liens, les modes, les propriétaires, les attributs, les indicateurs de fichiers, les horodatages des fichiers ordinaires et l’état Git restauré. Les quatorze pointes ont également été retrouvées dans le bundle chiffré déjà présent sur le SSD. Le kit de reprise a été déchiffré et ses 40 pièces comparées. Le guide a été exercé pour les deux formats, puis de bout en bout avec le bundle du SSD.
- Les 7 304 intermédiaires Cargo retirés représentaient 3,27 Gio aux derniers liens. Le contrôle a identifié les exécutables de scripts de compilation, métadonnées Rust et fichiers de dépendances dans des sorties Cargo historiques. Le journal conserve les noms, tailles et empreintes.
- Dans onze extractions temporaires de QEMU, 66 sous-arbres de sources de firmwares annexes représentaient 2,86 Gio. Chaque arborescence a été rapprochée intégralement de son archive amont identifiée par SHA-256. L’examen a couvert les liens entrants, processus et recettes du banc. Les émulateurs et firmwares utilisés par les VM sont conservés.
- Les trois branches ci-dessous étaient entièrement accessibles depuis `main`. Les contrôles ont vérifié leurs pointes locales, distantes et restaurées, les worktrees libérés, les protections GitHub, les règles et les pull requests. Le retrait distant a été conditionné aux trois SHA dans une même transaction. Les références locales ont ensuite été actualisées.

| Branche retirée localement et sur GitHub | SHA conservé dans main |
|---|---|
| `codex/diagnostic-uefi-phase5o` | `a69f2a781a411fe8309a62591bf3a249a3c20f06` |
| `codex/diagnostic-uefi-phase5p` | `12411d98d8c309c2331d6df1301bbd10ccaead95` |
| `codex/diagnostic-uefi-phase5r` | `27e5a9fcf8ee6906e604d9314c562d4d7f053903` |

## Éléments conservés

Les 42 worktrees secondaires restants comprennent 36 travaux suspendus, cinq phases UEFI terminées et le banc VirtIO-net dont le statut de clôture reste indéterminé. Les relevés documentent, pour chaque chemin, l’index, les modifications, les fichiers hors Git, les commits propres, les processus observables et les consommateurs. Les 42 worktrees secondaires conservés ont été comparés à leur état initial. Les quatre HEAD détachés archivés et les trois encore présents restent tous accessibles depuis des références nommées.

Les bancs consomment des ressources de 5E et 5J. Les phases 5M et 5Q conservent des ressources d’autorité et de reprise. En 5N, trois fichiers de métadonnées du Finder présentaient un écart d’attributs après extraction. Le chantier `readlink` présentait un écart de nombre de liens physiques sur son noyau AArch64 restauré. Ces deux copies de travail sont conservées. Les autres motifs détaillés comprennent des changements locaux, des ressources sensibles et des chemins utilisés par des bancs suspendus.

Le répertoire de compilation courant `OS-build/` représente zéro bloc alloué à ses fichiers. Les anciens `OS/novaOS/build/` et `OS-worktrees/tmp/` représentent encore **46,05** et **117,79 Gio**. Ils mêlent entrées de reprise, binaires qualifiés, images et résidus. La cible de moins de 30 Gio de travail courant reste à démontrer. Les conditions de retrait par élément figurent dans le registre privé. Les trois VM UTM et leurs supports ont été conservés.

Le rapport public emploie des comptes agrégés pour les chantiers privés. L’inventaire nominatif des 57 worktrees, la liste des 14 archives, les journaux des suppressions, les preuves de restitution et le guide de reprise sont disponibles dans l’archive privée du mandat. Le contrôle d’intégrité Git complet a abouti. Les quatre éléments personnels du dépôt principal ont été vérifiés par empreinte ou cible de lien. Seules les règles de travail et ce rapport sont soumis à la MOE.
