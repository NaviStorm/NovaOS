# Qualification des pilotes Ethernet PCI · 30 novembre 2026

**Résultat.** La même image Live x86_64 sélectionne deux familles de pilotes Rust. Les ELF de l’image ont échangé des trames via le port Ethernet v1 en laboratoire. Le 82574L bénéficie d’un essai supplémentaire contre l’implémentation indépendante de QEMU. Le Killer E2400 B0 et l’I219-V13 TGP disposent de preuves sur modèle. La recommandation MOE est de maintenir A8 fermé pour le réseau physique. [English](README.en.md) · [Périmètre des pilotes](../../ethernet-physique/README.md) · [Conditions A8](../../ethernet-physique/a8.md)

## Artefact exact

| Livrable | SHA-256 |
|---|---|
| Image GPT 68 Mio, 71 303 168 octets | `298759e59200a6e616203918eadbba65a03a8436f1c9051e95658f779f62403d` |
| Même image compressée | `24b37ee7d077667db0c502751884b5b326b2b09d497f87b9270c64793a0d7a77` |
| `EFI/BOOT/BOOTX64.EFI` | `534af5bff075acdf191d0306d1ccb8da2503341fc04439745b1c757f47770039` |
| ELF ALX, 33 256 octets | `32317b0abb4a807dadbe0e295fbf1f06ee2c6a2ef651833d96752690d68e72c9` |
| ELF e1000e, 33 256 octets | `8a25e4d10449d9bc859250b39cf89ac0233e01b1157212aa0eb760da7c562723` |

Deux constructions en répertoires neufs donnent les mêmes octets. La relecture retrouve l’ESP NOVAOS, le PE amovible et ses licences, ainsi que les 24 fichiers préalloués vides de NOVALOGS. La signature interne des manifestes et des paquets utilise les vecteurs publics de laboratoire. L’image sert à reproduire cette qualification, avec une sélection passive en EFI. Le lancement Ring 3 emploie le noyau du banc et charge exactement les mêmes ELF. [Télécharger l’image](novaos-ethernet-x86_64-68mio.img.gz) · [Manifeste](image.json) · [Empreintes des preuves](SHA256SUMS)

## Mesures et portée

| Essai | Résultat observé | Limite |
|---|---|---|
| Tables Linux et catalogue signé | 113 identifiants e1000e et 7 ALX. Les 10 couples produit/révision implémentés correspondent aux manifestes. Les autres restent inactifs. | Trois chemins de profil. La sélection seule ne qualifie pas les variantes apparentées. |
| Darwin ARM64 natif et x86_64 Rosetta | 11 tests de pilote et 11 tests EFI par architecture. 520 TX/RX par profil et architecture. Couverture des tours d’anneau, saturation, relecture ancienne, writeback étranger, droits, identité PHY, errata, erreur RX et révocation. | Mémoire hôte et représentations de descripteurs. |
| Q35, quatre processus Ring 3 | Trois profils × deux transports, 288 aller-retours par cas, soit 1 728. Huit injections refusées, canaux dérivés inutilisables, restitution CPU vérifiée. Le lot complet dure 5,176 s. | Courtier et périphérique modélisés. Les huit injections couvrent révision, identité PCI/PHY, propriété, séquence, cause IRQ, remise incomplète et délai de liaison. |
| Q35, 82574L émulé et pair privé | 36 trames TX et 36 RX, 28 332 octets par sens, 60 ou 1 514 octets. Le PCAP confirme les octets retournés par le pair. 221 messages du canal privé, 0,8506 s cumulées dans le traitement du courtier. Intervalles TX/réponse du PCAP min./médiane/max. 42/79/130 µs. | Un seul passage en TCG. Ces intervalles mesurent la réponse du pair au point de capture. Le transfert s’appuie sur le courtier QTest du banc. |
| Mémoire et VT-d | ALX réserve 259 pages de 4 Kio (1 036 Kio), Intel 258 (1 032 Kio). Sur 82574L, trois relectures des tables ont retrouvé 128 pages TX en lecture, 128 RX en écriture et deux pages d’anneaux mixtes. Le domaine SATA 2 reste fermé, son empreinte est identique. Huit tampons RX restent offerts à la fermeture, les 258 pages sont retenues jusqu’à destruction de la VM. | Les 8 ou 11 pages IPC dépendent du transport. Aucun réemploi de ces pages DMA ni trafic simultané SATA n’est qualifié. |
| 82574L à froid | Une trame de 114 octets par sens, relance PHY effective, ICR `0x80000083`, transitions INTx et reset local du MAC observés. Zéro lecture, écriture ou FLUSH SATA pendant le test du pilote. | Modèle QEMU, vCPU inerte pour ce test. Une transition de ligne INTx ne prouve pas sa livraison à un gestionnaire physique. MSI remappé vérifié sur modèle uniquement, MSI-X refusé. |
| VirtIO-net Q35 et ArmVirt | 14 parcours, sept par architecture. Ethernet v1 historique, ARP/NDP et ICMP, IPv4/IPv6, TCP4/TCP6, UDP, configuration et DHCP/DNS. 49 tests hôtes réseau par architecture en complément. Captures relues hors VM. | Q35 conserve son disque témoin intact. ArmVirt relit le volume témoin à l’identique. Les profils ARM qui comptent les lectures en enregistrent 448, 513 ou 525, avec zéro écriture. |
| ABI | Registre généré cohérent, 48 sélecteurs, 9 tests de registre réussis avec Apple Clang. | Un premier passage avec LLVM Homebrew 23 a échoué sur les en-têtes C++ Darwin utilisés en mode freestanding. Apple Clang 21 a compilé les mêmes tests pour les deux cibles. |

Sur un même démarrage de l’image, OVMF a présenté deux contrôleurs Intel. Le diagnostic a sélectionné le 82574L `8086:10d3` et refusé le 82540EM `8086:100e` avec « profil inconnu ». Il a terminé son inventaire. Le PCAP du second contrôleur contient zéro trame depuis le reset. [Journal et compteurs](efi/deux-familles.json) · [Capture du contrôleur refusé](efi/hors-famille.pcap.gz)

Le modèle QEMU a révélé deux divergences concrètes. Le 82574L exige l’activation du format RX étendu correspondant au writeback décodé. Il peut lever TXQE avec TXDW. Le pilote sélectionne le bon format et n’accorde le crédit TX qu’après validation de DD et du descripteur attendu. Les parcours Ring 3 et les PCAP ci-dessus ont été produits après correction. [Résultats Ring 3](modeles/invite.json) · [82574L dans l’invité](82574/integre.json) · [Capture du pair](82574/integre.pcap.gz) · [82574L à froid](82574/froid.json) · [Non-régression](virtio/resultats.json)

## Secure Boot, admission et repli

| Politique OVMF Q35 | PE | Observation indépendante |
|---|---|---|
| Secure Boot inactif | Annoncé dans le manifeste de l’image | Sélection 82574L, activation refusée, inventaire achevé et HLT. Une signature de manifeste ALX altérée ou un paquet Intel altéré donnent chacun le refus interne 6 et HLT. |
| Secure Boot actif, magasin 5O d’origine | Même PE intact | `Access Denied` sur l’USB, tentative SATA, aucune option admise. Le premier EFI NovaOS n’est pas entré. |
| Secure Boot actif, copie contenant sa seule empreinte Authenticode | Même PE intact | EFI admis, Secure Boot actif affiché, signatures internes vérifiées, profil sélectionné, activation refusée, inventaire achevé, HLT observé. |
| Même copie | Un octet modifié dans la signature ALX embarquée | L’empreinte Authenticode change. `Access Denied` avant l’entrée EFI, tentative SATA et absence d’option admise. |

L’unique empreinte ajoutée à `db` est `db41cef3751a9e5aa95be7c6fbc09192b0ed4ddea72f684a0f0809d2136f5ff8`. Les six variables du magasin ont été comparées, métadonnées comprises. Dans la copie de 540 672 octets, la représentation diffère sur 189 octets. Le seul changement de politique est l’ajout de cette entrée SHA-256. Les données, attributs et horodatages de `PK`, `KEK` et `dbx` sont identiques. Les quatre bases de politique ont aussi été relues après chaque démarrage. L’original compressé 5O a conservé son empreinte. La copie de flash de travail est jetable. [Comparaison et résultats](efi/secure-boot.json) · [Refus avec la base d’origine](efi/secure-initial-refus.txt) · [Refus de substitution](efi/secure-modifie-refus.txt)

Dans les deux modes admis, le firmware a lu le SATA six fois (4 608 octets) avant l’entrée du diagnostic. Entre l’entrée et l’arrêt, le compteur reste identique et aucune opération SATA, USB, Ethernet ou écriture PCI/VT-d n’apparaît parmi les événements instrumentés. Six écritures APM des services firmware ont été observées dans cet intervalle STANDARD. Chacun des deux refus par Secure Boot entraîne **58 lectures SATA, 46 592 octets, zéro écriture** pendant le repli firmware. Le canari reste intact. Ce sont des mesures QEMU. Les clés d’usine du MSI et du Dynabook, le confinement DMA avant chargement et l’absence d’E/S sur ces PC restent à qualifier. [Démarrage STANDARD](efi/live.json) · [Refus internes](efi/refus.json) · [Compteurs du repli](efi/secure-modifie-qmp.jsonl.gz)

## Reproduction

Depuis la racine du dépôt, la vérification hors VM ci-dessous relit l’image, ses paquets, les empreintes, les PCAP et les compteurs QMP. Les outils de l’hôte comprennent Python, tcpdump et, pour reconstruire, Rust stable 1.99.1, les cibles Darwin/ELF/UEFI et QEMU 11.1.3. Les sources Linux restent en lecture seule. La campagne utilise un unique espace sous OS-build et le verrou QEMU du projet. Les sorties de chaque étape exigent un répertoire neuf. [Commandes exécutables FR/EN](../../ethernet-physique/reproduction.md)

```sh
python3 -B novaOS/tests/ethernet_pci/preuves.py
```

La référence de construction privée des noyaux des pilotes est `48f4367cefcf1d483a1f46a85c1c5d679702f85c`. Les quatorze rapports VirtIO donnent cette même révision dans `commit_sources`. Le champ `base` du résumé DHCP/DNS conserve `2fa57e6…`, point de comparaison historique du collecteur. Le noyau livré, l’ABI, le manifeste de version, NovaFS et les profils réseau historiques n’ont reçu aucune modification. Le test du courtier utilise une extraction privée instrumentée du noyau. L’image compressée est la seule image de cette campagne conservée, pour confronter tout contrôle ultérieur à l’artefact exact admis par empreinte. Les résultats, PCAP, témoins et scripts suffisent à reproduire les autres images.

## Clôture du banc

Les intermédiaires propres au mandat ont occupé 3 913 560 Kio alloués (3,73 Gio). Leur répertoire OS-build a été retiré après vérification des 53 fichiers scellés dans l’index Git, des consommateurs et du verrou partagé. La relecture hors VM a ensuite réussi depuis la seule livraison. Le volume interne affichait 522,61 Gio disponibles à l’ouverture, 514,98 Gio avant le nettoyage et 520,55 Gio juste après. Ces mesures APFS incluent les autres activités du volume. Les copies jetables du magasin OVMF ont été retirées. Le magasin 5O publié demeure l’entrée de reproduction.
