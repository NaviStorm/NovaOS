# NovaOS v0.25.0 · BAR sans base, lecture passive VT-d et Spleen 8 × 16

[English](README.en.md) · [Lecture PCI et limites](attribution.fr.md) · [Comparaison visuelle](console.md) · [Ethernet Q35](ethernet.fr.md) · [Reproduction](reproduire.md) · [Empreintes](SHA256SUMS) · [Wi-Fi](../v025-vsec-vtd/wifi.md) · [Sources](references.md)

**Décision proposée le 4 décembre 2026.** Soumettre le candidat passif commun à la MOE. Conserver `main` à `590cf1f995b1af25fe8664a7c5055890a8f94371`. La dérogation MSI permet le développement. La fusion attend la validation physique des deux ordinateurs et la décision MOE. A8 réseau physique reste fermé.

## Candidat

| Élément | Valeur |
|---|---|
| Branche et base | `codex/v025-ethernet-physique-integre`, base `7519a84198d2c2dd4ed4d68bd4187e4afd8c27bc` |
| Code qualifié | [`d137eb963b5b7080daa928e08e174b5d82949894`](https://github.com/NaviStorm/NovaOS/commit/d137eb963b5b7080daa928e08e174b5d82949894) |
| Archive privée relative au parent de OS | `OS-archives/v025-bar-inactives/novaos-passif.img` |
| Fichier brut x86_64 | 4 005 560 320 octets |
| SHA-256 intégral | `bbc3949a1d737a494e2404e037a4f2a96656c1c4b0f7627ff274ecb54e1969e7` |
| Contrôles | Deux constructions distinctes du chargeur et des composants. Quatre fichiers identiques, comparaison intégrale des deux images par `cmp`, double empreinte, relecture de l'archive. [Manifeste](qualification.json) |
| Menu | Diagnostic passif par défaut après 8 s, collecte QR sur choix explicite. Même noyau, option `sans-qr` sur la première entrée. |

L'archive clairsemée de l'image seule occupe 16 864 Kio alloués au relevé. Seule la longueur logique identifie la capacité cible. Elle reste indispensable aux deux essais et aux comparaisons jusqu'à remplacement validé. Aucune VM permanente n'en dépend. Une reconstruction supplémentaire après correction MSI-X donne [les quatre mêmes fichiers](passif-apres-msix.txt). Aucun support physique préparé.

## Décision du lecteur

Le [relevé physique précédent](../qualifications-demarrage.md) concerne `9ea4c34f…`. Les deux entrées Dynabook franchissent SR-IOV et DevIdle, puis échouent sur le BAR0 de 00:15.0, avec 0/4 DRHD admises. Le nouveau lecteur distingue la base non assignée du décodage actif. Il peut poursuivre l'inventaire CPU en conservant toute l'exclusion EFI, sous les [conditions vérifiées](attribution.fr.md). BME reste indépendant. Le titre doit provenir du même démarrage. Aucun des deux PC n'a encore validé ce candidat.

Aucun droit ajouté au noyau ou aux applications. Le relevé du lecteur reste interne au noyau. Les 48 sélecteurs, les contrats IPC, les versions, les baux matériels et le refus physique restent inchangés. Le profil Ethernet actif a sa propre image de laboratoire.

## Qualification rejouée

| Périmètre | Résultat et preuve |
|---|---|
| Darwin ARM64 et x86_64 sous Rosetta | Par architecture, 62 tests Rust de remise, photo, MMIO, registres, parcours et héritage, tests EFI C, 3 tests console. Générateur ABI conforme et 48 sélecteurs. [Journaux](traces.zip) |
| PCI, MCFG, SPI | Deux populations de 16 et 21 fonctions. Géométrie partielle, retour dans la chaîne, mono/multifonction, BAR, EFI/PI, contrôles négatifs de titres et de retrait. 24 mutations VF nommées, variations de chaque mot, collisions, cas tronqués et différentiel ancien/nouveau. [Provenance](population.md)  DevIdle et DVSEC, 26 entrées négatives nommées, changements et disparition. [Différentiel](hotes-bar.json) |
| VT-d simulé | Les deux parcours complétés atteignent les 2 et 4 DRHD, unité Ethernet en premier. 5 951 et 12 643 retraits dans les parcours nominaux. Zones interdites et pointeurs témoins intacts. Les registres manquants ont été simulés. |
| Q35 passif | 9/9 verdicts attendus sur le candidat. STANDARD et QR, mémoire fragmentée et haute, 1/2/4/6/8 vCPU, IDs 0/2/4/6 et 0/1/2/4/5/6, xAPIC et x2APIC à huit. Les configurations sont complémentaires. Chaque démarrage rapporte 9 fonctions, 738 retraits vérifiés, zéro incertain, aucun pilote et refus du décodeur VT-d indépendant absent. |
| R02 et HHDM | Le témoin historique fragmenté reproduit Occupied. Avec le même ELF candidat et deux chargeurs de contrôle, l'ancien calcul reproduit [Missing à ffff800100000000](hhdm-ancienne.png). La correction couvre la feuille de 2 Mio à 4 Gio et atteint le verdict en [Full HD](hhdm-corrigee.png) et [1024×768](hhdm-compacte.png). [Marches des tables et variations de placement](comparaison.json) |
| Console et QR | Concordance des pixels contrôlés sur les neuf écrans terminaux Q35 à 2048×2048 et les zones HHDM vérifiées. Full HD à 213×60 cellules, pied compris. Reconstructions optiques QR normale, fragmentée et haute, chacune sur 13 pages pour 6 166 octets. |
| Supports passifs | Intégrité des fichiers USB et témoins SATA/NVMe contrôlée. Compteurs inchangés sur l'intervalle instrumenté, zéro écriture et captures Ethernet vides. Les lectures de chargement précèdent cet intervalle. |
| ArmVirt/GICv2 | Prévol GIC, rendez-vous et code en lecture seule sur 1/2/4/8 CPU. Cette non-régression SMP ne qualifie aucun contrôleur Intel sous ARM. |
| Acteurs et réseau | [Sonde Ring 3](acteurs.json) avec les deux pilotes du candidat, 6 cas valides et 8 refus attendus sur modèles. [Campagne Q35 distincte, mesures et limites](ethernet.fr.md). |
| Magasins | Verrou partagé. Une copie inactive par campagne et profil, contrôle des bases avant et après chaque démarrage, retrait des copies et vérification des originaux. Secure Boot actif, UTM et essais physiques non exécutés. |

Un premier test de la nouvelle fixture a échoué sur un codage erroné de sa classe PCI. Les suites indiquées ont été exécutées après correction. Les trois dossiers antérieurs BAR, SR-IOV et VSEC ont aussi été relus. L'interruption initiale du banc Ethernet, puis le refus réel du retrait MSI-X sont séparés de la qualification finale. Le [dossier du refus](retrait-msix.md) conserve la cause observée, les limites de son attribution et le nouveau contrôle. Aucun essai actif sur PC, aucune écriture NOVALOGS. L'[audit post-quantique](../../reconciliation-v0300/cryptographie/README.md) et la [feuille de route](../../reconciliation-v0300/proposition.md) sont distincts du candidat. La refonte attend la MOE.

## Relevé demandé après accord pour le passif

Après accord distinct pour le passif, vérifier le SHA-256 source, la capacité et l'identité de la clé dédiée. Conserver les réglages et clés du PC. Sur MSI GE62 6QC et Dynabook TECRA A50-J, démarrer ponctuellement les entrées STANDARD puis QR, noter le choix à chaque fois. Photographier les pages utiles. Conserver toutes les pages QR si la synthèse est insuffisante. Relever CPU, résolution, grille, texte du verdict, premier obstacle, BDF, commande, état des BAR, PM, titre EFI retenu, décodeurs, DRHD et compteurs de retrait. Sur le Dynabook, vérifier en particulier 00:15.0 puis 00:15.2, sans supposer la présence du titre. Sur le MSI, signaler toute variante inconnue. Sur les deux, relever FED91000 en priorité si attribuée puis chaque autre unité et ses cinq registres disponibles. Ne jamais compléter avec les valeurs simulées. Documenter les contrôles omis, l'extinction et le retour éventuel au système habituel.

Exiger l'absence de R02, zéro pilote, zéro retrait incertain et la lisibilité du motif. Un refus motivé peut valider le diagnostic. L'admission d'une unité demande séparément une route, un propriétaire, des exclusions concordantes, des lectures stables et une dépose vérifiée. Arrêter en cas d'écart. Ni le succès du diagnostic ni les résultats du 82574L ne permettent l'activation physique.
