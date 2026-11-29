# Architecture CPU avant la première stable v0.30.0

Décision MOA du 28 novembre 2026. La cible de qualification minimale est **1 024 CPU logiques**. Les propositions antérieures de 128 et 256 deviennent des étapes. Chaque architecture conserve une image générique. Les limites admises à l’exécution découleront du budget de mémoire, des capacités découvertes, des limites publiées du contrôleur et des configurations qualifiées. Le code du jalon 6B.1 corrige le calibrage et l’observation du noyau Live. [Audit du code et des essais](../audit-cpu-6b1.md)

Le profil stable couvre les ISA x86_64 et AArch64. Sur PC x86_64, UEFI est requis, BIOS Legacy et x86 32 bits sont hors support. La nécessité d’un mécanisme ancien dépend des capacités des plateformes admises. [Principes permanents](../principes-extensibilite.md)

## Contrat de découverte et de placement

À l’amorçage, chaque CPU publiera sous sa propre identité ses capacités d’exécution, le format et la taille des contextes restaurables, sa classe si elle est connue, ses capacités de calcul soutenue et maximale, et les sources de ces informations. Une observation locale avant mise en ligne sera obligatoire. Séparer l’ID matériel, l’index logique, le niveau SMT, le cœur, le cluster, le socket, le cache partagé, le nœud NUMA et le domaine de fréquence. Aucun numéro APIC ou MPIDR, ordre d’énumération, nom commercial ou numéro de génération ne donne la classe de performance.

- **Intel P-Core/E-Core.** Examiner par processeur logique les feuilles CPUID disponibles, dont 0x1A si annoncée et applicable, les niveaux de topologie et caches, ainsi que les indications de performance et d’efficacité disponibles. Conserver la provenance de chaque valeur. Core et Xeon homogènes doivent aussi passer.
- **AMD Ryzen, Threadripper et EPYC.** Découvrir fonctions CPUID et topologie disponibles. Traiter les caractéristiques propres aux cœurs, dies, caches et sockets. Une classification Intel ne s’applique pas par défaut à AMD.
- **ARM big.LITTLE et DynamIQ.** Réconcilier identifiants d’affinité, registres ID lus localement, description de la topologie, domaines de performance et indications de capacité disponibles. La présence d’un cluster ou la valeur de MIDR seule ne quantifie ni les performances soutenues ni l’énergie.
- **Apple Silicon.** Prévoir les classes performante et économe dans la HAL AArch64 et le placement. Une preuve sur ces classes demande des observations CPU identifiables. L’amorçage d’un Mac, son contrôleur d’interruptions, ses minuteries, sa gestion mémoire et ses pilotes forment une qualification de plateforme distincte. L’exécution d’un test Darwin natif mesure un programme hôte.
- Si la description est absente ou contradictoire, enregistrer « classe inconnue », conserver les contraintes ISA vérifiées et appliquer une politique homogène prudente. Qualifier explicitement cette dégradation. Contrôler l’évolution de capacité avec fréquence, charge SMT et contraintes thermiques lorsqu’une source fiable existe.

Le domaine d’exécution d’une tâche est l’intersection des CPU en ligne, de son affinité autorisée, des exigences ISA et du format de contexte qu’elle a déjà utilisé. Une intersection vide impose une attente ou un refus explicite selon le contrat de la tâche. Pour un processus libre de migrer, publier seulement les capacités communes à ses destinations possibles, ou lui garantir un domaine restreint jusqu’à renégociation. Tester une migration avec registres vectoriels vivants et une tentative vers un cœur incompatible. La continuité d’un bail matériel contraint également la migration de son titulaire.

| Politique | Placement préférentiel | Adaptation à la charge |
|---|---|---|
| Performance | Travail interactif ou intensif sur cœur de forte capacité, en tenant compte de la saturation SMT. | Promouvoir à la hausse de charge ou de priorité. Estimer le gain net après coût de migration, cache froid et accès NUMA. |
| Équilibre | Choisir la capacité qui respecte l’objectif de latence et laisse de la place aux tâches concurrentes. | Lisser l’utilisation, appliquer une hystérésis et vérifier qu’une tâche longue progresse sous contention. |
| Économie | Tâches d’arrière-plan sur les cœurs économes lorsque leur capacité suffit. | Regrouper le travail compatible, autoriser une promotion pour éviter famine ou retard excessif et laisser les domaines inutilisés devenir inactifs. |

Les préférences viennent après l’admissibilité. Une tâche intense épinglée à un cœur économe y reste. Une tâche de fond privée de cœur économe doit progresser sur un cœur admissible. Les changements de priorité, l’arrivée d’une charge concurrente, la sortie d’un CPU et les migrations inter-nœuds doivent être observables. L’énergie et la performance sont des mesures distinctes. Sans compteur d’énergie qualifié, publier latence, débit, résidence et migrations et laisser les joules indéterminés. Commander fréquence et états C/P seulement si les registres, les interfaces ACPI/CPPC ou le pilote de plateforme le permettent et si l’autorité est établie.

## Jalons d’implémentation et de qualification

| Lot avant stable | Travail et condition de passage |
|---|---|
| HAL CPU et découverte | Enregistrer chaque CPU avec capacités par cœur, provenance, état de vie, indice logique dense et identité x2APIC 32 bits ou affinité MPIDR Aff0–Aff3. Tester ID clairsemés, doublons, valeurs inconnues, descriptions contradictoires et échec d’allocation avant publication. |
| Interruptions et temps | Qualifier les modes réellement activés, les routes IRQ/IPI et les références disponibles. Prouver progression, fréquence et livraison sur chaque classe. Tester veille, virtualisation, absence de source et domination d’une requête en attente. |
| SMP extensible | Allouer par CPU effectivement admis, files, piles et compteurs. Dimensionner les ensembles de CPU en mots, garder un chemin mono-CPU compact, découpler tâches, processus et CPU. Publier le cycle découvert → préparé → en ligne → retrait → arrêté, avec incarnation et acquittements. |
| Hétérogénéité, caches et NUMA | Tester synthétiquement trois classes, classe inconnue, SMT, ordres d’ID permutés et nœuds éloignés. Vérifier les trois politiques sur charges de fond, interactives et intensives, escalade/rétrogradation, affinité stricte, équité et hystérésis. Observer indépendamment les CPU réellement utilisés. |
| FPU/SIMD | Calculer taille, alignement, format et masque autorisé par domaine d’exécution. Refuser une instruction ou migration interdite. Vérifier intégrité et confidentialité après préemption, signalement d’erreur et remise à zéro des contextes. Couvrir AVX2, AVX-512, NEON et SVE selon les capacités admises. |
| Énergie | Décrire domaines de fréquence/veille, budgets et autorité. Vérifier décisions avec changements de charge, plafonnement thermique et politique indisponible, en comptant migrations, latence, débit, résidence et énergie mesurable. |
| Sécurité CPU et microcodes | Inventorier révision par CPU, errata applicables et mitigations effectives. Étudier origine authentifiée, intégrité, admission de révision, coordination entre CPU et réévaluation des capacités après une mise à jour autorisée. Aucune mise à jour firmware au titre de 6B.1. |
| Qualification virtuelle et physique | Identifier architecture, machine, firmware, révisions, topologie, mode d’interruption, source de temps, RAM, accélérateur et image. Réserver une décision par famille et par profil matériel. Un modèle TCG ou un test sur macOS ne qualifie pas le silicium sous NovaOS. |

| Palier de CPU logiques | Porte supplémentaire |
|---|---|
| 16 | Retenir les preuves 6B / 6B.1 et les mesures à 1, 2, 4 et 8 CPU pour détecter toute régression de coût fixe. |
| 32 | Lever l’interdépendance du quota de TCB, des tâches idle et du nombre de CPU. Exercer création et refus propres sous pression mémoire. |
| 64 | Vérifier les frontières 63/64/65, les parcours sans décalage hors largeur et la synchronisation des ensembles de CPU. |
| 128 | Valider files par CPU et domaines d’équilibrage, concurrence IPC et propriété des contextes. |
| 256 | Tester x2APIC au-delà de la destination xAPIC, identifiants clairsemés sur les deux architectures, affinités IPI et invalidations ciblées. |
| 512 | Tester NUMA, changements d’état, allocations partielles et arrêt d’un CPU pendant un acquittement. |
| **1 024** | Avant publication stable, démontrer admission, démarrage, ordonnanceur, progression, IPC, migrations sûres et TLB, arrêt avec preuve par CPU, mémoire proportionnée, régressions petites configurations et matrice par architecture. Indiquer explicitement tout palier disponible uniquement en VM. |
| 2 048, 4 096, 8 192 et plus | Conserver les mêmes formats extensibles. Tester les frontières, l’allocation faillible, la saturation des observateurs, les coûts des diffusions et les refus explicites. Affecter les capacités opérationnelles après mesure. |

Pour chaque palier archiver l’ELF, son empreinte, les mesures fixes et marginales, le pic au démarrage, les piles réellement allouées, le coût des masques et des files, la contention, la progression de chaque CPU et la source indépendante. Le seuil minimal ne vaut pas qualification physique de 1 024 CPU. L’acquisition de matériel demeure une décision MOA distincte.

Références d’architecture pour les mandats de mise en œuvre. [Intel SDM](https://cdrdv2-public.intel.com/868137/325462-089-sdm-vol-1-2abcd-3abcd-4.pdf) · [Arm big.LITTLE](https://www.arm.com/technologies/big-little) · [Arm DynamIQ](https://www.arm.com/technologies/dynamiq) · [ACPI 6.6, topologie et CPPC](https://uefi.org/sites/default/files/resources/ACPI_Spec_6.6.pdf) · [Apple, performance et efficacité des cœurs](https://developer.apple.com/documentation/apple-silicon/tuning-your-code-s-performance-for-apple-silicon/)
