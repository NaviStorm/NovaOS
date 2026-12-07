# IPv4/ICMP natif sur Ethernet v1 · v0.25.0

**Q35 x86_64 et ArmVirt AArch64 ont chacun terminé deux échanges Echo.** NovaOS envoie une requête, répond entre-temps à un défi indépendant du pair, puis associe la réponse à sa propre requête. Le chemin fonctionne en PUT/TAKE groupé et en DATA négocié. Les neuf démarrages retenus comprennent également la révocation, le filtre historique et une transaction NovaFS sur NVMe. [Rapport anglais](ipv4-icmp.en.md) · [Résultats numériques](../validation/ipv4-icmp/resultats.json) · [Captures et traces](../validation/ipv4-icmp/preuves.tar.gz)

## Contrat du profil

| | NovaOS | Pair |
|---|---|---|
| IPv4 | `192.0.2.1` | `192.0.2.2` |
| Ethernet | `52:54:00:12:34:56` | `02:4e:56:00:00:01` |

La fonctionnalité Cargo `ipv4-icmp-lab` sélectionne l’EtherType `0x0800` et le pair unicast ci-dessus. Le banc relie la carte à un descripteur de socket UNIX hérité. Le profil Ethernet historique conserve `0x88b5`. Le pilote utilisateur VirtIO-net et le service Ethernet v1 restent responsables du chemin matériel et des crédits. L’acteur IP utilise uniquement les capacités IPC du client Ethernet. La médiation TX vérifie à nouveau le profil sur la copie destinée au périphérique. [Codec](../../user/ethernet/ipv4.rs) · [Session Echo](../../user/ethernet/echo_state.rs) · [Acteur utilisateur](../../user/ethernet/echo.rs)

Le codec valide les deux MAC, les deux adresses IP, la version 4, l’IHL de 5, la longueur totale, un TTL positif, le protocole 1 et les deux sommes de contrôle. La sortie utilise un TTL de 64. Seuls Echo Request et Echo Reply de code 0 sont admis. Les options, le bit de fragmentation réservé, MF et tout décalage de fragment entraînent un refus. DF est facultatif. La MTU IP est de 1 500 octets. Les trames courtes utilisent le bourrage Ethernet nul nécessaire à 60 octets hors FCS.

Le profil suit une demande locale à la fois et peut répondre à un pair pendant cette attente. L’identifiant, la séquence et l’intégralité du contenu doivent correspondre. L’acteur acquitte les tickets TX terminés, rend chaque descripteur RX et ferme la session. Après révocation matérielle, il conserve le résultat TX incertain et vérifie les refus RX et TX. Les identités statiques décrivent le lien privé du banc. Elles ne fournissent pas d’authentification cryptographique. La fonction `network.icmp-echo` est expérimentale. Les sockets publiques, la découverte de voisins, IPv6, UDP et TCP restent hors de cette livraison. [Registre natif](../api-publiques/registre.csv)

## Qualification du 30 novembre 2026

| Invité | Transport | Charge du défi pair | Aller-retour observé au pair | Appels IP / Ethernet / pilote | Pages à l’ouverture / à la publication |
|---|---|---:|---:|---:|---:|
| Q35 x86_64 | PUT/TAKE | 47 octets | 5,361 ms | 85 / 118 / 55 | 300 / 300 |
| ArmVirt AArch64 | PUT/TAKE | 47 octets | 13,379 ms | 84 / 113 / 55 | 300 / 300 |
| Q35 x86_64 | DATA | 1 472 octets | 11,143 ms | 117 / 226 / 136 | 298 / 298 |
| ArmVirt AArch64 | DATA | 1 472 octets | 22,339 ms | 116 / 226 / 136 | 298 / 298 |

Chaque latence est un échantillon entre l’injection du défi et la capture de sa réponse. Les deux charges diffèrent. Les appels couvrent tout le scénario, y compris les refus. Le détail distingue SEND, RECEIVE, PUT, TAKE, découverte de fonctions et autres appels. Les pages de 4 Kio mesurent les cadres du chemin complet par rapport à la base avant ouverture. Les segments chargeables de l’acteur IP occupent 16 045 octets sur x86_64 et 16 288 sur AArch64, soit cinq pages mappées dans chaque cas, hors pile et IPC. [Détail par acteur et empreintes ELF](../validation/ipv4-icmp/resultats.json)

- **Octets et contrôles.** Le pair vérifie les trames émises octet par octet. Un lecteur séparé relit les PCAP et recalcule les sommes. Chaque parcours nominal contient 2 trames invité → pair et 16 dans l’autre sens. Le pilote filtre 2 trames, l’acteur rejette 10 datagrammes incorrects et écarte 2 réponses sans demande correspondante. Il répond à 1 défi et reconnaît 1 réponse. Les 7 soumissions TX hors profil reçoivent un refus avant la première émission. Avant fermeture, le service constate 8 crédits, 2 TX terminés et 14 RX rendus sur 14.
- **Révocation.** Sur chaque ISA, le banc retire le bail juste après la première publication. Le pair observe une seule émission. Le résultat de cette publication reste incertain côté titulaire. Les nouvelles opérations RX/TX échouent. Sur Q35 simple, la complétion VT-d de cookie 3, la racine vide et BME éteint permettent de rendre 27 cadres. Trois pages du contrôleur restent permanentes. Sur ARM, 8 cadres NIC sont rendus et 14 restent en quarantaine. Avec les 9 pages du contrôleur, 23 cadres restent retenus. Le stockage demeure lisible.
- **Stockage.** Sur Q35 simple, les compteurs du disque témoin donnent 0 lecture et 0 écriture, et son SHA-256 reste identique. Sur ArmVirt, la relecture de la région P9 du disque virtuel correspond au témoin. Sur Q35 à deux domaines, la transaction autorisée sur la copie jetable atteint la génération 4. Les baux se chevauchent, les 32 opérations NVMe aboutissent, dont 29 après le retrait du NIC, et le lecteur P9 indépendant confirme le contenu après F2. Le constructeur du banc reprend le comptage des pages d’en-tête ELF du socle actuel dans le profil double historique. Le raccord porte uniquement sur son bilan mémoire.
- **Non-régression.** Dans chaque image historique, 16 trames hors filtre, dont 4 Echo IPv4 valides, sont écartées. Les 16 trames témoins `0x88b5` sont remises au client. Les quatre tests hôtes passent à la fois en Darwin ARM64 natif et en x86_64 sous Rosetta. Ils couvrent le vecteur indépendant, les bornes de MTU, les champs invalides avec sommes correctes, les tampons trop courts, le rejeu et la fermeture.

Les mesures s’appliquent aux modèles QEMU du banc Ethernet qualifié, avec leur version et leur SHA-256 archivés. La révocation en cours de trafic sur Q35 simple et la continuité NVMe sur Q35 double ont chacune leur propre trace. A8 demeure fermé. [Commandes de reproduction et vérification](../validation/ipv4-icmp/README.md)
