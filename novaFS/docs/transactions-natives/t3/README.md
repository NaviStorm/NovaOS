# NovaFS P9 — Autorité transactionnelle native T3

**Avis à la MOE.** Accepter le profil expérimental monolignée pour les clients file-v2 et les SDK Rust, C11 et C++20 dans le périmètre de la matrice. La publication d'un lot de deux fichiers reste réconciliable après perte de réponse tant que le service conserve sa décision. L'attestation durable, la reprise universelle après saturation et la cible de sauvegarde de 4 Mio restent ouvertes. [English report](report.en.md) · [Contrat IPC et SDK](contrat.md) · [Matrice Q01–Q18](matrice.md) · [Mesures](mesures.md) · [Reproduction](reproduction.md)

## Service et clients

La base est T2 `15dd44e8f610abcdd018f5f92cf1fbd9d05e01fd`. L'option `novafs-transactions-t3` construit un service utilisateur et son lanceur. Les variantes de qualification ajoutent les acteurs et les témoins. Le SDK négocie l'opération 29 sur la paire file-v2 existante. Les 48 sélecteurs publics, la version officielle, les droits DMA, le moteur T2 et le format P9 restent ceux de la base. Le profil fonctionne sur un unique volume inscriptible. Aucun certificat d'issue ne survit à la disparition du registre local.

L'admission possède une ligne de décision avant d'accepter du travail. Une demande en attente occupe son crédit et conserve sa description, avec zéro réservation S/X attribuée. L'arbitre essaie le jeu complet contre les titulaires actifs et les demandes incompatibles plus anciennes. Les chemins d'accès convergent vers l'identité de l'objet et de ses ancêtres. Les champs d'un message utilisateur n'attribuent aucun droit. Les handles et la référence complète de la tête sont revalidés avant publication. Le moteur T2 construit le plan privé et effectue ses barrières usuelles. Le service reconstruit le plan à la décision ; ce coût figure dans les mesures.

Le profil de décès utilise un second écrivain pour le seul fichier synthétique `/peerpub`. Le service résout cet objet au montage et remet un handle préouvert en écriture. Les droits ambiants de la seconde session restent en lecture. Le client C vérifie le refus d’ouverture en écriture de `/marque` et le client C++ vérifie le même refus pour le chemin `/peerpub` avant d’utiliser son handle. Le témoin de vie du shell est une capacité dérivée de lancement sur l’endpoint déjà détenu par le service. Une négociation explicite exige que cette capacité soit encore valide.

| Entrée | Contrôle effectif |
|---|---|
| Session montée, opcode négocié | Vérification du bail de vie, de l'incarnation, du ticket, des droits du handle et du jeu déclaré. |
| Ancien file-v2, handle antérieur, écriture en plusieurs fragments | Admission conservatrice sur toute la lignée. Sous pression, seul le titulaire peut finir son transfert privé préexistant. INFO lit les compteurs publiés. STAT et les lectures susceptibles de mettre à jour atime passent par la garde. |
| Vue FILE_VIEW, capacités déléguées | Un pas de la vue déléguée par tour du service. Le service examine encore les autres sessions et leurs révocations. Le droit de lecture délégué reste limité à sa cible. |
| Vues privées et maintenance | Contrôle avant exécution et collecte différée pendant la réservation. Une copie abandonnée est réconciliée après libération si l'état du moteur le permet. |
| Périphérique bloc | Écrivain unique et domaine dédié du profil 6F/6F.1. Les clients reçoivent uniquement des capacités fichier. |

**Corrections de progression.** La boucle historique d’une délégation occupait le service jusqu’à la fermeture du client. Un processus possédant une réservation pouvait alors dépendre d’une réponse que le service ne traitait plus. Le profil T3 distribue le travail par tours. En essai à trois clients, une réception non bloquante vide sautait aussi le contrôle de vie. La révocation est désormais observée indépendamment de l'arrivée de nouveaux messages. Un transfert historique ouvert par le demandeur reçoit BUSY avant de pouvoir attendre derrière lui-même. Enfin, une réponse abandonnée ne conditionne ni la publication F2, ni la libération d'une réservation.

Une suppression visant un objet maintenu ouvert par un autre handle rendait BUSY tout en gardant X. La fermeture du handle pouvait elle-même attendre X. Le service termine désormais la tentative en ABORTED, rend REPLAN et accorde immédiatement les réservations devenues disponibles. L’essai hôte vérifie la promotion du demandeur et les octets inchangés. Le shell exerce ce refus sur le fichier ouvert dans chaque profil instrumenté.

## Résultats et limites

Les invités utilisent clavier USB, shell, trois acteurs distincts, service NovaFS et pilote bloc. Les deux fichiers du lot sont rouverts indépendamment après arrêt. Une écriture privée répétée n'ajoute aucune génération. Les essais de décès utilisent la sortie réelle d'un processus, la révocation observée par le service et le résultat sur le volume. Les signaux du banc sont non bloquants. Le témoin de préparation désactive le cache dans sa seule variante pour observer une lecture réelle pendant la reconstruction du plan.

Sur Darwin ARM64 natif et x86_64 sous Rosetta, 70 entrelacements par géométrie confrontent deux lecteurs/écrivains croisés à un ordre sériel indépendant. Une limite honnête demeure pour deux transactions disjointes partant de la même tête. La première publication invalide la seconde. Les graphes d’attente et résultats négatifs sont dans la matrice. Les mesures hôtes exclusives se lisent séparément des compteurs des invités.

L’équité suppose une livraison IPC et un service bloc qui progressent. Le rang empêche un nouveau lecteur incompatible de dépasser un écrivain en attente. Les baux en tours limitent la rétention par un client inactif. Les mesures n'établissent pas de délai maximal de progression sur un système arbitrairement préempté. L'exécuteur n'attend pas de réponse du client pour terminer une décision. Une E/S bloc définitivement suspendue peut immobiliser cette lignée. Le ticket d'une publication ambiguë gèle les mutations jusqu’à réconciliation sûre.

Le profil expose lecture, écriture et un sous-ensemble de mutations de répertoire. La lecture transactionnelle paginée d'un répertoire, un service de politiques ACL dynamiques, les lots intervolumes, l'autorité d'issue durable et un VFS générique indépendant restent des travaux ultérieurs. Les essais sous QEMU utilisent des disques virtuels jetables. A8 reste fermé.

## Non-régression et portée du profil

| Contrôle | Résultat de référence |
|---|---|
| Darwin ARM64 natif et x86_64 sous Rosetta | Par architecture, 12 tests de service et 1 test de refus d’allocation. Chaque test de sérialisabilité exerce 70 ordonnancements pour chacun des deux secteurs. |
| T1 et T2 | 23 contre-exemples T1 rejoués par architecture. 62 tests de bibliothèque et 9 tests d’intégration T2 par architecture. Empreintes des deux archives historiques relues. |
| 6F et 6F.1 | Vérification hors ligne de 38 cellules fonctionnelles et de 22 contrôles de référence 6F. Pour 6F.1, 10 démarrages archivés, 40 416 interruptions, 647 075 traductions et 210 WAIT. Les essais T3 entrent séparément dans la nouvelle archive. |
| Contrat public | Registre validé avec 207 entrées, 17 domaines, 48 sélecteurs et 12 paires de fiches. Le service historique sans extension compile également pour les deux cibles nues. |

Les plafonds de décisions, de déclarations et d’opérations sont des quotas administratifs du profil expérimental. Le constructeur de l’arbitre accepte des valeurs différentes. Leur exposition à un administrateur et la qualification à plus grande échelle restent ouvertes. Le profil invité admet deux sessions explicites et un délégué file-v2. La campagne à seize titulaires porte sur l’arbitre hôte. Les 48 octets par fragment relèvent du format du message. Les budgets CoW du moteur relèvent de son implémentation. La mise à l’échelle et la sauvegarde de 4 Mio requièrent des essais distincts.

Sur une construction intermédiaire ArmVirt de T3, après 20 copies, l’écriture, la suppression de récupération et la création suivante ont chacune rendu FULL (23). Le lecteur P9 a vérifié les deux ancres et le contenu confirmé du volume conservé. Cette observation est archivée séparément des 21 démarrages du service T3 et des deux témoins historiques recompilés. [Contre-exemple de saturation](evidence/enospc-armvirt-preliminaire.zip)

[Autorité](../../../../novaOS/user/novafs/transactions.rs) · [Admission par le service](../../../../novaOS/user/novafs/files/transactions.rs) · [SDK natif](../../../../novaOS/libs/nova-system/src/files/transactions.rs) · [Archive publique vérifiable](evidence/qualification-t3.zip)

## Résultat de la campagne archivée

Sur 23 démarrages, 21 ont exercé le service T3. Les deux témoins ont utilisé les profils 6F ArmVirt et 6F.1 Q35 recompilés sans extension, sur secteurs de 512 octets. Le lecteur P9 indépendant a relu les 23 volumes après arrêt. Sur Q35, la relecture des traces dénombre 59 281 interruptions, 872 093 traductions et 252 complétions WAIT. Sur ArmVirt, elle confirme 77 retraits de mappings de stockage. Les compteurs des supports protégés sont restés à zéro dans les intervalles instrumentés. Les quatre volumes saturés ont refusé l’écriture suivante. Une suppression suivie d’une création a récupéré de l’espace dans 3 de ces quatre cellules finales. ArmVirt en secteurs de 512 octets a reproduit FULL (23) sur la suppression et sur la création.

Le contre-exemple ArmVirt préliminaire conserve le volume, le journal et l’empreinte de son noyau. L’archive binaire privée conserve les dix noyaux des profils finaux et leurs supports de démarrage. Le noyau intermédiaire lui-même reste indisponible.

[Résultat de la relecture indépendante](evidence/verification.json) · [Empreintes des archives](evidence/SHA256SUMS)
