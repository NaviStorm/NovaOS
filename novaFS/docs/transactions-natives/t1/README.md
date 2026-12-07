# NovaFS P9 · Qualification T1 de l’autorité transactionnelle

**Décision proposée à la MOE.** Accepter T1 pour les domaines finis décrits ci-dessous. Le lot confirme que l’octroi en bloc, un crédit de terminaison réservé et la validation de la tête permettent de construire un premier moteur hôte T2 à publication unique. Une décision distincte de la MOE reste requise pour T2. Le profil attesté, la modification du format et l’intégration en production restent hors mandat. [Rapport anglais](report.en.md) · [Couverture Q01–Q18](matrice.fr.md) · [Reproduction et empreintes](reproduction.md)

Base auditée `12385ec5d730ac3edb6fe2096d95f8b12d693df9`. Le laboratoire Python travaille exclusivement en mémoire. Ses sorties sont des preuves synthétiques hôtes. NovaFS v0.9.13 P9 et les deux campagnes 6F conservent leur qualification d’origine. [Audit de départ](../README.md) · [Sources exécutables](../../../lab/transactions_t1)

## Résultats du 29 novembre 2026

| Exploration | Domaine effectivement parcouru | Résultat |
|---|---|---|
| Admission S/X historique | Trois titulaires, deux objets, huit jeux par titulaire, rangs fixés | 512 configurations, 5 508 états cumulés, décompte historique reproduit |
| Extension à quatre titulaires | Les 4 096 quadruplets de jeux sur les deux objets | 69 404 états cumulés, 108 936 transitions, tous les chemins terminent |
| Scénarios nommés | 52 graphes, dont rangs variables, conversions, crédits, arborescences, historiques jusqu’à trois transactions et pannes | 33 947 états cumulés, 53 115 transitions vérifiées, 3 356 états terminaux. Aucun invariant enfreint dans les modèles de référence |
| Réservations du namespace | 76 descriptions d’opération, paires non ordonnées avec diagonale, quatre vues | 11 704 comparaisons avec le calcul indépendant, dans les deux sens |
| Rejeu | 12 graines par scénario et 28 vérifications nommées, dont une comparaison de deux histoires | 624 ordonnancements rejoués par architecture |
| Contrôles négatifs | 23 couples scénario/variante incorrecte | 23 échecs sur la propriété attendue, témoins minimisés et rejoués sur l’autre architecture |

Les cumuls appartiennent à des expériences distinctes. Les états fusionnés dans un graphe ont la même représentation complète. Les totaux par scénario comptent de nouveau les états de chaque fixture. Les états terminaux incluent les conflits, annulations et gels attendus. [Résultats détaillés](evidence/results.json) · [Témoins d’accessibilité](evidence/certificates.json) · [Ordonnancements](evidence/schedules.json)

## États et transitions

**Admission.** Chaque demande représente l’ensemble complet de couples (ressource canonique, mode S ou X). Une intersection est incompatible dès que l’une des parties y demande X. `New → Queue → Owned` accorde l’ensemble et un crédit de terminaison au même pas. Deux S peuvent coexister. Un demandeur disjoint peut passer tant que le crédit de clôture réservé à l’ancienne demande reste disponible. `Owned → Closing → Done` peut terminer avec une boîte cliente pleine ou un titulaire mort. Annulation, expiration et retrait avant engagement libèrent le jeu. Une conversion S→X ou une extension rend l’ancienne tentative et place le jeu modifié en queue avec un nouveau rang. Une reprise de même autorité et de même empreinte conserve son ancienneté. Le modèle d’enveloppe refuse l’attente synchrone depuis une autre délégation du même exécutant lorsqu’elle dépend de sa propre réservation. [Admission](../../../lab/transactions_t1/admission.py) · [Oracle des dépendances](../../../lab/transactions_t1/lease_oracle.py) · [Reprises](../../../lab/transactions_t1/retry.py)

**Espace de noms.** La lignée vivante initiale compte sept objets. Les clés distinguent contenu, métadonnées, lien d’ascendance, nom dans un parent et index des entrées. Une réservation de fichier entier couvre contenu, métadonnées et lien. Un répertoire réserve ses entrées et ses métadonnées. Réserver un arbre couvre ses descendants et détecte les insertions futures par les entrées des parents. Le déplacement réclame ensemble anciens et nouveaux noms, index des parents, lien déplacé et ascendants. Un ancien handle, un alias et une délégation vers A gardent l’OID de A après renommage. Le mode RO refuse la mutation. Les deux résolveurs parcourent respectivement les parents et les descendants. Le contrôle par paires compare aussi les vues après création et déplacement. La fixture fixe les identités, la lignée et les noms admis. [Résolution](../../../lab/transactions_t1/namespace.py) · [Matrice](../../../lab/transactions_t1/namespace_matrix.py)

**Transactions.** Un appel implicite contient une opération logique. Un lot explicite peut en contenir plusieurs sur une lignée. Le pessimiste obtient d’abord ses réservations. L’optimiste observe une tête et prépare ses modifications privées. Il respecte à chaque accès les réservations et les demandes conflictuelles déjà en file, puis fait valider son jeu complet. Une opération qui révèle une portée nouvelle rend `ReplanRequired` et abandonne le préfixe privé. Toute lecture interne voit les écritures antérieures du même lot. Les versions et l’incarnation de politique sont contrôlées avant l’engagement. Le modèle conserve l’égalité stricte de la génération entière. Deux écritures disjointes peuvent donc exiger une reprise. [Coordinateur](../../../lab/transactions_t1/transactions.py) · [Oracle sériel](../../../lab/transactions_t1/serial_oracle.py)

| État | Condition ou transition vérifiée |
|---|---|
| `Active` | Lecture de la vue admise, modifications dans l’espace privé. L’annulation ou la disparition avant engagement donne `Aborted`. |
| `Ready` | Validation et réservations acquises. Une version devenue périmée donne `Conflict`. Une incarnation retirée donne `Aborted`. |
| `Publishing` | Le service porte l’engagement. Dans la projection couplée, l’exécuteur obtient F1, soumet l’ancre puis attend F2. Une seule publication à la fois sur la lignée. |
| `Committed` | F2 confirmé. Le lot devient visible en entier. Une lecture seule garde la génération. Une réponse IPC peut encore se perdre. |
| `Aborted` / `Conflict` | Une décision locale prouvée libère la tentative. Un échec de F1 exclut l’émission d’ancre dans le modèle, mais gèle les ressources potentiellement en vol. |
| `Indeterminate` | Ancre peut-être publiée, résultat non attribuable, ou reçu perdu. La consultation ne rejoue aucune mutation. |
| `RecoveryRequired` | Paire déchirée au remontage. Admission normale et réemploi restent suspendus. |

**Connaissance de l’issue.** Un reçu présent dans l’incarnation vivante permet de retrouver `Committed` après perte de la réponse. Après perte du reçu, la réponse est `Indeterminate`. Après soumission d’ancre, les choix abstraits du périphérique sont ancienne tête, nouvelle tête ou paire déchirée. Deux parcours présentent exactement la même ancienne image et la même vue locale du service rouvert. Un seul avait livré un succès durable au premier client. Le client peut en conserver la preuve. Le disque restauré et la table locale vide ne permettent pas au nouveau service de reconstituer cet historique. Les deux fixtures « autorité absente » et « indisponible » refusent toute admission attestée. La protection contre restauration obsolète demeure une proposition. [Modèle de panne](../../../lab/transactions_t1/recovery.py) · [Oracle de résultat](../../../lab/transactions_t1/recovery_oracle.py)

## Invariants et oracles

| Invariant | Test indépendant |
|---|---|
| I1. Octroi tout ou rien | Pour tout titulaire en attente, jeu détenu vide et aucun crédit de fin retenu. Pour tout titulaire admis, jeu égal à la demande et crédit présent. Aucune paire de titulaires incompatibles. |
| I2. Ordre et progression | Une demande en conflit plus jeune ne dépasse pas le rang antérieur. Le graphe reconstruit les dépendances sur détenteurs, prédécesseurs, crédits et complétions. Une recherche de cycle examine chaque état accessible. L’exécuteur de clôture peut terminer sans le client. |
| I3. Autorité et portée | Identité canonique pour alias et anciennes ouvertures. Toute opération est couverte par les droits, l’incarnation et le jeu de réservations. Une attente en délégation, une extension ou une conversion ne peuvent emprunter les droits d’un autre ticket. |
| I4. Visibilité privée | Hors publication, image publique et génération restent identiques entre deux états. Les issues terminales libèrent les réservations actives. Au gel, les ressources incertaines restent en quarantaine. |
| I5. Sérialisabilité stricte | L’oracle réexécute les opérations dans chaque permutation des transactions publiées, à partir d’une base indépendante. Au moins un ordre doit produire toutes les lectures et l’image finale, en respectant chaque publication terminée avant le début d’un autre appel. Le contrôle comprend les propres écritures, noms absents, listes et métadonnées. |
| I6. Unicité et connaissance | Une répétition identique renvoie l’issue enregistrée. Un autre titulaire, digest ou jeton hors incarnation est refusé. Un succès exige F1, soumission et F2. Un reçu manquant laisse l’issue ouverte. Un compteur épuisé reste épuisé. |

Dans `joint-f2`, une transaction pessimiste écrit A et B pendant qu’un lecteur optimiste inspecte les deux. Le même pas publie la paire et constate F2. L’oracle vérifie l’image publique sur les **483 transitions** de ce graphe de **408 états**. Un témoin perd la réponse IPC, puis le lecteur observe (2, 2) et l’autorité retrouve `Committed`. Un autre a une nouvelle tête possible sur le périphérique et conserve la lignée gelée. Les autres combinaisons entre pannes et scénarios restent limitées aux projections annoncées. [Modèle couplé](../../../lab/transactions_t1/joint.py)

## Interblocages, progression et contre-exemples

La recherche en largeur explore toute transition permise, y compris vers un état déjà visité. Le tri topologique mesure le plus long chemin et la durée maximale d’une présence continue en file, en comptant le pas de sortie. Une boucle accessible invalide la terminaison du graphe. Pour les variantes incorrectes, le banc conserve le plus court préfixe qui enfreint la propriété ou le plus court préfixe plus boucle. Chaque témoin est rejoué depuis l’initialisation et tous ses préfixes propres sont contrôlés. Le mutant d’acquisition partielle possède deux sondes indépendantes. La première signale immédiatement la réservation partielle. La seconde isole les dépendances de ressources pour observer le cycle réellement formé. [Explorateur](../../../lab/transactions_t1/explore.py) · [23 contre-exemples et états observés](evidence/counterexamples.json)

| Scénario | Observation bornée |
|---|---|
| Lecteurs et écrivain | Quatre arrivées libres. Attentes maximales par acteur de 9, 7, 9 et 9 transitions. Les lecteurs arrivés derrière un écrivain en attente lui cèdent le passage. |
| Deux conversions | Chacun peut libérer S pendant que l’autre conserve S. La nouvelle demande X attend sans réservation. Au plus trois pas continus en file par acteur. |
| Reprises symétriques | Trois acteurs, deux perturbations externes possibles. 29 298 états, 45 947 transitions, 20 pas au plus par parcours, neuf d’attente continue et deux reprises au plus par acteur. |
| Client disparu | Avec un seul crédit, le détenteur soumis termine sous boîte pleine même après sa mort. L’autre demande peut ensuite progresser. L’expiration d’un détenteur oisif est un événement de politique distinct de la complétion du périphérique. |
| Témoins incorrects | Deux prises partielles suffisent pour A/B–B/A, trois pour le cycle à trois titulaires. Quatre transitions reproduisent le livelock de deux reprises synchrones. Les mutations de validation donnent une mise à jour perdue, un *write skew*, une lecture dépareillée, un fantôme et une violation de l’ordre réel. |

Dans le témoin de mise à jour perdue, les deux incréments lisent 1 et la valeur finale vaut 2. Pour le *write skew*, les deux lectures valent 1 et les deux fichiers finissent à 0. Le lecteur dépareillé observe (1, 2) pendant une mise à jour atomique de (1, 1) vers (2, 2). Le fantôme fait apparaître `new` entre deux listes du même lot. Le témoin d’ordre réel lit encore 1 dans un appel commencé après la publication de 2. Ces traces minimales comptent respectivement 14, 14, 14, 13 et 12 transitions.

Les bornes supposent des arrivées et perturbations finies, un service effectif des tâches activables et une complétion indépendante ou un gel explicite. Un détenteur que personne ne planifie, des admissions illimitées ou un périphérique définitivement muet sortent de la preuve de progression. Les pas ne sont pas des délais muraux. La politique du dernier crédit privilégie l’ancienneté et peut retarder une demande disjointe. Une vue privée abandonnée peut avoir fourni au client des lectures provisoires. La garantie sérielle concerne les publications.

## Croissance et mémoire hôte

Chaque configuration concrète est parcourue dans la projection plate. Un second parcours vérifie l’autorité complète pour chaque matrice de compatibilité rencontrée. À rang fixé et sans panne, cette matrice détermine les transitions. Le banc exige l’égalité des nombres d’états, d’arêtes et de terminaux pour chaque configuration. [Calcul de croissance](../../../lab/transactions_t1/growth.py)

| Titulaires | Configurations | États cumulés | Transitions cumulées | Matrices distinctes | Pic Python de ce lot ARM64 / x86_64, octets |
|---:|---:|---:|---:|---:|---:|
| 1 | 8 | 24 | 16 | 1 | 42 684 / 42 684 |
| 2 | 64 | 396 | 408 | 2 | 36 158 / 36 158 |
| 3 | 512 | 5 508 | 7 232 | 8 | 113 068 / 113 068 |
| 4 | 4 096 | 69 404 | 108 936 | 64 | 543 893 / 543 893 |

Darwin, CPython 3.9.6, ARM64 natif et x86_64 sous Rosetta (`sysctl.proc_translated` vaut respectivement 0 et 1). Durée murale instrumentée de la campagne 4,344 s et 7,902 s. Le plus gros scénario, `fair-retry`, atteint 27 922 095 et 27 922 099 octets tracés. Pics RSS des processus complets 87 506 944 et 102 436 864 octets. Les petites mesures incluent les allocations de l’interpréteur, avec un état d’échauffement différent entre lots. Ces mesures dimensionnent l’explorateur hôte. Le coût en RAM, les latences et les IPC du futur service restent à mesurer. Les quatre fichiers de preuves sémantiques sont identiques octet par octet dans les deux modes d’exécution du même Mac. [Mesures ARM64](evidence/metrics-arm64.json) · [Mesures Rosetta](evidence/metrics-rosetta.json)

## Proposition de porte T2

1. Conserver un seul écrivain par lignée et un plan CoW privé pour l’ensemble du lot. Relier chaque handle, alias, nom absent, parcours et changement de politique à une précondition et à un ordre canonique. Établir une propriété explicite pour les pages, métadonnées, blocs de réserve et crédits jusqu’à libération prouvée.
2. Utiliser dans le premier prototype l’égalité de la tête entière. Le témoin `disjoint-conservative-conflict` montre un conflit entre A et B indépendants. Compter séparément ces refus avant d’envisager des validations par objet. Toute extension de portée impose abandon puis réadmission.
3. Coupler le pas abstrait de visibilité au point de publication P9 réel. Observer dépendances, F1, émission d’ancre, F2 et réponse séparément. Faire lire l’ancienne et la nouvelle vue par un observateur indépendant sur copie jetable. Vérifier parité, deux géométries, corruption de l’ancre, allocation et absence de fuite à l’abandon. Une ancre préparée seule ne décide rien.
4. Garder un exécuteur de clôture autonome. Tester équité, coût des faux conflits et blocage des demandes disjointes sous pénurie de crédits. Prévoir un registre local lié à l’incarnation, une consultation idempotente et un gel explicite si la preuve manque. Une politique de disponibilité attestée nécessite un mandat ultérieur.
5. Avant intégration, exercer les anciens lecteurs et les SDK, la révocation réelle, les files IPC et les ressources bloc. Suivre séparément les deux écarts 6F, **5 796 allers-retours pour 4 Mio** et **une reprise à saturation défaillante sur trois** dans le profil historique. Le modèle ne modifie ni ces mesures ni leur statut. [Plan et conditions de sortie](../qualification.md) · [Matrice T1](matrice.fr.md)

Le contrôle du registre retrouve 206 fonctions et 48 sélecteurs. Les observateurs historiques ont relu 38 cellules, 22 suites ou témoins et deux noyaux pour 6F, puis 10 démarrages pour 6F.1. Les manifestes d’empreintes des deux archives ont été relus. Aucune campagne QEMU ou physique pendant T1. A8 reste fermé.
