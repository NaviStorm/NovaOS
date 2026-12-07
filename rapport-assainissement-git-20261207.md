# NovaOS et NovaFS — Nettoyage Git du 7 décembre 2026

## Périmètre vérifié

Le point de comparaison est le `main` GitHub `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9`. Le chantier Ethernet reste sur `codex/v025-ethernet-physique-integre`. Le candidat `21e1763b6737c304ae8319915cbab0751604cbe4` précède ce rapport. Le contrôle de son image passive de 4 005 560 320 octets donne de nouveau `ee12de577dee6695681d22dd4ce5b5ce7b8c92b458e323e038aedec84db71e57`. Les preuves de qualification sont conservées.

Le relevé porte sur 71 noms de branches, les deux côtés de chaque nom, les tags et tous les worktrees. Les chiffres de clôture précèdent le commit du présent document. Les détails privés restent hors du dépôt.

| Indicateur | Avant | Après |
|---|---:|---:|
| Branches locales | 70 | 65 |
| Branches GitHub | 50 | 45 |
| Noms distincts | 71 | 66 |
| Chantiers actifs hors main | 1 | 1 |
| Noms suspendus ou réservés à la reprise | 54 | 54 |
| Worktrees, dépôt principal compris | 43 | 41 |
| Worktrees de reprise suspendus | 36 | 35 |
| HEAD détachés | 3 | 7 |
| Worktrees avec changements suivis ou fichiers non suivis hors exclusions | 20 | 20 |
| Tags de publication | 3 | 3 |
| Commits locaux absents des branches et tags GitHub initiaux, toujours accessibles | 90 | 90 |

## Retraits effectués

Les cinq noms suivants ont été supprimés localement et sur GitHub. Pour chacun, les SHA concordaient et étaient ancêtres de main et du candidat. Aucun commit propre, protection, demande de fusion ouverte, publication ou dépendance au nom n’a été identifié. Les vérifications ont couvert les règles GitHub, Pages, les relations entre références, les worktrees et les consommateurs des chemins. Chaque suppression GitHub a vérifié l’ancien SHA transmis par le serveur avant envoi d’une seule suppression. La suppression locale a utilisé `git branch -d`.

| Branche | Pointe conservée dans l’historique |
|---|---|
| `codex/diagnostic-uefi-phase5e` | `c8a792f2d9e1cce2f315261fdda88778897f46b9` |
| `codex/diagnostic-uefi-phase5j` | `5890a1194cb758ffbe345023af86a90b7db62c3f` |
| `codex/diagnostic-uefi-phase5m` | `d3d5bd1066c72001c4d11f4c4721569b4c218232` |
| `codex/diagnostic-uefi-phase5n` | `13496decdcd0461616e859b34b85f89eff964a69` |
| `codex/diagnostic-uefi-phase5q` | `22ea086542421a24b78557270e985d33fa032b62` |

Deux worktrees ont été retirés sans forçage après restauration et contrôle des processus, des liens et des supports. L’inventaire des trois VM conservées a été recoupé avec leurs configurations et leurs supports. Sur 65 888 en-têtes de fichiers candidats examinés, les 492 au format QCOW ne déclarent ni base externe ni fichier de données externe.

- Le banc 5Q a été restauré et comparé sur 134 111 entrées. Une reproduction de la recette historique 5T qui utilise son répertoire EDK nécessite de restaurer 5Q au préalable.
- Le worktree suspendu de `readlink` a été restauré et comparé sur 2 593 entrées. Le lien physique externe de son noyau a été conservé, ainsi que la branche et les preuves de reprise.

## Conservation et décisions attendues

La cible d’un à trois chantiers actifs est respectée. Les 66 noms conservés se répartissent ainsi.

- Deux références indispensables, main et le chantier Ethernet.
- 54 noms suspendus ou nécessaires à la reprise, dont quatre références NovaAuth déjà intégrées. Aucun abandon autorisé.
- Neuf autres lignées hors main, dont la publication Pages, des travaux documentaires, des préparations de version et des pilotes.
- Une branche de nettoyage intégrée, `codex/assainissement-git` à `a170c3922c4b727e54fac6d082af1d442cbbe4f9`. La revue automatique a refusé le retrait à cause de son ancien classement actif. Aucun worktree actuel ne l’utilise. La suppression spécifique reste en attente.

Le registre privé soumet 62 noms à revue avant tout abandon éventuel, hors références indispensables, Pages et retrait bloqué. Parmi eux, 49 portent des commits propres. Ce calcul regroupe les pointes locale et distante du même nom, puis retire les commits accessibles par les autres noms, tags et HEAD initialement détachés. Une absence de commit propre ne prouve ni intégration dans main ni abandon. Les écarts locaux de deux portages sont préservés. Le main local, antérieur au main GitHub, reste intact. Seules ses références de suivi ont été actualisées.

Sur 41 worktrees restants, seul le dépôt principal est actif. Les 35 reprises suspendues comprennent des états locaux, des secrets, des dépendances de banc ou des consignes explicites de suspension. Des liens entrants existent encore vers 17 arbres. Le banc VirtIO reste requis. Quatre bancs UEFI demeurent au même chemin et au même SHA, désormais détachés. 5E et 5J fournissent des ressources de banc, 5M conserve des éléments de signature, 5N présente une réserve de restauration.

Sur 5N, macOS a réattribué `com.apple.provenance` sur deux fichiers Finder et un README lors de la création de liens physiques de conservation. Les liens supplémentaires ont été retirés. Les contenus et autres attributs contrôlés concordent. Le paquet conserve les valeurs initiales, y compris l’absence d’attribut. Leur restitution exacte par macOS reste non démontrée. Le worktree reste donc en place.

Les 188 autres entrées de premier niveau de OS-worktrees ne sont pas des worktrees enregistrés. Elles incluent des preuves et des ressources de reprise. Aucun répertoire Git résiduel de premier niveau ni dossier vide à retirer n’y a été identifié. Réexaminer les dépendances lors de la reprise ou de la décision d’abandon de chaque chantier. Le volume historique reste supérieur à la cible de travail courant.

## Sauvegarde et intégrité

Le dossier privé `OS-archives/assainissement-git-21e1763b` contient le registre nominatif, les graphes d’ascendance par pointe, les listes de fichiers, les décisions, les journaux et la procédure de restauration. L’archive locale partage le volume de travail. Sa restauration a été vérifiée indépendamment sur ce volume. Une perte complète du volume reste un risque. Aucun secret ni paquet privé n’est publié.

| Archive privée | SHA-256 |
|---|---|
| `13.tar.gpg` | `807675f13811d34d2709d1e95378a847c58a972aece905678f2edf23da85b6ea` |
| `14.tar.gpg` | `72aea5e721e74c6254d3eaa0231dd551b8b1dacf7df16bdec53d7575bf49696e` |
| `30.tar.gpg` | `428e7e4c84d65e6cbd4d60b9f5893ca7e474b60f17b02a7e6243345315bf3c3f` |
| `personnel.tar.gpg` | `d3db683f05dc1f1e619bd0b497fb8d3de89d2608f21f1eec2d149b3ab6d5a99f` |
| `git-complet.tar` | `14e09d53003e80983a0f6da8a86092250dbc13754bc4b8bc53edbf80f8ec9c75` |
| `novaos.bundle` | `41bb4b89cc5060cb115f307cd81ad0cb00b8b9e08006d9988927d6b3ed1f752d` |

Le tar privé conserve le répertoire Git avant nettoyage, ses journaux, ses objets et ses index. La copie extraite a été comparée à la source. Le bundle a été vérifié et importé dans un dépôt vide sans stockage partagé. Les 222 références restaurées incluent des références de sauvegarde pour les pointes distantes et les HEAD. Les deux dépôts restaurés et la source ont passé `git fsck --full --no-dangling`. Les archives Git sont sous accès privé local. Les paquets personnels et les trois copies de travail complètes sont chiffrés avec la clé de reprise locale.

Le contrôle a couvert les 43 index, les 43 pointes et 1 868 entrées personnelles restaurées. Git peut rafraîchir le cache de stat d’un index lors de la comparaison. Les entrées indexées ont été comparées et les octets initiaux des trois index extraits à nouveau depuis les paquets. Les comparaisons suivantes ont utilisé des index jetables. Les fichiers ignorés des autres arbres demeurent en place. Les références restantes, les trois tags, les listes de changements et les fichiers personnels ont été revérifiés. Toutes les pointes initiales de branches et de worktrees sont encore accessibles. Le contrôle de suppression des métadonnées obsolètes ne signale aucun résidu. Les temporaires de restauration ont été retirés.

## Espace disque

Mesures en Kio par `du -sk` pour les répertoires et par `df -k` pour le volume. Le relevé initial précis du volume précède les sauvegardes. Le relevé final suit le retrait des copies de restauration. Un Gio vaut 1 048 576 Kio. Le dossier Git est inclus dans OS.

| Mesure | Avant (Kio) | Après (Kio) |
|---|---:|---:|
| OS-worktrees | 305 825 316 | 300 767 132 |
| OS/.git | 1 391 276 | 1 390 768 |
| OS | 54 621 744 | 54 621 236 |
| OS-archives | 3 009 692 | 7 670 704 |
| OS-build, fichiers des contrôles | 0 | 0 |
| Disponible sur le volume | 433 251 948 | 426 934 652 |

La baisse allouée de OS-worktrees atteint 4,82 Gio. Le nouveau dossier de sauvegarde, mesuré séparément, occupe environ 4,45 Gio. Les liens physiques comptés une fois par parcours expliquent que les mesures par répertoire ne soient pas strictement additives. Le solde alloué estimé est proche de 0,38 Gio. Aucun gain physique net n’est observable. Le disponible global a diminué de 6,02 Gio pendant l’intervention. Cinq instantanés locaux Time Machine sont présents et peuvent retenir des blocs. Leur contribution et celle des autres écritures ne sont pas quantifiées. Aucun instantané ni réglage de sauvegarde n’a été modifié.

Aucune fusion, réécriture d’historique, compilation, nouvelle image ou exécution de VM. Aucune intervention physique. A8 reste fermé.
