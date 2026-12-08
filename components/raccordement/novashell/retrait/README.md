# NovaShell 06C · Retrait des copies dans NovaOS

[English](README.en.md) · [Décisions par fichier et recettes](decisions.json) · [Index historique](index.md) · [Rejeu et retour arrière](replay.md) · [Manifeste](SHA256SUMS)

La branche `codex/raccordement-novashell` retire exactement **40 copies**. Les mêmes objets restent accessibles dans l’assemblage hors ligne. La lignée 06B et 06C attend la revue MOE avant toute intégration.

## Périmètre et conservation

| Élément | Décision |
|---|---|
| 31 fichiers de `components/shell/`, huit de `components/vi/`, `novaOS/tests/vi_memoire.rs` | Retrait des seules copies suivies par le commit `2eb9863b8979cb98a51bae9deb0051ea1bb3d0d5`. Aucun maintien exceptionnel. |
| [Verrou NovaShell](../../../novashell.lock.json) | Fournisseur privé `b9e283e801f67ebc536d7ae235f768375cd03da3`, projection `de3276825dab515996b5da8b08866e06de646c7a`. Les six verrous restent identiques. |
| [Notice MIT](../../../LICENSE), Cargo.toml, Cargo.lock, douze fichiers nova-cli | Conservés dans NovaOS. La bibliothèque partagée sera réexaminée à la consolidation. |
| Contrats, vi_wire, noyau, lecteurs réseau | Propriétaires inchangés. Aucun changement de build.rs, d’ABI, de capacité, de politique ou du format P9. |
| Travaux privés et suspendus | Les neuf arbres secondaires divergent sur certaines sources. Aucun changement dans ces arbres. Leurs révisions, index, instantanés et patches restent nécessaires. |

[Restitution ciblée](restoration.json). Après contrôle du montage indépendant et des trois empreintes de sauvegarde, le bundle chiffré a été déchiffré en espace privé distinct. Le premier fetch local a été refusé par le profil sans transport. La restitution a utilisé `git bundle unbundle` directement, sans accès réseau. Dépôt neuf sans remote ni magasin alternatif, contrôle Git intégral strict, 41 commits, 374 objets, 73 empreintes. Vérification des arbres de livraison et de projection, des 40 fichiers et de la notice, octets et modes compris. La restauration globale des travaux privés de 06A reste applicable. Elle n’a pas été répétée. Aucun des 900 liens symboliques examinés dans OS et OS-worktrees ne ciblait directement ces fichiers ou leurs deux répertoires privés.

## Lecteurs et navigation

L’[audit](audit.py) distingue les dépendances compilées, les chemins cités et les indices textuels. Les 162 pistes de 06B, dont 40 avec indice Git, et 29 pistes complémentaires ont été examinées. Les instantanés désignent le texte des recettes. Pour une campagne historique, reprendre également la révision, les entrées et les conditions fixées par sa preuve.

- Les [commandes d’assemblage](../../README.md) et les contrôles existants suffisent. Le manifeste commun retrouve les entrées nsh et vi. Le registre superpose les objets dans un index privé. Le banc de provenance lit son témoin historique par SHA. Aucun lecteur courant ne nécessite de copie suivie. Les appels bruts à Cargo ou rustc peuvent ignorer les contrôles. Utiliser Make ou `python3 -B components/novacoreutils.py run -- …` dans l’assemblage vérifié.
- Le constructeur relie les programmes au système. L’éditeur garde son ELF séparé et sa communication privée avec nsh. Le SDK conserve vi_wire et l’entrée tcp_app. Les lecteurs client et config_app continuent d’importer le parseur réseau fourni par NovaShell.
- Les sondes d’admission et de session, les expériences T4/T5, les modifications privées de vi et les exports Git de campagne restent attachés à leur contexte. Aucun patch appliqué à la base actuelle. Les recettes brutes historiques n’acquièrent aucune garantie nouvelle.
- Le [guide courant](../../../README.md) conduit à l’index bilingue. Les 27 pièces signalées et cinq autres également enregistrées par empreinte en 06B restent intactes. Leurs 100 liens relatifs se consultent à [la révision 06B](https://github.com/NaviStorm/NovaOS/blob/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement/novashell/README.md). Dans le checkout réduit, les anciennes cibles locales retirées sont absentes. Les 14 ancres désignent toujours `reply` ligne 197. L’index fournit aussi les cibles NovaShell au SHA privé. Aucun ancien manifeste recalculé.
- Dans l’assemblage, quatre documents prennent leur version verrouillée NovaSDK, dont le registre ABI. Le [rapport T5](https://github.com/NaviStorm/NovaOS/blob/dd8e2dc92211c6c0001adf734458508968c474b0/novaFS/docs/transactions-natives/t5/README.md) apporte un lien supplémentaire vers le même `vi.rs`. Les [101 renvois dans 33 documents](evidence/assembled-links.json) sont contrôlés par objets Git et chemins. L’accès GitHub privé dépend des permissions.

## Qualification différentielle

[Résultats et durées](evidence/checks.json) · [Comparaison](evidence/comparison.json) · [Refus individuels](evidence/withdrawal.json) · [Provenance](evidence/admission.json) · [Export sans blobs historiques](evidence/origin.json)

| Contrôle | Résultat et portée |
|---|---|
| Assemblages neufs | Référence 06B et candidat au même chemin absolu, successivement. Six fournisseurs identiques. Dans la fixture sans magasin alternatif, les 40 blobs sont absents de NovaOS. Import réussi exclusivement depuis la livraison verrouillée. |
| Avant outil | Les 40 omissions individuelles bloquent Make parallèle avant compilateur. Cinq témoins positifs atteignent les outils factices. Les 58 cas de provenance, neuf tests communs et cinq tests d’export passent. |
| Index privé et ABI | 862 chemins dont les 40 imports, neuf contrôles ABI, 48 sélecteurs, cinq tests du registre, 257 fonctions, 17 domaines et 12 paires de fiches. Index utilisateur préservé pendant les tests. |
| AArch64 | 57 comparaisons antérieures applicables et deux paires ELF réseau / bibliothèque. |
| x86_64 | 59 comparaisons antérieures applicables et deux paires ELF réseau / bibliothèque. |

**Réutilisation conditionnelle.** Les [116 produits de 06B](https://github.com/NaviStorm/NovaOS/blob/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement/novashell/evidence/comparison.json) et [huit produits réseau](https://github.com/NaviStorm/NovaOS/blob/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement/novashell/evidence/network.json) restent comparables au chemin et aux options qualifiés. Le reçu de référence, les 8 162 entrées, les sources et modes effectivement consommés, les dépendances du compilateur, les commandes, les versions et les 35 dépendances en cache ont été contrôlés. Les différences portent sur le guide, le dossier 06C et la provenance du reçu. Aucun produit recompilé. La somme locale suppose une révision fiable et un répertoire privé à écrivain unique. Elle ne signe aucun artefact.

**Deux erreurs du banc corrigées.** La comparaison initiale attendait les empreintes des documents Git dans les quatre emplacements fournis par NovaSDK. Elle contrôle maintenant séparément les deux origines. Le test d’omission attendait toujours un diagnostic nominatif du shell. Pour vi_memoire, le contrôle antérieur des voisins NovaDrivers bloque déjà. Le test exige cet écart précis, puis vérifie indépendamment le refus NovaShell du fichier manquant. Les deux reprises passent sans changement de production.

**Limites maintenues.** `documentation_catalogue` reste en échec historique E0061, tests non exécutés. Trois appels omettent `focused` depuis `bcc84c7ea1916a2e56d7a6428666500e7f458b2b`. Le témoin mémoire vi reste seulement compilé en 06B. Les sept sondes et stream_display restent hors profil ordinaire. Les empreintes sensibles au chemin, deux anciens ELF SDK 0.2.0 non reproduits, le formatage 5U, l’écart libc++ Homebrew et le SIGTRAP hors profil restent des réserves. Aucune exécution invitée, physique, visuelle ou de performance justifiée. Aucun nouveau droit. A8 fermé, gel de `33bfa7c6` et suspensions maintenus.

## Vérification de la pointe

Les pièces identifient les révisions exercées avant leur enregistrement. [Le vérificateur de pointe](verify_tip.py) contrôle la portée des commits suivants, le manifeste des fichiers ajoutés ou adaptés, les retraits séparés, la navigation et la comparaison sur l’export final. Le SHA du commit contenant le manifeste et son arbre sont communiqués séparément après relecture GitHub.

Un chantier de migration actif. 70 branches locales, 51 GitHub et dix arbres conservés, dont neuf secondaires suspendus. Les historiques et suspensions justifient ce total. Espace initial de 509,36 Gio, réserve de 30 Gio. Conserver les preuves privées et vérifier les processus avant de retirer uniquement les temporaires du lot. Les mesures finales accompagnent la notification de clôture.
