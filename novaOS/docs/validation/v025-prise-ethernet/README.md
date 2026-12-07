# NovaOS v0.25.0 · Prise et retrait Ethernet

[English](README.en.md) · [Droits par contrôleur](droits.md) · [Premier échange soumis à la MOE](premier-echange.md) · [Reproduction](reproduire.md) · [Empreintes](SHA256SUMS)

**A8 fermé. Aucun des deux PC ne peut encore émettre sous cette autorité.** Le gestionnaire contrôle le périmètre partagé, le dernier accès avant activation du bus et la restitution. Les pilotes isolés exécutent la prise et l’arrêt contre un modèle. Le seul chemin éprouvé avec un périphérique qui effectue réellement des transferts dans la VM est le 82574L émulé. Aucune transmission physique, aucune écriture de périphérique physique, aucune intégration dans main.

Sources du lot `2307d09eae04ddf72c088a7e68754e51490bcb6f`. L’image x86_64 passive `OS-archives/v025-prise-ethernet/novaos-passif.img` mesure 4 005 560 320 octets. Deux constructions comparées octet par octet et copie archivée relue. SHA-256 intégral `62f6a8ee7a571d38c8508b6246d63b48861ced55038faeca9c8d7bfd155c7d1c`. Les trois modes sur chacun des deux PC restent à valider avant fusion. Les six succès physiques R05 concernent l’image antérieure.

## Ce qui change

* À l’installation, la garde lie l’unité à ses capacités propres, aux identités PCI et aux sources DMA/IRQ. Un changement du périmètre commun interdit de continuer sur cette base. L’admission à froid reste restrictive en présence de ponts et réservations firmware. Le dernier contrôle BME du profil Q35 vérifie sous verrou le jeton, le domaine, les tables et la route de l’interruption. Toute incertitude empêche la restitution normale.
* La sélection par famille et révision reste en espace utilisateur. Le [courtier](../../../user/ethernet-pci/prise.rs) vérifie la propriété avant et après engagement. Une lecture ALX inchangée pouvait valider à tort la prise. La transition masquée doit maintenant être observée. Le pilote ne choisit ni le registre ni les pages.
* Le retrait confondait les réceptions réarmées et des prêts perdus. Le pilote rend deux compteurs absolus après arrêt. Le gestionnaire vérifie indépendamment son registre, les droits retirés et les purges. Le moindre écart impose la quarantaine. [Tests de prise et de perte de garde](../../../tests/ethernet_pci/test_prise.rs) et [tests du périmètre](../../../boot/diagnostic-5u/garde.rs). Les 48 sélecteurs restent inchangés.

## Qualification du lot

| Exécution | Résultat et portée |
|---|---|
| [Hôtes](tests-hotes.txt) | Darwin ARM64 natif et x86_64 Rosetta, chacun 38 tests VT-d et 17 tests pilotes réussis. 25 contrôles Python du banc et test séparé du comparateur PCAP sur trames synthétiques. Lors de la mise au point, correction de l’attendu de la fixture graphique MSI à 39 bits. Le critère matériel reste inchangé. |
| [Pilotes Ring 3 Q35](acteurs.json) | Sonde historique identifiée dans la trace, exécutables pilotes du lot. Trois profils × deux transports, 288 trames de modèle par parcours. Huit refus attendus avec fermeture des droits. Les copies CPU ne mesurent ni la liaison PHY ni le drainage d’une carte. |
| [Q35 passif et ArmVirt](qualification.json) | Dix verdicts passifs Q35, 738 retraits chacun. STANDARD, QR compressé et brut, mémoire haute et fragmentée, APIC contigus et discontinus, 1/2/4/6/8 CPU selon le cas. Témoin R02 supplémentaire. ArmVirt/GICv2 réussit les quatre rendez-vous à 1/2/4/8 CPU. Ce dernier contrôle porte sur le démarrage. |
| [HHDM](comparaison.json), [pile](pile.txt), [R05](horloge.txt) | Trois variantes HHDM rejouées. Rejeu déterministe R05 sur les deux ISA hôtes, ancien refus puis 4 999 retraits terminés. Horloge simulée. Les preuves des trois anciens noyaux et les [photos R05](../v025-r05-msi/physique.md) restent historiques. |
| [Ethernet Q35](ethernet.zip) | 13 scénarios isolés contrôlés par `--exiger-reseau`. ICMP, UDP, MSI-X, deux charges, multi-ICMP, faute partagée, faute DMA, IRQ inattendue, perte du pilote, refus SATA/NVMe/xHCI. Contrôle des retraits, du réemploi ou de la rétention et des témoins selon le scénario. Aucun nouveau protocole. |
| [NOVALOGS](novalogs-relecture.txt) | Relecture hors ligne des huit démarrages v2 archivés, commandes BOT, intégrité et secours QR. Aucun nouveau reçu, démarrage USB actif ou droit physique. |

Le [vérificateur](verification.txt) rapproche les captures émises et livrées. Sur la [charge prolongée](mesures-reseau.json), 2 153 trames en 157 295 ms, dont 642 vers l’invité et 1 511 émises. Le pair en reçoit 1 507 après quatre pertes injectées. Reprises IPv4 et IPv6 en 2 858 et 2 659 ms. La suite courte courante compte 931 trames, la référence relue 930. Ces durées incluent des attentes provoquées et ne prédisent aucun débit matériel.

Le noyau actif distinct a été reconstruit et comparé après retrait des symboles comme au démarrage. SHA-256 `0215ae94e75b2ef2983e08958855106c863e7418177e57b5c63fe46cb43eca86`. Les charges instrumentées distinguent les captures émises et livrées. Les campagnes ont utilisé le verrou partagé et des copies de magasins inactifs. Voir les [traces](traces.zip) et les manifestes de chaque banc. Originaux préservés, bases de confiance contrôlées et copies retirées. Les preuves publiques excluent les originaux privés.

## Chemin critique

1. Obtenir une remise vérifiable de toute la portée de FED91000. Sur le Dynabook, traiter la racine héritée, l’agent de gestion et le PHY. Sur le MSI, prouver le chemin sans contournement P2P malgré ACS inactif et le veto GM107, ou maîtriser tout le groupe. Les [six observations](unites.json) ne prouvent aucune de ces conditions. BME était déjà positionné sur les deux cartes.
2. Raccorder cette preuve et les opérations bornées de registres au courtier matériel ALX/TGP. Le fournisseur actuel est celui du modèle. Prouver l’arrêt, le retrait IRQ et la non-réutilisation en cas de doute avant d’envisager un envoi. Un profil de laboratoire ou une adresse DMAR ne remplace pas le propriétaire.
3. Soumettre la remise et le premier échange à décision MOE. La procédure impose une capture indépendante, un défi frais, les compteurs des deux sens et une preuve d’arrêt. Aucun essai actif proposé tant que les deux premières conditions manquent.
