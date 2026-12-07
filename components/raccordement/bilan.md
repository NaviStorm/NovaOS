# NovaOS v0.25.0 · Qualification du raccordement NovaCoreUtils

8 décembre 2026 · [Procédure](README.md) · [English](README.en.md) · [Empreintes et liste des fichiers retirés](evidence.json)

## Périmètre

Départ du [main historique](https://github.com/NaviStorm/NovaOS/tree/e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9). La branche de revue isole le raccordement (`365bf8b0`), le seul diff Makefile autorisé (`713e8710`), le retrait après comparaison (`009dfeba`) et la documentation. Aucune fusion. Les historiques Git restent disponibles.

| Emplacement avant | Après raccordement |
|---|---|
| `OS/components/coreutils/` | 23 fichiers retirés. Arbre identique dans [NovaCoreUtils](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/543aeb997dc2edca011e4ed5123c615a3c9eeb27/components/coreutils). |
| `OS/components/cut/` | 11 fichiers retirés. [Adaptation de laboratoire](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/d6f459e64b48bb3dfc6ef068b39308d23c481cfc/components/cut) reconstruite uniquement sur demande. |
| `OS/components/{libraries,exec-client,shell,vi}` | Conservés avec les manifestes Cargo, l’ABI et les bibliothèques nécessaires hors utilitaires. |
| `OS/livraison-cut-0240/lab/sonde.rs` | Témoin historique conservé. Ses chemins relatifs exigent l’option `--with-cut` dans l’assemblage. |
| `OS-Foundation/repos/NovaCoreUtils/` | Source de référence. Aucun changement de ses branches pendant ce lot. |
| `OS-build/NovaCoreUtils/` | Assemblages jetables et restes de laboratoire identifiés. Aucun second checkout du SDK. |
| `OS-worktrees/`, `OS-archives/` | Arbres suspendus préservés. Inventaires privés, correspondances et restitution dans les archives. |

Les treize commandes ordinaires sont pwd, ls, cat, head, mkdir, rm, rmdir, cp, mv, touch, more, wc et tail. La sonde reste un outil de test. Les 34 portages supplémentaires restent séparés avec leurs différents états. [Provenance diffusable](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/543aeb997dc2edca011e4ed5123c615a3c9eeb27/provenance). Aucun changement de droit, de signature ou de lancement. OD et CUT restent hors du catalogue ordinaire. Le gel du lot partagé est maintenu.

## Contrôles nouveaux

1. Comparaison des arbres Git, des 34 blobs et des références distantes. Vérification de leur présence dans les objets restaurables. Export hors ligne par commit depuis le dépôt privé.
2. Cinq tests de raccordement en 1,978 s pour le passage final. Ils couvrent notamment l’absence de source, les objets incorrects, le fichier modifié, supplémentaire ou remplacé par un lien et le refus d’écrasement. Au premier passage, le sous-parseur Python masquait la fonction de contrôle. Son renommage et le test du message de refus corrigent et couvrent ce défaut.
3. Sous `make -j8`, trois entrées et cinq situations chacune. Le témoin intercepte Rustup et Cargo. Seul le cas conforme atteint la commande de compilation. La recette dépend du contrôle comme prérequis Make. Le contrôle ABI peut tourner en parallèle. Les deux compilations réelles par architecture passent également par cette porte.
4. Avant retrait, assemblage standard sans CUT en 36,229 s. Après retrait, nouvel assemblage avec les sources facultatives de CUT en 34,539 s. Les deux tentatives de réutiliser une destination existante ont été refusées. CUT n’est pas incorporé au noyau. Les durées couvrent préparation et construction, hors inventaire, vérification des sauvegardes et mise en place du banc.

| Cible | Compilation avant / après | SHA-256 du noyau dans les trois états |
|---|---:|---|
| AArch64 | 16,424 / 15,691 s | `8a5a67e980ee30b44b7d99177f391aa9a2b4c4554598d73f8e96c6ed64ec1cd1` |
| x86_64 | 16,036 / 16,002 s | `3c0bed8ba7e94609a72551f0d6ae265e96b01b0088e97510ab3c03cbc755001e` |

Chaque série retrouve les 42 empreintes par architecture du témoin conservé, dont les 17 ELF, le catalogue, les charges embarquées et le noyau. La comparaison a réutilisé le même chemin de construction, après mise à l’écart réversible du témoin et vérification de son rétablissement. Une autre machine peut fournir son propre chemin. L’identité binaire entre chemins ou chaînes arbitraires reste non garantie.

Le générateur ABI en mode contrôle a réussi. Les 48 sélecteurs et leurs contrats, tout `novaOS/abi`, tout `novaOS/kernel` dont `build.rs`, ainsi que les dépendances fonctionnelles sont inchangés. Aucun nouvel exercice exhaustif des appels. Le diff documentaire suivant ne change aucun de ces intrants.

## Preuves réutilisées et limites

Le [lot 01](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/543aeb997dc2edca011e4ed5123c615a3c9eeb27/qualification) a exercé les treize commandes sur Q35 et ArmVirt/GICv2, P9 en secteurs 512 et 4 096. Les noyaux, charges et entrées de compilation comparées sont identiques. Cette preuve reste limitée à ces conditions. Aucune nouvelle exécution QEMU, UTM, physique ou campagne de performance. Les divergences de laboratoire OD/CUT et le statut ordinaire 127 restent documentés. Aucune nouvelle revendication de qualification des portages, de l’ISO ou de l’admission matérielle.

Les scripts qui partent du checkout brut, invoquent Cargo directement ou réalisent une seconde extraction Git doivent désormais recevoir un assemblage préparé ou rester sur leur révision historique. Les injections modifiant un fichier importé échouent volontairement au contrôle normal. Les preuves anciennes et leurs correctifs restent inchangés. La vérification suppose un verrou revu et un répertoire privé sans auteur concurrent.

## Conservation et espace

Le relevé privé couvre 1 679 470 entrées observées dans OS et OS-worktrees, hors métadonnées internes Git inventoriées séparément. Les correspondances de noms d’utilitaires sont des indices. Elles ne suffisent jamais à autoriser un retrait. Les fichiers ignorés historiques du monorepo, les preuves, les liens et les modifications personnelles restent en place.

NovaOS comptait initialement 64 branches locales et 45 sur GitHub. La branche de revue ajoute une référence de chaque côté, soit 65 et 46 après publication. Dix worktrees, dépôt principal compris. NovaCoreUtils garde ses 75 références locales et 30 distantes. Un seul chantier de migration actif. Les références supplémentaires préservent les travaux suspendus, les projections privées et l’ascendance originale. Aucune branche ni aucun worktree supprimé.

* OD est candidat au retrait de son seul worktree après décision sur la suspension et contrôle final des consommateurs. Aucun fichier local ou ignoré recensé. Garder la branche d’origine.
* DATE conserve 2 291 fichiers ignorés et 18 liens entrants depuis un banc. Préserver jusqu’à migration des liens et restitution vérifiée. Les sept autres arbres secondaires restent hors périmètre.
* Hors main, 43 références locales et 28 distantes correspondent à des origines de projection. Toutes ont des commits hors main. Les SHA réécrits ne préservent pas à eux seuls l’ascendance. Aucune suppression recommandée sans arbitrage individuel. Le registre nominatif reste privé.
* Deux anciens ensembles CUT ont chacun 996 fichiers. Trois binaires diffèrent. Préserver les deux provenances et leurs attributs. Conserver les recettes, bancs, preuves et compilations antérieures dont les dépendances ou la sauvegarde complète restent incertaines.

Les deux archives chiffrées sur SSD ont été revérifiées par empreinte. La restauration déjà qualifiée couvre 1 147 commits. Les quatre dépôts nus jetables de contrôle et le doublon déchiffré du bundle ont été retirés après vérification des objets et conservation des métadonnées. Pour la restauration locale élargie, 1 538 objets supplémentaires ont été rapprochés de la base privée et du complément. Les deux index supplémentaires ont été conservés. Aucune suppression dans une base de sauvegarde.

Les retraits de construction portent sur 88 949 chemins nommés des lots 01 et 01B. Les objets Git, les preuves et une réserve différentielle privée permettent de restituer 13 153 contenus distincts et deux liens internes. Comparaison avant retrait et relecture des contenus après retrait. La réserve temporaire de retour arrière, environ 219 Mio, est à réexaminer après validation MOE. Ne pas supprimer le manifeste ni une preuve unique. Les images et états de laboratoire dont la restitution indépendante ou l’absence de consommateur n’est pas démontrée restent privés.

Le répertoire de travail du lot 01 passe de 12 459 656 à 251 872 Kio alloués. Le nouveau dossier de preuves privées occupe environ 274 Mio. Le disponible du volume passe de 544 000 000 à 556 000 000 Kio, soit une hausse observée de 11,44 Gio. APFS, les autres processus et les blocs partagés empêchent d’attribuer exactement cette variation au lot.

## Retour arrière et décision

Avant fusion, continuer à construire le main historique dans un export distinct. Aucun reset ni changement de branche d’un arbre personnel n’est nécessaire. Si une intégration ultérieure doit être annulée, préparer sur une branche de revue les inversions des commits, du dernier au premier, restaurer ensemble les sources et le chemin de construction précédent, reconstruire puis soumettre à validation. Conserver les deux dépôts, les branches d’origine et les sauvegardes. La restauration privée se fait dans un dossier neuf suivant les guides des lots 01 et 01B.

La MOE doit décider de l’intégration du raccordement, du sort du worktree OD et de la durée de conservation de la réserve de restitution. Le lot NovaFS attend son autorisation distincte. A8 reste fermé.
