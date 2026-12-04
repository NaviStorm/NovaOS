# Ethernet actif sur Q35 · 4 décembre 2026

[English](ethernet.en.md) · [Candidat passif](README.md) · [Reproduction](reproduire.md) · [Captures et journaux](ethernet.zip) · [Empreintes](SHA256SUMS)

**Les 13 démarrages satisfont les critères de leur scénario.** Le banc a enregistré 3 100 trames dans les deux sens, dont 3 088 dans les deux scénarios de flux. Sept démarrages se terminent par un succès du noyau, dont la faute confinée à un domaine. Les six autres se terminent par le refus prévu. La relecture obligatoire `--exiger-reseau` réussit. Le même contrôle sur le dossier passif seul échoue avec « Qualification Ethernet active du candidat manquante ».

Les deux refus initiaux de la revue automatique sont consignés dans le [rapport antérieur](https://github.com/NaviStorm/NovaOS/blob/9db7a566ff6e68559ab3e8327963f3ee16e10a9e/novaOS/docs/validation/v025-bar-vtd-natif/README.md). La MOE a ensuite autorisé explicitement le 82574L émulé. La revue a admis cette exécution confinée. Aucun droit physique supplémentaire. A8 réseau physique reste fermé.

## Périmètre et identité

Le banc a exécuté `lot_ethernet.py --double` depuis `9db7a566ff6e68559ab3e8327963f3ee16e10a9e`, avec le code invité de `a4a9094a6086d0369de7c32775207c762195e954`. QEMU 11.1.4, Q35 TCG x86_64, un vCPU, 384 Mio, VT-d et remappage des interruptions, Rust 1.99.1, Limine 10.8.5. Les changements de ce complément concernent la relecture, les preuves et la documentation.

| Objet | SHA-256 |
|---|---|
| ELF du banc avec symboles de l’observateur | `9561731ba708e99e69c98c87f3a266890beb938107594f62667f9c5a2a3acd91` |
| ELF chargé, identique sur les 13 démarrages | `61a2abc5084314b05b7949c562f75255dcb0852bf847b173ff22d7dc6629f26f` |
| Support virtuel commun aux deux scénarios de flux | `5b9f347391a8cbb1ba6e7f03138ad4d6952f2f6cf56f61da2edaa8f1a5ac77fc` |
| Image USB passive conservée, relue intégralement, 4 005 560 320 octets | `dce5dc0ee6d942842de2b1609fdb1db7822fd22ac038eff879d1191deba56c17` |

Le profil actif est un binaire de laboratoire distinct. La seule mise à jour du manifeste passif indique que les preuves réseau sont jointes. Les qualifications passives Q35, ArmVirt et d’affichage ont été relues sur archives. Aucun nouveau démarrage physique.

## Mesures des deux charges

Dans chaque dossier de flux, `ethernet.pcap` observe les deux sens avant perte. `livraison.pcap` enregistre uniquement les émissions de NovaOS effectivement remises au pair après filtrage. Les autres profils sans pertes programmées rapprochent la capture QEMU du journal indépendant du pair dans `controle.json`. Les indices TX commencent à 1. Le vérificateur compare ordre, octets, empreinte des longueurs et contenus, descripteurs terminés et réponses recalculées. Il ne soustrait jamais des dates issues de deux horloges différentes.

| Mesure | [Référence relue](../v025-geometrie-ecam/ethernet.zip) | Nouvelle exécution `suite` | Nouvelle exécution `prolonge` |
|---|---:|---:|---:|
| Total bidirectionnel | 930 | 930 | 2 158 |
| NovaOS émises / livrées | 611 / 608 | 611 / 608 | 1 516 / 1 512 |
| Vers NovaOS | 319 | 319 | 642 |
| TX écartées | 7, 8, 25 | 7, 8, 25 | 7, 8, 30, 38 |
| Première à dernière trame, horloge monotone du pair (ms) | 142 270 | 142 338 | 157 461 |
| Reprise TCP IPv4 / IPv6 mesurée par le pair (ms) | 2 439 / sans objet | 2 444 / sans objet | 2 860 / 2 657 |
| Délai avant réutilisation du tuple (ms) | 124 031 | 124 009 | 124 005 |

Le banc a relu les octets historiques et reproduit les échanges avec de nouveaux identifiants. En relisant les seuls horodatages QEMU, la copie exacte de TX 25 parvient au pair au rang TX 161 après 2 443 963 µs. En charge prolongée, TX 30 puis 38 réapparaissent aux rangs 241 et 242 après respectivement 2 860 164 et 2 658 384 µs. Les deux autres pertes de chaque charge concernent le renouvellement DHCPv4 et DHCPv6.

* Le pilote, le service Ethernet, le client réseau et les deux applications SDK ont cinq PID Ring 3 distincts et cinq sorties zéro dans chaque scénario. UDP, résolution locale, renouvellement, réattribution à T2 et refus après expiration passent par le code invité. Le scénario prolongé vérifie le passage aux serveurs autorisés `192.0.2.5` et `fe80::5`, la sonde SLAAC, une seconde annonce concordante, l’échange hors préfixe puis le retrait de la route.
* En charge prolongée, 96 tours TCP IPv4 et 504 tours IPv6 aboutissent. Les quatre flux entrants IPv6 renvoient respectivement 5 266, 1 592, 1 475 et 2 993 octets de charge variable. La graine de test figure dans le journal. Deux connexions progressent avec des échéances indépendantes. Quand le quota de deux est plein, le troisième SYN ne crée aucune connexion. Une nouvelle tentative aboutit après libération. Le tuple précédent reste indisponible lors de la sonde anticipée. Aucun doublon en attente de réponse observé dans cette exécution. Le modèle hôte exerce ce cas.
* Ces durées mesurent deux exécutions instrumentées avec pertes et attentes volontaires. Elles excluent l’attente finale d’expiration après le dernier paquet. Elles ne caractérisent ni le débit maximal ni une disponibilité de longue durée.

## Retrait et confinement

| Scénarios | Preuve observée |
|---|---|
| `suite`, `prolonge` | Respectivement 1 135 et 2 378 remappages de la route Ethernet. Retour des crédits TX/RX, fermeture du port, invalidations, disparition du contexte et de la route IRQ, FSTS nul. Huit pages réallouées au CPU avec marques distinctes et reste nul, contrôlées par QMP |
| `icmp`, `udp4`, `msix` | Un aller-retour par scénario, huit pages réemployées après retrait à chaque fois |
| `multi-icmp` | Deux incarnations, domaines 1 puis 3, deux échanges ICMP et deux restitutions de huit pages. Le domaine bloc garde sa route et poursuit ses lectures pendant le retrait indépendant |
| `multi-faute` | Faute DMA du RID 0038 à l’IOVA 0x10000, cause 6. Domaine Ethernet en quarantaine, aucun réemploi. Le témoin bloc continue. Le succès terminal valide ce confinement |
| `dmafaute` | Faute VT-d corroborée à l’IOVA 0x5000, même RID et cause. Aucun trafic, route retirée, aucun réemploi |
| `irqinattendue`, `piloteperdu` | Interruption hors session sans notification, ou perte du pilote après un échange. Masquage, invalidation des interruptions, quarantaine et aucune restitution |
| `sata`, `nvme`, `xhci` | Refus pour AHCI hérité actif ou propriété non remise. Aucun paquet ni changement des commandes PCI et de l’état protégé contrôlé |

Sur les 13 intervalles instrumentés, le témoin interne reste identique, avec zéro lecture, écriture ou FLUSH observé. Dans les deux essais à domaines séparés, le disque de données jetable en lecture seule totalise respectivement 271 et 4 lectures, zéro écriture et aucun FLUSH supplémentaire. Les compteurs du support de démarrage y sont stables. Ces témoins ne permettent aucune conclusion sur les E/S d’un firmware physique.

Le banc détient le verrou partagé pendant chaque démarrage. Il impose le confinement macOS avec refus des sockets IP et des périphériques disque physiques. QEMU hérite d’un unique lien Ethernet privé AF_UNIX. Aucun TAP, pont ou accès Internet. Une copie inactive 5M a servi aux 13 démarrages. `ovmf.json` relie les empreintes successives, les bases PK, KEK, db et dbx contrôlées avant et après chaque démarrage, les deux initialisations admises (`certdb=04000000`, `VendorKeysNv=01`), le retrait final et la libération du verrou. Les originaux sont intacts.

## Relecture et limites

Le [contrôle renforcé](../../../tests/vtd_natif/verifier_double.py) couvre chaque profil. Les 319 altérations individuelles des réponses de la nouvelle suite courte et une substitution sur les deux témoins sont rejetées. Les 19 tests Python passent, dont les contre-épreuves de livraison, de confinement et de séparation des titulaires. Sur Darwin ARM64 natif et x86_64 sous Rosetta, 57 tests des services, 14 des pilotes et 15 du transport TCP passent par architecture. Le rejeu des 930 trames dans les deux sens de la garde et les trois graines en mémoire concordent avec les [résultats hôtes](hotes-bar.json). Les 48 sélecteurs ABI sont préservés. La bannière interne reste en v0.20.0 conformément à la version des sources. Le mandat v0.25.0 ne change aucune version officielle.

Le pair unique joue plusieurs rôles sur le segment fermé. Il n’établit ni l’authenticité d’un routeur réel ni la détection générale des doublons sur un LAN. ALX B0 et Intel TGP restent couverts par les modèles hôtes. L’admission physique des BAR, des unités VT-d et de la remise des ressources reste à établir séparément. Maintenir la branche hors de `main` en attendant la validation MOE et les essais passifs des deux PC.
