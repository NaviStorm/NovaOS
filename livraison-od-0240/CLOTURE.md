# OD — clôture des campagnes, intégration en attente

[English](CLOTURE.en.md). Sources qualifiées : `5e67ccb1ea4f0ead7bd6430b252dc7d03bcf85cc`. Le commit de clôture suivant change seulement des rapports et inventaires. La publication pour revue ne vaut ni disponibilité native ordinaire ni approbation ABI. Les échecs et limites restent dans [QUALIFICATION.md](QUALIFICATION.md).

## Livrables

[LIVRAISON.json](LIVRAISON.json) donne chemins absolus, tailles, modes et SHA-256. Le répertoire `OS-archives/od/livraison-5e67ccb1/` conserve 14 fichiers vérifiés : trois exécutables, deux paquets signés avec manifestes et signatures, clé publique, deux manuels roff et rapports FR/EN, plus manifeste et SHA256SUMS. Aucune clé privée.

L'archive principale a été décompressée et ses 1 489 fichiers relus ; le complément contient 55 preuves supplémentaires également relues. Le lot partagé conserve son archive distincte de 91 fichiers. Les sources de construction des trois exécutables correspondent au commit qualifié ; les preuves historiques gardent leurs références d'origine. Le monorepo et la chaîne d'outils documentés restent nécessaires : ce n'est pas un SDK autonome. Avant nettoyage, 1 105 preuves indispensables, les deux nouvelles archives et les 14 livrables directs ont été revérifiés. GNU GPL et le signataire privé restent hors de ces livraisons.

## Nettoyage

[Relevé brut](nettoyage-final.json). Seuls `OS-build/od` et `livraison-od-0240/__pycache__` ont été retirés sous le verrou commun ; aucun déplacement.

| Mesure | Valeur |
|---|---:|
| Fichiers réguliers retirés | 20406 |
| Taille logique | 2246753692 octets |
| Allocation recensée avant retrait | 2198175744 octets |
| Disponible avant | 561 628 904 Kio |
| Disponible après | 561 619 988 Kio |
| Variation globale observée | −8 916 Kio |
| OS-build total après clôture | 53 136 Kio |
| OS-archives/od avant ces métadonnées | 466 696 Kio |
| OS-worktrees total, tiers compris | 58 002 084 Kio |

APFS et les écritures concurrentes influencent le disponible ; aucun gain réel égal aux tailles supprimées n'est revendiqué. La réserve de 30 Gio demeure respectée. Aucun consommateur lsof, aucune référence de script externe ni aucune des trois configurations UTM contrôlées ne dépendait des chemins retirés ; aucun QCOW2 OD. Les copies d'images et de firmware des campagnes avaient déjà été retirées après contrôle.

Les suppressions sont vérifiées. Aucun processus QEMU ou construction OD ne subsiste ; le verrou est absent. Aucun processus tiers arrêté. Sources, changements restaurés puis commités, worktree et branche sont conservés jusqu'à décision MOE. Aucun nouveau nettoyage historique.

## Inventaire et décision

Avant publication : **64 branches locales, 44 branches GitHub, 10 worktrees** (principal et neuf secondaires). Ce mandat reprend un seul chantier, OD. Les neuf autres checkouts ne sont ni repris ni nettoyés ; leurs décisions de conservation restent inchangées. Le dépassement des objectifs et les 55,3 Gio sous OS-worktrees sont préexistants, hors nettoyage OD autorisé ; leur revue relève d'un mandat de gestion historique.

Le relevé durable `OS-archives/od/cloture-5e67ccb1/publication.json`, créé après push, consigne le SHA distant, le nombre de branches et la revue MOE. Aucun main fusionné, tag, branche ou worktree supprimé.

Pour limiter la synchronisation des futurs temporaires, seule la désélection éventuelle de `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build` dans Synology Drive est proposée, en conservant OS-worktrees et OS-archives sélectionnés. Aucun réglage modifié ; une intervention requiert une demande distincte.
