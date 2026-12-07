# NovaOS et NovaFS — Arbitrage des branches au 7 décembre 2026

Base examinée `5f6e62f52d25917f72ea8e8f20980bd7baf7b850` sur
`codex/v025-ethernet-physique-integre`. Ce rapport complète le
[lot 73967](rapport-assainissement-73967.md). **Aucun retrait de branche,
aucune fusion et aucun retrait de worktree.** La seule référence de conservation
nouvelle est locale et hors des espaces de branches et de tags.

## Décision proposée

| Décision | Noms | Portée |
|---|---:|---|
| Maintenir | 50 | 3 références de service, 38 lignées à reprendre, 9 noms liés à la sécurité |
| Archivables après levée des dépendances | 14 | 5 jalons à commits propres et 9 noms couverts par une autre lignée |
| Soumettre le retrait du seul nom local | 1 | E08, ancienne proposition de clôture 0.22.0, historique protégé séparément |

Les 65 noms couvrent **64 branches locales et 44 branches GitHub**, inchangées.
Il y a 43 noms communs, 21 uniquement locaux et un uniquement distant (R01).
Un seul chantier est actif hors main. La cible de développement est respectée.
La suspension, la provenance, la reprise et la publication expliquent les
autres noms. Les catégories portent sur l’utilité du nom. Aucune perte de
commit n’est proposée.

| Références à préserver | État au relevé |
|---|---|
| main GitHub | `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9`, inchangé |
| Chantier Ethernet | Huit commits au-delà de main avant ce rapport. Pas de fusion. |
| Candidat physique passif | `21e1763b6737c304ae8319915cbab0751604cbe4`, image et preuves du lot précédent conservées |
| Pages | GitHub publie la racine de `gh-pages`. Son histoire de distribution est nécessaire. |
| `v0.21.0` | Tag annoté `655e9a753f9abc332f0c6207d676977081984227`, commit `38d4c887c68a677e48228a8b33882300ba523ec0` |
| `v0.22.0` | Tag annoté `764eba1c948fb32aa6e29d578f8da4abf5116edb`, commit `ce8f2d83792e4d83f6e4d7ffbce6400a288fbd27` |
| `v0.23.0` | Tag annoté `194453ae3b83fb7a87f99ed89779160c3827eb95`, commit `ea2d0c3cd5a38671ebdf263c8eeca72b3cabcff2` |

Les trois tags concordent des deux côtés et leurs commits sont ancêtres de
main GitHub. Parmi les noms communs, seuls main, E15 et E39 ont deux pointes
distinctes. Dans chaque cas une pointe est ancêtre de l’autre. Aucune
synchronisation de ces trois noms n’a été effectuée.

## Clôture 0.22.0 soumise à la MOE

Le nom E08 existe uniquement en local. Il désigne une fusion historique à
deux parents déjà intégrés à main. Son arbre est identique au second parent.
Le [texte officiel de clôture](novaOS/docs/cloture-v0.22.0.md) remplace trois
lignes de la proposition et correspond au texte conservé dans main. Le seul
objet propre à E08 par rapport à main est le commit qui relie ses deux parents.
Conserver le tag seul perdrait cette filiation.

Une référence locale d’archive pointe exactement sur cette fusion et conserve
ses 256 commits accessibles. Le bundle complet antérieur contient le nom
original. En complément, un bundle privé de 592 octets a permis de restituer
l’unique objet dans un dépôt nu vide sans dépendre de la copie de travail.
Le contenu brut et l’identifiant recalculé concordent. Les deux parents sont
nécessaires pour restituer l’histoire complète depuis ce complément.

Aucun consommateur actif du nom n’a été trouvé dans les pointes, recettes,
configurations Git, worktrees, liens et processus examinés. Les cinq mentions
privées sont des classements et listes historiques. Les autres postes ne sont
pas observables. GitHub ne présente aucune branche de ce nom, aucune demande
de fusion ouverte, aucune publication Release cible et aucune règle de branche
signalée lors du relevé. Les protections du projet restent applicables.

**Décision attendue sur E08 uniquement.** Le nom local est devenu obsolète.
Son retrait ferait passer le nombre local à 63, sans changement sur GitHub.
L’objet reste nécessaire. La suppression ordinaire depuis le chantier serait
refusée car la fusion historique est hors de son ascendance. Le nom reste en
place tant qu’une exécution conforme aux consignes n’est pas possible.
Aucun forçage ni changement artificiel de filiation ou d’amont.

## Portée de la vérification

- Pour chaque nom, prendre l’union de ses deux histoires et soustraire les
  commits accessibles depuis tous les autres noms, les trois tags et les cinq
  HEAD détachés. Exclure les références d’archives et de travail internes du
  calcul initial. Cette convention conserve les identifiants du registre MOE.
- Les 49 lignées historiques ont **262 commits propres**. Les huit commits du
  chantier actif et les trois de Pages sont comptés séparément. La branche
  d’administration E05 porte un seul commit propre avec les HEAD détachés
  pris en compte. Sans eux, ce nombre passe à 165. Ne pas éliminer ces points
  de reprise sur la foi du premier compte.
- Les **90 commits non publiés** restent accessibles et couverts par le bundle
  initial. Ils comprennent 88 commits propres et deux commits partagés par les
  deux noms du portage base64. En simulant le retrait de E08 et en conservant
  l’archive vérifiée, les 90 restent accessibles. Sans cette archive, un
  commit disparaîtrait de l’ensemble des références retenues.
- Le calcul porte sur l’ascendance Git. Les comparaisons de fichiers servent à
  comprendre les changements. Elles ne justifient pas une suppression.
  Les 68 pointes distinctes de branches ont été parcourues. La recherche
  textuelle a porté sur les fichiers des pointes et les fichiers des changements
  propres. Sur 13 226 objets examinés, 3 775 binaires ont été écartés de cette
  recherche. Une référence construite dynamiquement peut lui échapper.
- Les vérifications Git comprennent la concordance des références GitHub,
  les protections, les demandes ouvertes, les consommateurs de publication,
  l’intégrité des objets et la simulation de purge des métadonnées. Aucun
  worktree périmé signalé. Le workflow historique de synchronisation est
  désactivé. Seul le rapport public est destiné à GitHub.
- Le dossier privé contient la correspondance des 65 noms, les deux SHA,
  l’objet et les parents de chaque commit, les chemins modifiés par rapport
  au premier parent, les indices de dépendance, les décisions individuelles,
  les références qui protègent chaque commit local et la procédure E08.

## Dépendances NovaFS

Aucun des 262 commits historiques examinés ne change directement un chemin
sous `novaFS/` par rapport à son premier parent. Cela laisse des dépendances
de construction, de contrat et de qualification. Dans 44 lignées, 156 commits
présentent au moins une mention NovaFS ou file-v2 dans un fichier modifié,
documentation comprise. Le filtre plus étroit sur les sources et recettes
repère 100 commits de 34 lignées. Ces indices sont consignés par chemin et
ligne. Ils ne constituent pas des essais de compatibilité.

Sur les 49 lignées, 48 embarquent le même arbre NovaFS historique. Le catalogue
E07 en embarque un autre. Les deux diffèrent de celui de main et du chantier.
Préserver le lecteur utilisé par VirtIO, les contrats file-v2 et les recettes
P9, en particulier les erreurs de tri, les liens, les métadonnées et les
entrées-sorties. Conserver le couple source et lecteur de chaque preuve.
Aucun abandon indépendant NovaFS proposé. Aucun rejeu T1–T6.

Pour les jalons E06, E09, E10, E11 et E12, la référence d’archive peut
remplacer le nom après rapprochement et validation. Les repères actuels sont
le [jalon pré-stable](novaOS/docs/reconciliation-v0300/jalon-prestable.md),
le [contrat des instances](novaOS/docs/reconciliation-v0300/contrat-instances-services.md),
la [décision réseau](novaOS/docs/reconciliation-v0300/connectivite.md)
et les [pilotes Ethernet par famille](novaOS/docs/ethernet-physique/README.md).
Le catalogue et la publication Pages gardent leurs propres dépendances.

Pour les neuf noms sans commit propre proposés à l’archivage, le tableau
indique à chaque fois une lignée conservée qui porte la pointe. Avant toute
décision ultérieure, vérifier à nouveau ces SHA, la suspension, les recettes
et la conservation des preuves. Aucun des 14 noms conditionnels n’est proposé
au retrait immédiat.

## Huit worktrees secondaires maintenus

Les inventaires de chemins suivis modifiés, non suivis et ignorés concordent
avec les états privés précédents. Ce contrôle ne remplace pas une nouvelle
vérification complète des contenus lors d’une future restitution.

| Arbre | Condition préalable à un éventuel retrait futur |
|---|---|
| Administration NovaAuth phase1 | Décision R2 explicite, restitution des sept changements suivis et trois fichiers non suivis, migration des consommateurs |
| Diagnostic Bob R2, HEAD détaché | Décision R2 explicite, conservation de la pointe détachée et des quatre fichiers hors suivi, reprise vérifiée |
| Portage date | Lever les liens du banc et démontrer la restitution exacte de la provenance macOS |
| Diagnostic UEFI 5E, HEAD détaché | Remplacer les chemins de l’environnement Python et vérifier leur résolution |
| Diagnostic UEFI 5J, HEAD détaché | Migrer le banc OVMF et toutes les recettes dépendantes avec leurs empreintes |
| Diagnostic UEFI 5M, HEAD détaché | Conserver les ressources de signature et de reprise sur un support autorisé, puis vérifier le banc |
| Diagnostic UEFI 5N, HEAD détaché | Démontrer la restitution des attributs de provenance encore non reproduits |
| Pilote VirtIO-net | Migrer le témoin, le lecteur NovaFS et les recettes qui les appellent |

Les huit maintiens résultent de la décision MOE. Le nombre de répertoires
secondaires n’est plus un objectif de réduction pour ce lot.

## Données à protéger indépendamment du volume interne

Le dépôt et les archives privées vérifiées partagent le même volume. La présence
d’une sauvegarde externe à jour n’a pas été établie. Prioriser les éléments
suivants lors d’une décision de sauvegarde indépendante.

1. Historique local, références détachées, index, états personnels, fichiers
   ignorés indispensables et différences chiffrées avec leurs manifestes.
   Le bundle initial couvre les 90 commits et les 262 objets historiques.
   Les quatre commits de branche postérieurs absents du bundle sont déjà sur
   GitHub à la base de ce rapport.
2. États NovaAuth suspendus, données de reprise privées, originaux et attributs
   non reproductibles, témoins de permissions et bancs liés. Prévoir séparément
   la disponibilité des moyens de déchiffrement selon les autorisations en
   vigueur. Les secrets restent sur leur support actuel.
3. Image passive de référence, empreintes, preuves physiques originales,
   contre-exemples, ressources de banc irremplaçables et instructions de
   restitution. Comparer d’abord avec les copies indépendantes existantes.

Aucun transfert externe de sauvegarde, aucune nouvelle archive complète,
aucune modification de Synology Drive ou de Time Machine. Aucun développement,
aucun essai physique ou QEMU. A8 physique reste fermé.

## Matrice des 65 noms

Les identifiants E01 à E49 reprennent le registre MOE. R01 à R13 désignent les autres noms historiques. P01 à P03 couvrent les références permanentes ou actives. Les noms et objets exclusivement locaux restent dans la matrice privée. La présence L/G indique le côté local et GitHub. La pointe GitHub est celle du début du lot. La publication du rapport fait avancer P02 seulement.

Le nombre propre regroupe les deux pointes du même nom. La colonne FS compte les commits dont au moins un fichier source ou script modifié contient un indice NovaFS, P9 ou file-v2. Un indice demande une revue lors du rejeu. Un zéro ne dispense pas de vérifier les dépendances indirectes. Le comptage FS porte sur les 49 lignées examinées.

| ID | Nom publiable | Présence | Pointe GitHub | Propres | FS | Décision proposée | Utilité et condition |
|---|---|---|---|---:|---:|---|---|
| E01 | Local uniquement | L | — | 1 | 1 | Sécurité | Revoir avec R2 le rapprochement des preuves et le contrat du service d’autorité. Les recettes archivées exigent la restitution de l’arbre. |
| E02 | Local uniquement | L | — | 1 | 1 | Sécurité | Préserver la fusion de contrôle et sa filiation pour la revue de sécurité R2. |
| E03 | Local uniquement | L | — | 1 | 0 | Sécurité | Garder le contrat proposé de phase 3 et son audit jusqu’à validation des droits. |
| E04 | `codex/novaauth-administration-0240-conception` | L/G | `2a406d0e7b` | 2 | 0 | Sécurité | Conserver la conception de l’administration et les décisions de suspension liées à R2. |
| E05 | `codex/novaauth-administration-0240-phase1` | L/G | `1e560898ce` | 1 | 0 | Sécurité | État de reprise requis par Bob R2. Le calcul sans les HEAD détachés change la portée. Ne retirer ni le nom ni l’arbre. |
| E06 | `codex/audit-v0300` | L/G | `a602051c9f` | 1 | 0 | Jalon archivable | Jalon de diagnostic antérieur à la réconciliation. Les treize chemins du commit ne sont plus identiques dans main. Reporter les écarts encore ouverts avant classement. |
| E07 | `codex/catalogue-api-integral` | L/G | `e64ab1282a` | 4 | 0 | Reprise | Conserver les générateurs, leurs entrées et les licences. La réconciliation 995aad4d reprend le catalogue. La reproduction de Pages et les changements de générateur restent à préserver. |
| E08 | Local uniquement | L | — | 1 | 0 | Retrait soumis | Ancienne proposition de clôture remplacée par la validation du tag. Le seul commit de fusion reste protégé par la référence locale d’archive. Retrait du nom local soumis à décision. |
| E09 | `codex/preparation-0210` | L/G | `622d8d97e5` | 1 | 0 | Jalon archivable | Le contrat d’instances a évolué dans main. Archiver la préparation et son audit après rattachement des quatre chemins historiques au jalon 0.21. |
| E10 | `codex/roadmap-v0300-reseau` | L/G | `39b4fd1a99` | 2 | 0 | Jalon archivable | Les décisions réseau sont reprises par la réconciliation et le jalon pré-stable. Garder les deux versions sources avec leur provenance avant retrait du nom. |
| E11 | Local uniquement | L | — | 1 | 0 | Jalon archivable | Spécification initiale Intel. Conserver les trois documents et le rattachement de l’ancien relevé au Dynabook avec les dossiers TGP actuels. |
| E12 | `codex/pilote-killer-e2400` | L/G | `00335af793` | 1 | 0 | Jalon archivable | Spécification initiale Killer. Rattacher les trois documents aux dossiers ALX 5C et 5D avant archivage. |
| E13 | `codex/pilote-virtio-net` | L/G | `56db7d5c0d` | 32 | 12 | Reprise | Le banc Ethernet consomme encore le témoin et le lecteur NovaFS de cet arbre. Maintenir les 32 commits et la recette de rejeu. |
| E14 | `codex/arc-027-arbitrages` | L/G | `89d5924f97` | 1 | 0 | Reprise | Garder les décisions d’architecture et les critères de qualification des utilitaires jusqu’à leur reprise. |
| E15 | `codex/awk-natif-0240` | L/G | `b151a39092` | 6 | 0 | Reprise | La pointe locale prolonge GitHub de trois commits. Garder les charges différentielles awkrs et leurs comparaisons. |
| E16 | Local uniquement | L | — | 9 | 5 | Reprise | Protéger les optimisations des groupes complets et leurs contre-épreuves locales. |
| E17 | Local uniquement | L | — | 2 | 0 | Reprise | Portage suspendu. Garder les diagnostics Darwin, les erreurs d’E/S et les modifications locales restaurables. |
| E18 | `codex/basename-natif-0240` | L/G | `84d848cac4` | 3 | 1 | Reprise | Conserver la recette GNU et le port natif après retrait de l’arbre. Restaurer aussi son banc original. |
| E19 | `codex/cmp-verification-seuil` | L/G | `328ac2aefc` | 2 | 0 | Reprise | Conserver la justification expérimentale du seuil Darwin de cmp avec le protocole de comparaison. |
| E20 | Local uniquement | L | — | 7 | 2 | Reprise | Conserver les profils de recette et les résultats propres au port comm. |
| E21 | `codex/cut-bancs-v0300` | L/G | `472c2f2f5e` | 5 | 1 | Reprise | Conserver le moteur candidat et les bancs comparatifs cut après mise en archive du répertoire. |
| E22 | `codex/date-natif-0240` | L/G | `5674fd894e` | 9 | 5 | Reprise | Préserver les choix de portabilité et le banc encore lié au worktree de date. |
| E23 | `codex/dd-natif-0240` | L/G | `4afc0229f3` | 12 | 3 | Reprise | Conserver le traitement des erreurs de sortie de dd et sa qualification. |
| E24 | `codex/diff-natif-0240` | L/G | `5209761432` | 11 | 7 | Reprise | Garder la couverture par option et les recettes nécessaires au rejeu du port diff. |
| E25 | `codex/dirname-natif-0240` | L/G | `8b35a61137` | 3 | 2 | Reprise | Conserver le port et ses jeux de chemins indépendamment de basename. |
| E26 | `codex/env-natif-0240` | L/G | `376a550fb9` | 7 | 4 | Reprise | Conserver le comportement de lancement et les comparaisons Darwin du port env. |
| E27 | Local uniquement | L | — | 6 | 2 | Reprise | Conserver stdin, le traitement multioctet et le témoin de refus en mode 0000 restauré. |
| E28 | Local uniquement | L | — | 3 | 2 | Reprise | Préserver le sous-dépôt GNU, les écarts de référence et les changements locaux du port suspendu. |
| E29 | `codex/grep-natif-0240` | L/G | `5856c0cb51` | 17 | 3 | Reprise | Préserver la référence octet par octet, ses charges et les chemins historiques liés. |
| E30 | Local uniquement | L | — | 1 | 1 | Reprise | Garder le port expérimental, ses charges et son état suspendu. |
| E31 | `codex/mktemp-natif-0240` | L/G | `d96c1d9179` | 3 | 2 | Reprise | Conserver la qualification des créations temporaires et ses cas limites. |
| E32 | Local uniquement | L | — | 7 | 4 | Reprise | Préserver le port et les résultats ELF par profil. |
| E33 | Local uniquement | L | — | 1 | 0 | Reprise | Garder la gestion des clés de tri du pipeline nsh avec les travaux sort. |
| E34 | Local uniquement | L | — | 4 | 2 | Reprise | Préserver les écarts de formatage GNU et les dépendances du lancement ELF. |
| E35 | Local uniquement | L | — | 21 | 4 | Reprise | Conserver les corrections du verrou de banc, les mesures et les résultats intermédiaires du port suspendu. |
| E36 | `codex/printf-natif-0240` | L/G | `ec54a8c646` | 5 | 3 | Reprise | Conserver le formatage natif et ses bancs GNU après retrait du répertoire. |
| E37 | `codex/readlink-natif-0240` | L/G | `bf23c03b74` | 6 | 3 | Reprise | Préserver les contrôles de sortie P9 et les erreurs des liens. Revoir avec NovaFS. |
| E38 | `codex/realpath-natif-0240` | L/G | `7f07fbb2cd` | 7 | 4 | Reprise | Conserver les variantes exécutables et les cas de résolution des chemins. |
| E39 | `codex/sed-natif-0240` | L/G | `ab0090f9c7` | 10 | 2 | Reprise | La pointe locale prolonge GitHub de quatre commits. Conserver les deux états et restaurer les captures compactées avant rejeu. |
| E40 | `codex/seq-natif-0240` | L/G | `aaabed435b` | 2 | 2 | Reprise | Garder le port et les preuves de génération des séquences avec leur documentation. |
| E41 | `codex/sleep-natif-0240` | L/G | `7c173186da` | 9 | 3 | Reprise | Préserver les preuves ELF et les scénarios de temporisation. |
| E42 | `codex/stat-natif-0240` | L/G | `26cd74b80c` | 8 | 3 | Reprise | Conserver les contrats de métadonnées, formats et écarts de plateforme. |
| E43 | `codex/tee-natif-0240` | L/G | `603220cb82` | 3 | 2 | Reprise | Conserver les preuves de duplication des flux et les tests d’erreurs de sortie. |
| E44 | Local uniquement | L | — | 2 | 1 | Reprise | Conserver le banc comparatif et son pilote de mesure indépendamment du code de hachage. |
| E45 | Local uniquement | L | — | 6 | 6 | Reprise | Préserver la cause des erreurs P9 remontées par sort et ses contre-épreuves. |
| E46 | Local uniquement | L | — | 1 | 1 | Reprise | Préserver la mesure commune uniq et tri stable TSV avec ses données de référence. |
| E47 | `codex/tr-bancs-0300` | L/G | `758a6a871b` | 4 | 2 | Reprise | Garder les 27 charges de qualification et leur protocole de comparaison. |
| E48 | `codex/uname-natif-0240` | L/G | `5fde881991` | 4 | 2 | Reprise | Conserver les règles d’encodage et le port natif. |
| E49 | Local uniquement | L | — | 6 | 2 | Reprise | Préserver la référence GNU, les changements locaux et le témoin de refus en mode 0000 restauré. |
| P01 | `main` | L/G | `e13e51375b` | 0 | — | Référence | Conserver les deux états. Le main local est en retard de dix commits sur GitHub. Aucun réalignement dans ce lot. |
| P02 | `codex/v025-ethernet-physique-integre` | L/G | `5f6e62f52d` | 8 | — | Référence | Seul chantier actif. Préserver le candidat passif, son image, ses preuves et les validations en attente. |
| P03 | `gh-pages` | L/G | `ee439a1d6d` | 3 | — | Référence | Source de publication GitHub Pages vérifiée à la racine. Conserver son historique de distribution. |
| R01 | `codex/arc-027-utilitaires` | G | `09643693e2` | 0 | — | Nom archivable | Ascendance conservée par E14. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
| R02 | Local uniquement | L | — | 0 | — | Nom archivable | Ascendance conservée par E17. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
| R03 | Local uniquement | L | — | 0 | — | Nom archivable | Ascendance conservée par E19. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
| R04 | `codex/cmp-natif-0240` | L/G | `cf259fbd53` | 0 | — | Nom archivable | Ascendance conservée par E19. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
| R05 | `codex/cut-natif-0240` | L/G | `008d62b82d` | 0 | — | Nom archivable | Ascendance conservée par E21. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
| R06 | `codex/novaauth-0240-phase1` | L/G | `39d96dd72f` | 0 | — | Sécurité | Déjà dans main. Maintenir le nom suspendu pour la filiation des preuves et la reprise NovaAuth jusqu’à décision R2. |
| R07 | `codex/novaauth-0240-phase2` | L/G | `2d1a8d61dc` | 0 | — | Sécurité | Déjà dans main. Maintenir le nom suspendu pour la filiation des preuves et la reprise NovaAuth jusqu’à décision R2. |
| R08 | `codex/novaauth-0240-phase3` | L/G | `d86b363725` | 0 | — | Sécurité | Déjà dans main. Maintenir le nom suspendu pour la filiation des preuves et la reprise NovaAuth jusqu’à décision R2. |
| R09 | `codex/novaauth-autorite-0240` | L/G | `6469b03a40` | 0 | — | Sécurité | Déjà dans main. Maintenir le nom suspendu pour la filiation des preuves et la reprise NovaAuth jusqu’à décision R2. |
| R10 | `codex/sha256sum-natif-0240` | L/G | `1fdce0e4d6` | 0 | — | Nom archivable | Ascendance conservée par E44. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
| R11 | `codex/sort-natif-0240` | L/G | `59f79edbf3` | 0 | — | Nom archivable | Ascendance conservée par E45. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
| R12 | `codex/tr-natif-0240` | L/G | `61c8211ac3` | 0 | — | Nom archivable | Ascendance conservée par E47. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
| R13 | `codex/uniq-natif-0240` | L/G | `0539455d3d` | 0 | — | Nom archivable | Ascendance conservée par E46. Autoriser séparément la fin du maintien du nom suspendu et vérifier les recettes à la reprise. |
