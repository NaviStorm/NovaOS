# Assainissement Git du monorepo · 3 décembre 2026

Le fast-forward de `main` GitHub a intégré le candidat accepté après les quatre démarrages physiques signalés par la MOA. La pointe est passée de `8d458527f49c3046f8933f15323eef894ac65daa` à `eb85b050060467b31ac708fdd08e54f142679a7b`. La branche documentaire `codex/assainissement-git` attend une décision MOE distincte.

## Résultats

| Indicateur | Avant intégration | Après publication du rapport |
|---|---:|---:|
| Branches locales | 92 | 72 |
| Branches GitHub | 136 | 52 |
| Noms distincts, local et GitHub réunis | 158 | 73 |
| Branches de chantier actives hors main | 1 | 1 |
| Branches suspendues ou réservées à la reprise de leurs travaux | 54 | 54 |
| Branches initiales retirées, local / GitHub | 0 / 0 | 21 / 85 |
| Branches initiales conservées, local / GitHub | 92 / 136 | 71 / 51 |
| Worktrees, dépôt principal inclus | 57 | 57 |
| HEAD détachés / tags historiques | 7 / 3 | 7 / 3 |

Le comptage initial provient des références effectives du serveur et du dépôt local. Le candidat PCI/GCD en cours d’intégration constitue le chantier initial. Le chantier final est le rapport lui-même. Les chiffres de clôture incluent sa branche locale et GitHub. Les branches suspendues et celles de leurs bancs sont comptées par nom, indépendamment de leur présence dans les deux dépôts.

[Inventaire GitHub nominatif avec SHA, décisions et motifs](inventaire-branches-github.tsv). Le dossier privé de la MOE contient également les branches exclusivement locales, les éventuelles pointes divergentes, la liste des commits non publiés, les états des worktrees et les journaux de retrait. Les branches de suivi `refs/remotes/origin/*` sont comptées séparément des branches locales.

## Pourquoi conserver ces branches

Sur les 73 noms distincts conservés, 54 protègent des travaux suspendus ou leurs branches de reprise, notamment les utilitaires, les essais associés et NovaAuth. Neuf autres portent des commits hors de `main`, dont le catalogue intégral et la publication de la documentation. Huit branches intégrées restent attachées aux worktrees UEFI 5E, 5J et 5M à 5R. Les deux derniers noms sont `main` et la branche de ce rapport. L’objectif d’une à trois branches concerne les développements actifs. Le retrait des chantiers suspendus demande une décision individuelle de la MOE et un état de reprise vérifié.

## Contrôles effectués

- Inventaire de toutes les références et des tags, lecture paginée des branches GitHub et comparaison avec le transport Git. Au contrôle préalable, GitHub indiquait zéro pull request ouverte, zéro branche protégée, zéro ruleset de dépôt ou hérité et aucune release. `gh-pages` dessert le site de documentation. Le workflow de synchronisation historique était désactivé.
- Comparaison des graphes de commits des pointes locales, distantes et détachées. Contrôle du suivi entre branches, des noms employés par les scripts, configurations et liens des révisions inventoriées, ainsi que des worktrees. Les pointeurs détachés, les fichiers de travail et les archives de qualification restent à leurs emplacements.
- Pour chaque retrait, test d’ascendance sur le SHA complet et contrôle de la référence durable dans l’archive restaurée. Deux branches de documentation sont intégrées à la fois dans `codex/catalogue-api-integral` et dans `gh-pages`. Les autres pointes retirées sont accessibles depuis le `main` accepté. Pour `codex/materiel-0180`, la pointe locale comptait trois commits supplémentaires, tous intégrés dans `main`.
- Chaque suppression GitHub porte sur une seule branche, avec garde sur le SHA attendu. Les suppressions locales passent par `git branch -d`. Les références de suivi sont actualisées après les retraits. Le rapprochement final porte sur les noms et SHA conservés, les tags, les HEAD détachés, les modifications personnelles et les 90 commits non publiés.
- Les 57 worktrees ont été inventoriés en lecture seule. Au contrôle préalable, 20 comportaient des changements suivis ou non suivis. Le mandat porte sur les références Git. Les contenus non suivis et ignorés restent dans leurs worktrees.
- Le contrôle `git fsck --full --no-dangling` a également réussi dans le dépôt de travail après les retraits. Les preuves suivies conservent leurs objets Git et leur historique. Les preuves de qualification hors Git sont restées sur place. Leur contenu ne fait pas partie du bundle.

## Sauvegarde et restauration

La MOE dispose d’un bundle Git autonome de 1 275 417 533 octets. Son SHA-256 est `d69a8247bdb7d5d1f4073a32dc6a095dd1219c2e8a56015185cf2156ce9aa7e7`. Un dépôt Git vide a importé les objets et les références depuis ce seul bundle. La comparaison des 919 noms et identifiants restaurés est exacte. Les 242 références du miroir et les références de secours couvrent également les pointes des reflogs, les sept HEAD détachés et la liste historique des 90 commits non publiés. Le contrôle `git fsck --full --no-dangling` a réussi sur la restauration.

Pour restaurer une branche dans un dépôt de récupération privé, vérifier l’empreinte du bundle puis importer uniquement la référence voulue. Le registre privé indique l’espace de noms et le SHA à vérifier. Les branches présentes uniquement sur le serveur avant retrait figurent dans `refs/remotes/origin/` du bundle. Les tags annotés sont vérifiés par leur identifiant d’objet.

| Tag | SHA de l’objet tag conservé |
|---|---|
| `v0.21.0` | `655e9a753f9abc332f0c6207d676977081984227` |
| `v0.22.0` | `764eba1c948fb32aa6e29d578f8da4abf5116edb` |
| `v0.23.0` | `194453ae3b83fb7a87f99ed89779160c3827eb95` |

Aucun composant fonctionnel ni aucune image USB n’entre dans cette livraison. A8 réseau physique reste fermé.
