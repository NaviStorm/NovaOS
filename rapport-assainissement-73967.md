# NovaOS et NovaFS — Retrait des dépendances historiques, lot 73967

Le 7 décembre 2026, sur `codex/v025-ethernet-physique-integre` à partir de
`53cdf40b01b5bb39d0cce6e000ee9914870a00cc`, dix worktrees secondaires ont été
retirés sans forçage. Toutes les branches ont été conservées. Ce relevé poursuit
le [lot précédent](rapport-dependances-historiques.md).

## Mesures

| Indicateur | Avant | Après |
|---|---:|---:|
| Branches locales | 64 | 64 |
| Branches GitHub | 44 | 44 |
| Chantiers actifs hors main | 1 | 1 |
| Tags de publication | 3 | 3 |
| Worktrees, dépôt principal compris | 19 | 9 |
| Worktrees secondaires | 18 | 8 |
| HEAD détachés | 5 | 5 |
| Entrées de premier niveau de OS-worktrees | 58 | 26 |
| Répertoires réels à ce niveau | 30 | 20 |
| Liens de transition | 27 | 5 |
| Liens symboliques à toutes profondeurs | 578 | 425 |
| Entrées directes de tmp | 1 047 | 897 |
| OS-worktrees, logique en Gio | 94,00 | 57,22 |
| OS-worktrees, alloué en Gio | 93,12 | 54,53 |
| Dont tmp, logique en Gio | 55,73 | 25,87 |
| Dont tmp, alloué en Gio | 57,77 | 26,48 |

Le comptage par inode unique donne une diminution de **36,78 Gio logiques**
et **38,60 Gio alloués** sous OS-worktrees, dont **31,30 Gio alloués** sous
tmp. Les écarts sont calculés avant arrondi. Les clones APFS, les différences
archivées et les autres activités du volume interviennent dans la mesure nette.

Après retrait des deux répertoires isolés de restitution, `df -k` passe de
529 978 348 à 562 642 724 Kio disponibles, soit **505,43 à 536,58 Gio**
et **+31,15 Gio nets observés** sur le volume. Aucun instantané local Time
Machine n’est listé lors du contrôle final. OS-build est vide. OS-archives
occupe 119,56 Gio, dont 3,59 Gio pour les deux dossiers privés de ce lot.
Les chiffres de départ
des répertoires reprennent le relevé détaillé de clôture du lot précédent.

La suppression manuelle antérieure de sept instantanés par la MOA a fait
passer le disponible annoncé de 370 à 505 Gio. Ces quelque 135 Gio sont hors
du bilan de ce lot. Aucun instantané ni réglage Time Machine n’a été modifié
par le chantier.

## Retraits et reprise

Le retrait concerne les portages suspendus de `basename`, `base64`, `expand`,
`fold`, `join`, `od`, `paste` et `unexpand`, ainsi que les deux arbres de
consolidation et d’autorité NovaAuth explicitement autorisés. Le développement
de ces chantiers reste suspendu.
Le banc original de basename a été déplacé en archive privée après essai
d’aller-retour sur le même volume. Le dépôt GNU imbriqué de fold et les
fichiers locaux ont été préservés. Les deux témoins de refus de lecture
d’expand et unexpand ont été ouverts temporairement en mode `0400` sur
autorisation nominative. Les originaux sont conservés avec leur inode,
leur propriétaire et leur contenu. Le retour à `0000` a été vérifié sur
les originaux et les restitutions avant retrait.

Les retraits sous tmp couvrent 94 caches Cargo de premier niveau, 80 caches
imbriqués et 98 copies historiques de sources. Le contrôle a retrouvé les
58 empreintes témoins EFI. Les ensembles mixtes, les ressources de reprise
R2, les bancs firmware, les images SMP liées à leurs chemins et les données
privées restent protégés.

Les sauvegardes des lots antérieurs ont été relues. Dix-sept paquets différentiels
chiffrés réutilisent les objets déjà protégés. La restitution privée a comparé
900 906 entrées pour les retraits, avec contrôle des contenus, liens, modes,
attributs, index et états Git applicables. Le contrôle des processus et des
consommateurs précède chaque retrait. La reprise de bout en bout des anciens
bancs reste hors périmètre. Les différences sur le même volume APFS restent
exposées à sa perte et exigent le secret local de déchiffrement.

Le premier dossier privé du lot contient les SHA, chemins et recettes dans
`RETRAITS.md`, `RESTAURER.md`, `transitions.json` et les manifestes associés.
Le complément privé relatif aux deux témoins actualise ce premier état scellé
pour expand et unexpand. Il comprend son propre guide et les empreintes des
deux fichiers illisibles par défaut.
Rétablir les chemins requis avant tout rejeu ancien. Ne jamais écraser un état
plus récent. Les archives et les références privées restent hors de GitHub.

## Dépendances des bancs

Les recettes hôtes 4D, 4E1, 4F, 5K et 5L cherchaient certains témoins Ethernet
à côté des arbres de travail. Elles utilisent désormais aussi leur emplacement
archivé. Le chemin du verrou partagé reste inchangé. Les anciennes dispositions
autonomes restent utilisables. Les 27 liens ont été reconstruits en privé avant
le retrait de 22 noms. Les cibles sont conservées. Les cinq noms encore requis
concernent trois dépendances de reprise R2, le banc VirtIO et les anciennes
traces grep. Les chemins grep déjà incomplets exigent la restitution de leur
arbre historique avant rejeu. Aucune nouvelle rupture détectée parmi les liens
conservés. Sur les 425 liens, 45 ont une cible indisponible. Pour 40,
l’indisponibilité était relevée au départ. Pour les cinq autres, le chemin
est inchangé et l’existence initiale de la cible externe reste à confirmer.

Les cinq tests de chemins du banc Ethernet passent. Les sept modules Python
modifiés se chargent avec les répertoires attendus. Les deux scripts shell
passent `bash -n`. Les chemins des témoins ont été vérifiés sur disque.
Pas de compilation, de campagne QEMU ni d’essai physique dans ce lot de
maintenance hôte. A8 physique reste fermé.

## Motifs de conservation des huit worktrees secondaires

Le total dépasse de cinq la cible de trois. Aucun de ces arbres ne constitue
un chantier actif supplémentaire.

| Arbre | Motif de conservation |
|---|---|
| Administration NovaAuth phase1 | Maintien explicite de l’état local et des dépendances de reprise |
| Diagnostic Bob R2 | Maintien explicite des preuves et du diagnostic suspendu |
| date | Banc lié à son emplacement et provenance non restituée à l’identique |
| Diagnostic UEFI 5E | Environnement Python encore référencé par les bancs |
| Diagnostic UEFI 5J | Dépendances OVMF et recettes actives |
| Diagnostic UEFI 5M | Ressources de signature et de reprise du banc |
| Diagnostic UEFI 5N | Provenance macOS non restituée à l’identique |
| Pilote VirtIO-net | Lecteur NovaFS et témoins utilisés par les recettes |

Lors de l’essai de déplacement du banc de date, macOS a ajouté l’attribut
`com.apple.provenance` au répertoire racine. Le répertoire a retrouvé son
emplacement initial. Sur 150 entrées comparées, cet attribut est le seul écart
constaté.

## Décisions MOE et intégrité

Sur les 65 noms distincts, le chantier Ethernet reste le seul actif hors main.
Le registre privé `ARBITRAGES-MOE.md` soumet chaque lignée avec les deux pointes,
les commits propres et le motif de conservation ou d’abandon proposé.
Les 49 lignées totalisent 262 commits propres en tenant compte des cinq HEAD
détachés. Sans ces derniers, la répartition change.

- NovaOS conserve 38 lignées de reprise, cinq jalons documentaires et cinq
  décisions d’autorité en attente. Seul le retrait de la clôture historique
  0.22.0 est proposé à la décision explicite de la MOE.
- NovaFS ne présente aucune lignée exclusive indépendante à abandonner.
  Préserver les dépendances partagées avec P9 et les preuves du lecteur.
- Hors de ces 49 lignées, main, le chantier Ethernet, Pages et treize autres
  noms restent conservés. Une suspension ou un consommateur peut imposer le
  maintien du nom même si les commits sont accessibles ailleurs.

Le contrôle d’accessibilité retrouve les 90 commits locaux du relevé initial.
Les branches, tags et pointes détachées concordent avec l’inventaire avant le
commit de ce rapport. Les huit états secondaires restants ont été comparés.
`git fsck --full --no-dangling` réussit et la simulation de purge des métadonnées
ne propose aucun retrait. Le main local et le main GitHub restent inchangés.
Le candidat `21e1763b6737c304ae8319915cbab0751604cbe4` reste accessible.
La relecture de son image donne
`ee12de577dee6695681d22dd4ce5b5ce7b8c92b458e323e038aedec84db71e57`.
