# NovaOS et NovaFS — Worktrees et archives, deuxième lot

Le 7 décembre 2026, le chantier Ethernet reste le seul développement actif. Ce lot prolonge le [premier retrait](rapport-assainissement-git-20261207.md) depuis `c0a7fbc20117e726af8a0a48cc4513d5fcb48b20`. Les inventaires nominatifs, chemins personnels, empreintes des paquets privés et instructions de restauration restent dans l’archive privée `assainissement-git-lot2-c0a7fbc2`.

## Références Git

| Indicateur | Avant | Après |
|---|---:|---:|
| Branches locales | 65 | 64 |
| Branches GitHub | 45 | 44 |
| Noms distincts | 66 | 65 |
| Tags de publication | 3 | 3 |
| Worktrees avec le dépôt principal | 41 | 34 |
| HEAD détachés en place | 7 | 5 |
| Chantiers actifs hors main | 1 | 1 |

Seul `codex/assainissement-git` a été retiré des deux côtés. La pointe `a170c3922c4b727e54fac6d082af1d442cbbe4f9` a été restaurée et son ascendance vérifiée dans le chantier et dans le main GitHub `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9`. Les contrôles de protection, demandes d’intégration, publication, worktrees, liens, processus et usages du nom n’ont révélé aucun consommateur actif. Le retrait distant était conditionné à cette pointe. Le main local reste à sa révision initiale.

Les 90 commits non publiés du relevé initial et toutes les pointes des worktrees restent accessibles depuis les références conservées. Le contrôle des objets Git et la comparaison des références couvrent également les tags et les divergences locales. Une équivalence de fichiers ne suffit jamais à autoriser un abandon.

### Décisions réservées à la MOE

Outre main, la branche Ethernet et la publication Pages, 62 noms restent réservés. Le registre privé `ARBITRAGES.md` détaille les deux pointes, l’ascendance et les motifs par nom.

| Chantier | Noms conservés | Dont lignées à commits propres |
|---|---:|---:|
| NovaOS, utilitaires et nsh | 45 | 36 |
| NovaOS, autorité et NovaAuth | 9 | 5 |
| NovaOS, pilotes | 3 | 3 |
| Documentation et jalons du monorepo | 5 | 5 |

Conserver les 49 lignées à commits propres. La clôture historique v0.22.0 est la première proposition d’arbitrage. Sa fusion historique ne change pas l’arbre par rapport à la base commune, mais son commit est propre. Six autres noms restent incertains. Les 55 autres sont réservés à la reprise ou aux bancs, dont neuf lignées également accessibles ailleurs et quatre références intégrées liées aux suspensions d’autorité. Aucune lignée autonome NovaFS à abandonner. Le catalogue transversal touche aussi NovaFS.

## Copies de travail et restauration

Sept retraits par Git sans forçage couvrent awk, la recette cmp détachée, grep, l’intégration de l’autorité, les phases 2 et 3 de NovaAuth et le receveur sort détaché situé sous `tmp/`. Les onze originaux modifiés ou hors suivi concernés ont été mis à l’abri. Les branches de reprise sont conservées. Les listes de changements des arbres restants ont été comparées avec le relevé initial, hors documents du mandat.

Les 33 worktrees secondaires restants sont des exceptions de reprise. Dix-sept ont des liens entrants de bancs suspendus, sept autres portent des portages suspendus, quatre servent à la reprise d’autorité et de NovaAuth R2. Quatre bancs UEFI restent nécessaires, notamment 5N dont la provenance exacte ne peut pas être restituée de façon garantie. Le dernier fournit VirtIO aux recettes Ethernet. Aucun nouveau worktree. Pour réduire cet ensemble, traiter les chemins consommateurs avec leurs responsables et vérifier la reprise avant retrait.

Le contrôle a réutilisé les archives du premier lot, restauré le bundle dans un dépôt nu distinct et ajouté le seul complément Git nécessaire au rapport précédent. Les contrôles de restitution des sept arbres couvrent les commits, index, états Git, fichiers ignorés et non suivis, contenus, liens et métadonnées nécessaires. Les bancs retirés ont été restaurés depuis deux paquets chiffrés dédupliqués. Le second dépend du premier. La clé locale, les sauvegardes précédentes et les compléments de ce lot sont indispensables. Ces répertoires partagent un volume et restent exposés à sa perte.

## Occupation et chemins

| Mesure | Avant | Après |
|---|---:|---:|
| Entrées à la racine de `OS-worktrees/` | 227 | 109 |
| Répertoires réels à cette racine | 203 | 45 |
| Entrées sous `tmp/` | 1 535 | 1 186 |
| `OS-worktrees/` logique, Gio | 402,90 | 129,30 |
| `OS-worktrees/` alloué, Gio | 286,83 | 130,81 |
| Dont `tmp/` alloué, Gio | 117,79 | 87,01 |
| Dépôt principal, Git compris, Gio alloués | 52,09 | 52,09 |
| Dont Git, Gio alloués | 1,326 | 1,325 |
| `OS-archives/`, Gio alloués | 7,32 | 112,54 |
| Disponible sur le volume interne, Gio | 406,16 | 391,77 |

Mesures avant publication du rapport. Un Gio vaut 1 048 576 Kio. Le parcours compte une fois chaque inode et ne suit pas les liens symboliques. La baisse de 156,03 Gio alloués sous `OS-worktrees/` comprend 120,52 Gio déplacés, mesurés avant compression. Les sept worktrees retirés représentaient 5,07 Gio. Les 348 dossiers temporaires retirés après restauration représentaient 25,18 Gio au moment du retrait. Les 71 fichiers compactés séparément occupaient 24,20 Gio au total, dont une partie dans les archives déplacées. Ils comprennent 54 traces et 17 entrées de mesure ou copies de sources. Le stockage compressé dédupliqué occupe environ 212 Mio. Ces chiffres se recouvrent.

Après prise en compte des archives, la baisse nette d’allocation des répertoires de projet est d’environ **50,80 Gio**. Les copies de contrôle du lot ont été retirées et `OS-build/` est vide. Le disponible mesuré par `df -k` sur le volume entier a **diminué de 14,40 Gio** au point de mesure. Aucun gain physique net constaté. Six instantanés locaux Time Machine étaient visibles, dont un pendant les restaurations. Ils peuvent retenir des blocs. Les tailles exclusives, les partages APFS et les autres écritures du volume ne permettent pas d’imputer cette variation à une cause unique.

Les 45 répertoires réels comprennent les 33 worktrees secondaires, dix emplacements privés de reprise ou de clés, un banc SMP et `tmp/`. Une entrée personnelle du Finder reste en place. Dans `tmp/`, les références de scripts et de bancs, la reprise privée, les ressources firmware et les métadonnées réservées concentrent l’occupation. Le registre privé `EXCEPTIONS.md` détaille les conditions de migration et les cas à attribuer. Le maintien de ces chemins empêche encore d’atteindre la cible d’un à trois worktrees secondaires.

Les 175 déplacements vers `OS-archives/historique-worktrees-20261207/` sont des renommages sur le même volume. Soixante-trois liens transitoires maintiennent des chemins de recettes ou de restauration. Les références résolues des liens conservés ont été comparées après transfert. Un ancien banc SMP a retrouvé son emplacement initial après ajout par macOS d’un attribut de provenance sur son répertoire. Cet attribut subsiste. Dix-huit liens déjà rompus y restent à traiter. Les anciens bancs n’ont pas été exécutés.

Pour rejouer les anciens contrôles d’empreintes, restituer au préalable les fichiers compactés et au besoin les chemins réels. Les contrôles incluent les liens physiques et symboliques, les consommateurs de scripts identifiables, les processus et montages visibles, trois configurations UTM et leurs neuf supports, ainsi que les dépendances QCOW2 examinées. Les chemins calculés dynamiquement et l’usage hors des emplacements examinés ne sont pas entièrement observables. Deux témoins de refus de lecture des portages suspendus sont restés en place sans changement de droits.

Les registres privés `ENTREES.md` et `entrees.csv` classent chaque entrée initiale par allocation, avec les vingt premiers répertoires, les usages connus et les dépendances. La dernière modification est un indice lorsque la dernière utilisation est inconnue. `WORKTREES.md`, `TEMPORAIRES.md`, `RESTAURER.md` et les manifestes SHA-256 permettent de retrouver chaque décision et les conditions de reprise. À la reprise de chaque chantier, son responsable doit migrer les chemins de compilation vers `OS-build/`, les preuves vers `OS-archives/` et vérifier les consommateurs avant de lever l’exception. Les nouveaux dépôts de preuves et de compilations sous `OS-worktrees/` sont interdits.

## Périmètre préservé

Le candidat `21e1763b6737c304ae8319915cbab0751604cbe4` reste accessible. L’image archivée `v025-bar0-natif` a été relue avec succès, SHA-256 `ee12de577dee6695681d22dd4ce5b5ce7b8c92b458e323e038aedec84db71e57`. Aucune fusion, modification fonctionnelle, suppression d’instantané ou intervention matérielle. La qualification porte sur Git, les fichiers et les restitutions. Aucun démarrage QEMU ou physique. A8 physique reste fermé.
