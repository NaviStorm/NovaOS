# Extensibilité de NovaOS et NovaFS

**Exigence permanente de la MOA, 28 novembre 2026.** Une image générique par architecture doit s’adapter aux ressources présentes et autorisées, depuis la petite machine jusqu’aux grandes configurations. Les capacités CPU, sockets, cœurs, SMT, domaines NUMA, RAM, adressage, PCIe, contrôleurs, supports, volumes, interfaces réseau, GPU, processus, threads, fichiers, connexions et ressources NovaFS sont concernées. La règle s’applique également aux futurs composants.

## Plateformes et standards matériels

Décision MOA intégrée au mandat 6B.1. Les architectures d’exécution prises en charge sont exclusivement **x86_64 et AArch64**, toutes deux 64 bits. Le chemin d’amorçage des PC x86_64 exige **UEFI**. Le BIOS Legacy, y compris un démarrage via CSM, et les processeurs x86 32 bits sont hors support. La décision UEFI des PC ne définit pas à elle seule le contrat de démarrage d’une machine AArch64.

Privilégier les standards matériels modernes. La compatibilité avec les périphériques obsolètes ne constitue pas une obligation. Conserver un mécanisme ancien uniquement si sa nécessité sur du matériel moderne, ses conditions d’usage et ses limites sont documentées. Exemple du Live x86_64 : le PIT peut encore fournir une référence mesurable lorsque CPUID ne décrit pas une fréquence TSC exploitable ; le nouveau BSP peut fonctionner avec l’interruption historique IRQ0 masquée. Ce choix de minuterie est indépendant du mode d’amorçage.

Aucune année de fabrication, génération commerciale ou désignation constructeur ne décide de l’admission. Qualifier les capacités observables de l’architecture, du firmware, des contrôleurs et des chemins effectivement utilisés. Une plateforme ancienne qui satisfait ces critères reste admissible ; une plateforme récente qui en manque reçoit un refus documenté. La largeur de l’ISA du noyau, la largeur des adresses physiques prises en charge et la largeur des représentations de capacité ont chacune leur propre contrat.

## Compatibilité externe et ressources

Pour porter les sources par recompilation, préférer un alias lorsque contrats, erreurs, durées de vie et droits coïncident, puis la conversion des types et enfin une adaptation de comportement. Les modules utilisateur appellent exclusivement les contrats publics natifs. Leur conception réserve zéro allocation et zéro initialisation aux clients qui ne les utilisent pas, partage les pages de code en lecture seule et impute l’état privé à son utilisateur. Mesurer RAM, CPU, latence à froid et à chaud, puis l’impact sur les clients natifs. Appliquer ces règles à tous les domaines et documenter les écarts par symbole et par édition. [Catalogue et critères](api-publiques/catalogue/README.md)

## Classer une limite

| Nature | Information à consigner | Exemple |
|---|---|---|
| Matérielle | Capacité et mécanisme de découverte sur le composant précis. | Largeur d’adresse physique annoncée par le CPU, plages de RAM réellement remises, capacité d’une destination d’interruption. |
| Normative | Texte, version et portée du protocole, de l’ABI ou du format. | Largeur d’un champ d’identification ou d’adresse sur disque. Une évolution demande une version et une stratégie de lecture des anciens objets. |
| Implémentation actuelle | Emplacement, justification, coût, refus observable et chemin d’évolution. | Admission actuelle de 16 CPU ; remplacer les tables fixes, ensembles et quotas de tâches par étapes. |
| Capacité effectivement qualifiée | Révision exacte, architecture, profil, configuration, mesure et type de preuve. | Un verdict à 16 vCPU QEMU ou 4 CPU physiques s’applique à l’image et au scénario cités. Les 1 024 CPU sont un minimum à qualifier avant la stable. |
| Administrative ou sécurité | Autorité, périmètre du quota, raison, valeur appliquée, comportement en saturation et réglage si pertinent. | Crédits par session, droits DMA, limites IPC, budget de mémoire temporaire. Les limites d’isolation conservent leur propre contrat de révision. |

Un champ peut cumuler plusieurs contraintes. Par exemple, la géométrie d’un volume combine largeur du format, capacités du contrôleur, longueur exposée par le support et quota de l’instance. Identifier séparément la contrainte qui s’applique en premier.

## Revue d’un composant

1. Identifier l’autorité et la source des ressources. Réconcilier les doubles descriptions et refuser proprement les contradictions. Séparer identités matérielles, positions logiques, droits et adresses.
2. Représenter les plages discontinues et les populations clairsemées. Éviter une allocation dimensionnée sur le plus grand identifiant. Réserver les métadonnées nécessaires à la population réelle ; employer des structures par segments ou hiérarchiques si la densité varie.
3. Vérifier avant utilisation toutes les conversions, produits, alignements et fins de plage, y compris le passage à une API de pointeurs native ou à un format disque. Prévoir une représentation élargie, un format versionné et des conversions faillibles lorsque l’architecture l’exigera.
4. Dimensionner l’allocation et les mécanismes de synchronisation sur la population active. Exercer arrivée, retrait, demande concurrente et allocation partielle. Prouver rollback, conservation de la propriété et comportement sous quota ; limiter le parcours global à ce qui est effectivement nécessaire.
5. Tester machine minimale, population clairsemée, dernier élément, frontière franchie, épuisement, compteur maximal et redémarrage après refus. Mesurer mémoire fixe, incrément par ressource, pic réel et contention. Énoncer pour chaque type de preuve sa provenance physique, virtuelle, synthétique ou documentaire.

**Cas d’adressage.** Pour 4 Gio, éviter de réserver les index prévus pour une machine géante. 200 Eio représentent exactement 230 584 300 921 369 395 200 octets, soit 56 294 995 342 131 200 pages de 4 Kio. Une plage contiguë commençant à zéro demande au moins 68 bits d’adresse octet ; avec des trous, la borne supérieure peut être plus élevée. Un compteur de pages, une adresse physique de bus, une adresse virtuelle de processus, un offset de fichier et un pointeur du noyau ont des domaines différents. Les opérations sur des plages plus larges peuvent employer des segments ou des types élargis, y compris sur un noyau qui ne projette qu’une fenêtre à la fois. Aucune garantie actuelle d’exploitation de 200 Eio. La largeur de 64 bits et celle d’un entier intermédiaire futur restent des propriétés de la représentation choisie.

## Programme d’audit progressif

| Jalon responsable | Premier périmètre vérifiable | Preuve attendue avant évolution |
|---|---|---|
| CPU et HAL | Tables, masques, affinités, quotas PID/TCB, files, IRQ, TLB et NUMA. | [Audit 6B.1](audit-cpu-6b1.md) et [paliers 16 à 1 024 et au-delà](reconciliation-v0300/cpu-prestable.md). |
| Mémoire et ABI | Largeurs de VA/PA, masques PTE, compteurs des cadres, tas, extents, tailles et conversions des appels. | Matrice par ISA et niveau de pagination, plage avec trou, refus d’une fin non représentable, empreinte à 4 Gio et grande géométrie synthétique. |
| Inventaire et pilotes | Segments/bus PCIe, unités IOMMU, contrôleurs, interfaces, GPU et moniteurs. Le lecteur ACPI borne actuellement table, nombre de tables, total d’octets et fenêtres ECAM. | Classer les bornes de parseur exposé aux entrées malformées ; contrôler quotas et indépendance des domaines avant toute évolution de capacité. |
| Stockage et NovaFS | Nombre de disques, volumes, taille, géométries et espace libre. Examiner notamment `Geometry::sectors` et `space::MAX_RUNS` dans leur contrat de format et leur budget mémoire. | Géométries synthétiques extrêmes, anciennes images encore lisibles, fragmentation, erreurs propres et intégrité transactionnelle. Aucun changement du format P9 dans ce mandat. |
| Processus, services, VFS, réseau | Descripteurs, fichiers ouverts, connexions, files et pools par session. Identifier le propriétaire du quota et les structures vraiment provisionnées. | Comparer une instance inactive et une instance saturée, puis plusieurs locataires ; vérifier isolation, admission et restitution. Les chantiers différés conservent leur propre mandat. |

Les revues étendront le registre au composant rencontré. Le seuil d’un banc, la disponibilité d’un serveur de test ou d’un exemplaire physique et la quantité de RAM installée ne fixent aucune capacité architecturale maximale.
