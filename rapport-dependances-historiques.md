# NovaOS et NovaFS — Dépendances historiques des bancs

Le 7 décembre 2026, sur la branche Ethernet à partir de `8b0f4704574f4eaa91f2346ec35269896f435bda`, le retrait de 15 worktrees, de 139 entrées temporaires et de 36 liens de transition libère 37,68 Gio d’allocation dans `OS-worktrees`. Les pointes Git des travaux suspendus restent disponibles. Ce bilan prolonge le [deuxième lot](rapport-assainissement-git-lot2.md).

## Mesures

| Indicateur | Avant | Après |
|---|---:|---:|
| Branches locales | 64 | 64 |
| Branches GitHub | 44 | 44 |
| Chantiers actifs hors main | 1 | 1 |
| Tags de publication | 3 | 3 |
| Worktrees secondaires | 33 | 18 |
| Worktrees avec le dépôt principal | 34 | 19 |
| HEAD détachés en place | 5 | 5 |
| Entrées de premier niveau, liens inclus | 109 | 58 |
| Répertoires réels à ce niveau | 45 | 30 |
| Liens de transition à ce niveau | 63 | 27 |
| Liens symboliques à toutes profondeurs | 2 909 | 578 |
| Entrées directes de tmp | 1 186 | 1 047 |
| OS-worktrees, logique en Gio | 129,30 | 94,00 |
| OS-worktrees, alloué en Gio | 130,81 | 93,12 |
| Dont tmp, logique en Gio | 82,70 | 55,73 |
| Dont tmp, alloué en Gio | 87,01 | 57,77 |
| OS-archives, alloué en Gio | 112,54 | 115,96 |
| Disponible APFS en Gio | 391,07 | 382,23 |

Le parcours sans suivi des liens compte chaque fichier à liens physiques une fois. Le calcul utilise les octets logiques et les blocs alloués de 512 octets, avec 2³⁰ octets par Gio et arrondi après soustraction. Les deux mesures de taille de tmp sont incluses dans celles de son parent. La baisse logique est de 35,30 Gio, dont 26,97 Gio dans tmp. La baisse allouée de tmp atteint 29,23 Gio. Le répertoire privé de cette opération occupe environ 3,43 Gio, dont huit paquets chiffrés totalisant 3 633 178 773 octets.

Après retrait des copies de restitution, `OS-build` est vide. La mesure `df -k` passe de 410 064 624 à 400 796 512 Kio disponibles, soit une baisse nette de 8,84 Gio. Aucun gain physique net n’est observé. Les clones, les six instantanés Time Machine recensés et les autres activités du volume empêchent d’attribuer précisément la variation à une opération. Aucun instantané ni réglage n’a été modifié.

## Retraits et preuves de reprise

Parmi les 17 worktrees référencés, 15 dépendaient de bancs que l’on pouvait restituer ensemble. Les retraits Git sans forçage concernent les arbres de cmp, cut (deux arbres), dd, printf, realpath, sed, seq, sleep, sort, stat, tee, tr, uname et uniq. Les fichiers locaux modifiés ou hors Git retirés de ces arbres ont aussi été conservés séparément et comparés. Aucun portage n’a repris.

Les 139 entrées de tmp comprennent 63 dépendances de ces arbres, 34 caches ou cibles, 30 copies de sources et 12 arbres de modèles QEMU. Les variantes de firmware réservées restent en place. Une référence dans une ancienne liste de nettoyage ne suffit pas à établir un usage. Une recette de reconstruction encore incertaine a, par exemple, fait conserver le cache de diff.

Les contrôles ont porté sur les scripts et configurations lisibles du projet, les liens, les montages et processus observables, les modifications, l’index, les ignorés et les preuves. Les huit différences réutilisent les objets des premiers lots et les contenus identiques. La restauration privée a vérifié 1 061 461 entrées dans les ensembles retirés, administration Git incluse. Les comparaisons couvrent les contenus, modes, identités locales, liens et attributs nécessaires. Les journaux conservent aussi les écarts initiaux de mode des liens corrigés dans la restitution. Les 63 liens de transition ont été recréés et comparés sur un emplacement distinct. Les cibles archivées des 36 liens retirés restent intactes. Les 507 liens entrants encore présents dans le périmètre contrôlé ont gardé leur résolution.

Les sauvegardes, la clé existante et les deux lots antérieurs doivent rester disponibles ensemble. Les différences ont été relues sur le volume de travail. Sa perte complète reste un risque. Les chemins calculés par des consommateurs externes non recensés ne sont pas vérifiables par cette inspection. Pour une ancienne recette, restaurer ses dépendances et les seuls noms nécessaires avant le rejeu. Ne jamais lancer Git via les pointeurs absolus d’une copie de contrôle.

Le dossier privé `dependances-historiques-8b0f4704` contient le guide `RESTAURER.md`, le registre des consommateurs, le détail des temporaires, les arbitrages par branche, les journaux de retrait et les empreintes. Le lanceur de reprise sélective a également été vérifié sur un cache. Les copies temporaires de contrôle ont été retirées.

## Chemins du banc hôte

Dans la disposition du projet, garder `NOVAOS_TMPDIR` sur `OS-worktrees/tmp` pour les recettes Ethernet v1 concernées. Son parent identifie le verrou exclusif partagé. Créer les nouvelles sorties de construction sous `OS-build`. Le [résolveur du banc](novaOS/tests/ethernet_v1/chemins_banc.py) y place les temporaires migrés et retrouve les témoins sous `OS-archives/historique-worktrees-20261207`. Le bilan 3D retrouve le lecteur NovaFS dans le worktree VirtIO même après résolution du lien vers les preuves. L’observateur hôte NOVALOGS lit directement le firmware et le module de référence 6C dans les archives.

Les anciennes recettes qui vérifient leurs chemins ou leurs empreintes restent figées. Pour les copies historiques de la recette 3D, rétablir les deux noms de transition 3B et 3C si nécessaire. Pour l’ancien observateur, rétablir celui de 6C. Le guide privé décrit la remise en place sans écrasement. Les 27 liens conservés desservent les recettes Ethernet historiques (4), la reprise de l’autorité ou de NovaAuth (22) et une dépendance de grep (1).

La syntaxe des scripts modifiés, les expressions de verrouillage, les chemins réels des témoins et les deux empreintes 6C ont été contrôlés. Les trois tests de chemins passent avec `python3 -B novaOS/tests/ethernet_v1/test_chemins_banc.py -v`. Aucun binaire invité modifié, aucune compilation, aucun démarrage QEMU ou physique. Le fonctionnement complet des recettes migrées reste à confirmer lors de leur prochain usage autorisé.

## Exceptions et décisions

Les 18 arbres secondaires maintiennent des états suspendus ou des bancs indispensables. Aucun développement parallèle actif ne justifie à lui seul ce nombre.

| Arbres | Motif et condition de retrait |
|---|---|
| basename, date | Deux dépendances restaurées présentent un écart de provenance macOS. Conserver les originaux jusqu’à restitution exacte. |
| base64, expand, fold, join, od, paste, unexpand | Portages suspendus. Revoir les états locaux et dépendances lors de leur reprise autorisée. |
| Quatre arbres de l’autorité et de NovaAuth | Protéger les états privés et les reprises R2. Réexaminer avec le titulaire du chantier. |
| Diagnostics UEFI 5E, 5J, 5M et 5N | Bancs historiques et provenance à préserver, notamment les attributs de 5N. |
| VirtIO-net | Témoin et lecteur encore utilisés. Retrait conditionné à leur migration vérifiée. |

Au premier niveau restent aussi tmp, onze répertoires de ressources privées ou historiques et une entrée du Finder. Environ 43,49 Gio de tmp correspondent aux noms associés à R2, NovaAuth, l’autorité, l’administration ou la récupération. Cette estimation par nom sert à prioriser la revue avec le responsable de la reprise. Elle ne prouve aucun usage actuel. Conserver également les ressources firmware, bancs et fichiers dont l’indépendance ou la restitution reste incertaine.

Les 65 noms Git distincts comprennent main, le chantier Ethernet et la publication Pages. Les quatre branches déjà intégrées de NovaAuth restent suspendues. Neuf autres lignées restent accessibles par ascendance depuis d’autres références, avec des noms ou des reprises à préserver. Aucun retrait de branche dans ce lot.

Les 49 lignées à commits propres totalisent 262 commits identifiés dans le registre privé. Les 38 lignées de reprise préservent les travaux ou preuves utiles aux prochaines versions. Leur intégration intégrale reste à décider. Cinq lignées documentaires demandent une décision de conservation des jalons et cinq lignées d’autorité demandent un arbitrage de sécurité. Seule la clôture historique 0.22.0 est proposée à l’examen pour abandon, sous réserve de décision explicite sur son histoire. Aucune équivalence de contenu ne vaut conservation de l’ascendance.

## Intégrité

Le contrôle `git fsck --full --no-dangling` a réussi. La simulation de purge des métadonnées de worktrees ne signale aucun retrait. Les 90 commits locaux du relevé initial restent accessibles. Les 18 états locaux secondaires conservés concordent avec les inventaires précédents. Les modifications personnelles du dépôt principal sont exclues du commit. Le main local demeure inchangé, ainsi que le main GitHub `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9`.

Le candidat `21e1763b6737c304ae8319915cbab0751604cbe4` reste accessible. La relecture de l’image `v025-bar0-natif` confirme `ee12de577dee6695681d22dd4ce5b5ce7b8c92b458e323e038aedec84db71e57`. Aucune fusion. A8 physique reste fermé.
