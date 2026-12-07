# Registre des qualifications de démarrage UEFI x86_64

### MSI GE62 6QC et Dynabook TECRA A50-J · courtier Ethernet passif du 7 décembre 2026

[Rapport](v025-courtier-passif/physique.md) · [English](v025-courtier-passif/physical.md) · [Preuves](v025-courtier-passif/preuves-physiques.json).
Six succès sur le candidat `0d1b245b`, image `965e8fcc`. STANDARD, QR compressé et QR brut sur les deux PC. Les 53 QR donnent deux paires de rapports identiques. Aucun retrait incertain, aucun pilote actif. Les gardes SMP sont franchies, les compteurs détaillés restent indisponibles.

- Dynabook, PCI 21/21, VT-d 4/4, 8 860 retraits. PI 4097 identifie la fenêtre du pont. Délégation exclusive absente, BAR0 refusé, racine héritée préservée.
- MSI, PCI 16/16, VT-d 2/2, 4 999 retraits. Ancien seuil R05 franchi sur STANDARD. Veto GM107 maintenu.

Intégration soumise à la MOE. A8 physique fermé.

### MSI GE62 6QC et Dynabook TECRA A50-J · remise Ethernet passive du 6 décembre 2026

La MOA valide les six démarrages de `2ad2632e`, commit `03dfee8f`. [53 QR vérifiés](v025-remise-ethernet/physique.md), deux paires identiques. MSI 16/16 PCI, 2/2 DRHD, 4 999 retraits. Dynabook 21/21 PCI, 4/4 DRHD, 8 860 retraits. Zéro retrait incertain, aucun pilote actif. Synchronisation du chemin passif confirmée, effectifs et masques directs absents. [Remise à arbitrer](v025-remise-ethernet/strategie.md). Fusion en attente de décision MOE. A8 fermé.

### MSI GE62 6QC et Dynabook TECRA A50-J · régression R05

| Image | MSI | Dynabook |
|---|---|---|
| [99d5bb00](v025-confinement/README.md) | Trois modes réussis. 996 retraits vérifiés, GM107 bloque les deux unités. | Historique du lot confinement. |
| [66832332](v025-lecture-isolee/README.md) | Trois refus R05 pendant la tâche principale, avant lancement des AP. IMG_5721 en STANDARD. | Trois succès communiqués. Quatre unités attribuées en lecture passive, 8 857 retraits vérifiés en STANDARD. |
| [e4b568fc](v025-r05-msi/physique.md) | IMG_5722 à 5724, trois succès. Seuil historique franchi sur IRQ, 4 999 retraits et 2/2 unités lisibles. Veto GM107 maintenu. | IMG_5725 à 5727, trois succès, 8 857 retraits et 4/4 unités lisibles. |

La MOA valide les six démarrages passifs du correctif. [51 QR vérifiés](v025-r05-msi/controle-photos.md), deux paires identiques. Aucun retrait incertain, zéro pilote actif. La mise en ligne et le retrait des secondaires sont confirmés par le parcours terminal. Les masques du test séparé des travailleurs manquent. Le témoin MSI confirme le mécanisme corrigé. La durée d’IMG_5721 reste incertaine. Relecture complète du support et retour Windows non communiqués. Décision de fusion en attente. A8 fermé.

### MSI GE62 6QC et Dynabook TECRA A50-J · image passive 4f137611

La MOA valide six démarrages de `4f137611c538f00e427e73c88cae11fe36476df90d67fe7eb37d32cd306e4676`, STANDARD et les deux planches QR sur chaque ordinateur. Les quatre [relevés vérifiés](v025-confinement/materiel.md) concordent octet pour octet entre les modes optiques de chaque PC. Aucun retrait incertain ni pilote actif. Relecture intégrale des supports et retour Windows non communiqués.

| Machine | Fonctions | Retraits | Résultat passif |
|---|---:|---:|---|
| MSI | 16 | 996 | Refus GM107 sur les deux unités. Le champ de contrôle ACS précédemment interprété nul sur les ports A110/A113 est inconnu. |
| Dynabook | 21 | 11 384 | Lectures admises sur FED91000, FED84000 et FED85000. FED90000 a refusé une version dont le mot brut manque. |

Seul le commit accepté `ffb8272289813a784238fc5f5bbea067f9d1795f` a rejoint main. Les lectures ne prouvent aucune isolation active ni absence d'E/S firmware. Le [candidat intermédiaire 99d5bb00](v025-confinement/README.md) reste archivé sans résultat physique communiqué. A8 fermé.

### MSI GE62 6QC et Dynabook TECRA A50-J · image passive 3415574c

La MOA valide les six démarrages du [candidat groupé](v025-collecte-groupee/README.md) `3415574ccd79241d2a7ff5a11f96271a7817b6ceee2600d14bf7eec2d72df58b`. Pour chaque PC, STANDARD, planche compressée puis planche brute. Les quatre [reconstructions vérifiées](v025-attribution-pi/physique.json) donnent deux rapports, identiques entre les deux modes optiques d’un même ordinateur. Photos originales conservées en privé chez la MOA. Relecture du support après écriture et retour Windows non communiqués.

| PC | Photos dans cet ordre | Fonctions | Retraits vérifiés / incertains | DRHD admises | Premier obstacle |
|---|---|---:|---:|---:|---|
| Dynabook | 5689, 5690, 5691 | 21/21 | 2 519 / 0 | 0/4 | PI sur la page MCHBAR FEDC5000. Les deux ports DPC et VC passent |
| MSI | 5692, 5693, 5694 | 16/16 | 996 / 0 | 0/2 | VSEC GM107 |

Zéro pilote actif. Ces constats ne mesurent ni les E/S des firmwares ni le confinement DMA/IRQ. Le commit `ad4bb5b6144f795fbcc8bcfa0072a86d65ad43ba` est intégré. Le [candidat suivant](v025-attribution-pi/README.md) attend sa propre qualification physique et la décision MOE. A8 fermé.

### MSI GE62 6QC et Dynabook TECRA A50-J · image passive fa8940c9

La MOA valide STANDARD et QR sur chaque PC pour le [candidat DPC](v025-dpc-vsec/README.md), SHA-256 `fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441`. Les photographies et les deux [relevés QR intégraux](v025-collecte-groupee/materiel.md) documentent les résultats suivants. Les valeurs des films sont celles des démarrages QR.

| Machine | Film | Pages | Fonctions | Retraits vérifiés | DRHD admises | Obstacle |
|---|---|---:|---:|---:|---:|---|
| MSI | IMG_5684 | 30/30 | 16/16 | 996 | 0/2 | VSEC GM107 |
| Dynabook | IMG_5687 | 37/37 | 21/21 | 1 011 | 0/4 | DPC 9A25 sur 00:07.1 |

Aucun retrait incertain, aucun pilote actif. Sur Dynabook, le port 9A23 et le passage VC sont confirmés. L'acceptation porte sur le diagnostic passif. Absence d'E/S internes, isolation DMA et durabilité USB non mesurées physiquement. Les contrôles individuels de l'empreinte source, de la relecture du support et du retour Windows ne sont pas communiqués.

Le [candidat suivant](v025-collecte-groupee/README.md) dispose de preuves de laboratoire. Aucun résultat physique de cette entrée ne lui est transféré. A8 reste fermé.

### MSI GE62 6QC et Dynabook TECRA A50-J · image passive fab25cc7

La MOA rattache les relevés suivants au [candidat VC](v025-pcie-vc/README.md), SHA-256 `fab25cc799538383d247565a44d93d64ce562435a12bf805c097ec2265d23c43`. Il s'agit de transcriptions, conservées dans [la fixture brute](../../boot/preparation-a8/rejeu_bar/fab25cc7.txt). La date, l'association individuelle photo/entrée, la vérification de la clé et le retour Windows ne sont pas communiqués pour ces relevés.

| Machine et clichés | Fonction | Mots photographiés | Refus | Retraits vérifiés / incertains | Pilotes actifs | DRHD admises |
|---|---|---|---|---:|---:|---:|
| MSI IMG_5681, IMG_5682 | 0000:01:00.0 NVIDIA 10de:139b A2 | +600 = 9001000b, +604 = 02410001 | VSEC 000b, profil constructeur inconnu | 247 / 0 | 0 | 0/2 |
| Dynabook IMG_5679, IMG_5680 | 0000:00:07.0 | +a00 = 0001001d, +a04 = 00000020 | DPC, journal RP non borné | 55 / 0 | 0 | 0/4 |

L'identité Intel 8086:9a23 révision 01 vient du rapprochement avec la collecte antérieure. Le refus DPC intervient avant le VC du NVMe, qui reste à revalider. Aucune conclusion sur l'isolation DMA ni les E/S physiques. Le [lot DPC et VSEC](v025-dpc-vsec/README.md) prépare une [campagne groupée](v025-dpc-vsec/campagne.md) encore non exécutée. A8 réseau physique fermé.

### MSI GE62 6QC et Dynabook TECRA A50-J · image passive bbc3949a

La MOA confirme les quatre démarrages du [candidat passif](v025-bar-inactives/README.md), SHA-256 `bbc3949a1d737a494e2404e037a4f2a96656c1c4b0f7627ff274ecb54e1969e7`. Les entrées STANDARD et QR ont abouti sur chaque ordinateur, sans R02 observé, avec Spleen 8 × 16, zéro pilote actif et zéro retrait MMIO incertain. La dérogation liée à l'indisponibilité du MSI est levée. Date des essais, vérification du support, extinction et retour Windows non communiqués.

| Machine | Retraits vérifiés par démarrage | DRHD admises | Premier refus PCIe |
|---|---:|---:|---|
| MSI | 13 | 0/2 | Pont 8086:1901 à 0000:00:01.0, +100h = 14010002h, suivant +140h |
| Dynabook | 1 016 | 0/4 | NVMe à 0000:58:00.0, +150h = 26010002h, suivant +260h |

Les deux refus `capacite ou version PCIe non attribuee` portent sur VC 0002h v1. Les corps et la suite de ces chaînes restent inconnus. Sur le Dynabook, le correctif précédent est confirmé sur **deux** fonctions Intel Serial IO. Commande 0004h (MSE=0, BME=1), BAR0 bas/haut 00000004h/00000000h, exclusions EFI de 1000h octets conservées à 603D16F000h pour 00:15.0 (8086:A0E8) et 603D16E000h pour 00:15.2 (8086:A0EA). Aucune cible Serial IO lue, aucun droit DMA ou IRQ accordé. [Champs rapportés](../../boot/preparation-a8/rejeu_bar/bbc3949a.txt).

Le diagnostic a réussi avec un refus d'attribution sur les deux machines. Aucune mesure physique de confinement DMA ni des E/S internes n'est déduite. A8 réseau physique fermé.

### Dynabook TECRA A50-J · image passive 9ea4c34f

La MOA rapporte deux démarrages réussis, STANDARD et QR, du [candidat précédent](v025-vsec-vtd/README.md), SHA-256 `9ea4c34f2e564f39e30d78a4737f0f8e04005f57d763f426290355ed8c197644`. SR-IOV et VSEC franchis, aucun R02 observé, 167 retraits RO/NX/UC vérifiés, aucun retrait incertain, zéro pilote actif et **0/4 DRHD admises**. La MOE accepte le rendu 9 × 18 de cette image. La grille suivante reste à évaluer.

| Fonction | Relevé physique en hexadécimal |
|---|---|
| CNVi DevIdle `0000:00:14.3` | `+164=0001000B`, `+168=01400010`, `+16C=00000000`, `+170=31800001`, `+174=00000800`. BAR0 `603D164000`, longueur `4000`, déplacement annoncé `318`. Aucune lecture de la commande cible. |
| Intel Serial IO I²C `0000:00:15.0` | `8086:A0E8`, en-tête `80`, commande `0004`, BAR0 `+10=00000004` et `+14=00000000`. Premier refus `BAR memoire non assigne`. MSE désactivé, BME actif. |

Le titre EFI historique `603D16F000 + 1000` provient d'un autre relevé. Son état pendant ces deux démarrages et la cause de la désassignation restent inconnus. Date des essais, contrôle du support et retour Windows non communiqués. La dérogation MSI concerne le développement seul. [Analyse et candidat suivant](v025-bar-inactives/README.md). A8 réseau physique fermé.

### Dynabook TECRA A50-J · image passive 37432fca

La MOA rapporte deux démarrages réussis, STANDARD et QR, du candidat SHA-256 `37432fca6e5c6adc9aabfd2258cf3588f6c5b0693b1549b5522ec335aa85800c`. Aucun R02, 162 retraits RO/NX/UC vérifiés, aucun retrait incertain, aucun pilote actif et **0/4 DRHD admises**.

Le contrôle SR-IOV graphique Intel 8086:9A49 passe. Initial VFs et Total VFs valent 7, Num VFs, contrôle et état valent 0, VF Device ID vaut 9A49. Le prochain refus est `VSEC 000b | decodeur constructeur inconnu` sur le Wi-Fi Intel 8086:A0F0 à `0000:00:14.3`. Les mots observés sont `+164=0001000B` et `+168=01400010` en hexadécimal. Les trois mots suivants restent inconnus.

Date des essais, contrôle du support et retour Windows non communiqués. Aucune mesure d'isolement actif. La dérogation MSI permet de poursuivre le développement. Les deux ordinateurs restent à valider avant fusion. [Analyse et candidat suivant](v025-vsec-vtd/README.md).

### Dynabook TECRA A50-J · image passive dce5dc0e

La MOA confirme deux démarrages réussis, STANDARD et QR, avec la même synthèse pour [cette image](v025-bar-vtd-natif/README.md). SHA-256 de référence `dce5dc0ee6d942842de2b1609fdb1db7822fd22ac038eff879d1191deba56c17`. Date des essais, relecture du support et retour Windows non communiqués pour ce relevé.

| Observation commune | Valeur |
|---|---|
| Pont | 8086:9A14 révision 01, PCIEXBAR `C0000001`, MCHBAR `FEDC0001` |
| Registres stables | CAPID0_A `F2006410`, VTDD 0, EPBAR `FEDA1001`, DMIBAR `FEDA0001` |
| Géométrie | MCFG 89 bus sur 256, EFI et PI compatibles pour ECAM, route racine recoupée |
| Inventaire EFI PCI | 21/21 fonctions, 28 exclusions PCI, 42 exclusions PI, 3 ressources plateforme, 18 attribuées, 1 enveloppe indéterminée |
| Mémoire | 92 descripteurs EFI, 1 RMRR, 22 retraits RO/NX/UC vérifiés, 0 incertain |
| Résultat | Aucun R02 observé, 0/4 DRHD admises, 0 pilote actif |

Le refus BAR à `0000:00:00.1` ne se reproduit plus. Le refus suivant, `decodeur PCIe non borne`, survient sur le graphique Intel Iris Xe `8086:9A49` à `0000:00:02.0`. Le seul mot étendu communiqué, `+320h = 00010010h`, indique SR-IOV v1 en fin de chaîne. L’activation des VF, les tailles et les titulaires restent inconnus. Aucune lecture physique des registres VT-d ne découle de ces essais. MSI indisponible. Le [nouveau candidat](v025-sriov-vtd/README.md) attend les deux machines. A8 réseau physique reste fermé.

### Dynabook TECRA A50-J · image passive 3a2e7e5e

La MOA confirme deux démarrages réussis, STANDARD et QR, avec la même synthèse pour l’[image précédente](v025-geometrie-ecam/README.md), SHA-256 communiqué `3a2e7e5eb9ca0aa728c43f55965a0e8580a9d6885ea697a2e52f28b4d54ffa79`. Aucun R02 observé. Vérification de la source, identification et relecture du support, arrêt et retour Windows non communiqués.

| Champ | Observation commune |
|---|---|
| Pont | 8086:9A14 révision 01 |
| PCIEXBAR et MCHBAR | C0000001 et FEDC0001 |
| CAPID0_A, EPBAR et DMIBAR stables | F2006410, FEDA1001 et FEDA0001, VTDD = 0 |
| ECAM | 256 Mio, MCFG segment 0, une plage, 89 bus, dernier 88. EFI et PI compatibles, route racine recoupée |
| Inventaire | PI complet 1, PCI 21/21, 28 exclusions PCI et 42 PI, 3 ressources plateforme, 18 attribuées, 1 enveloppe indéterminée |
| Carte EFI et RMRR | 92 descripteurs, 1 RMRR |
| Retraits RO/NX/UC | 17 vérifiés, 0 incertain |
| Premier obstacle | `type BAR ambigu`, dernière page PCI affichée `0000:00:00.1` |
| Admission | DRHD 0/4, pilotes actifs 0 |

Le contrôle de géométrie est franchi. La [contre-épreuve BAR et le candidat suivant](v025-bar-vtd-natif/README.md) relèvent du laboratoire. La valeur brute à l’origine du refus manque. Le registre ne déduit aucune propriété DMA ni absence d’E/S physiques de ces photographies. Le MSI reste indisponible. Sa dérogation autorise le développement, la fusion attend la validation des deux ordinateurs.

### Dynabook TECRA A50-J · image passive f84e5830

La MOA confirme deux démarrages réussis de [cette image](v025-ecam-pcie/README.md), SHA-256 annoncé `f84e58302cce82ca904c395e2759bca4f9875d179020735b2a21cfd9a388d127`. Les résultats suivants sont identiques en STANDARD et QR. Aucun R02 observé. Vérification de la source, relecture du support, arrêt et retour Windows non communiqués.

| Mesure | STANDARD et QR |
|---|---|
| Pont et révision | `8086:9A14`, `01` |
| PCIEXBAR et MCHBAR | `0xC0000001`, `0xFEDC0001` |
| Inventaire | PI complet 1, PCI 21/21, exclusions PCI 28 et PI 42 |
| Ressources | plateforme 3, attribuées 18, enveloppes indéterminées 1 |
| Carte EFI et RMRR | 92 descripteurs, 1 RMRR |
| Réservation ECAM | `0xC0000000 + 0x10000000`, PI type 3 |
| Attributs et capacités | `0x8000000000000001`, `0xC300000000026001` |
| Titulaire | image inconnue, route racine recoupée |
| Premier obstacle | `MCFG ne couvre pas PCIEXBAR` |
| Retraits RO/NX/UC | 0 vérifié, 0 incertain |
| Admission | DRHD 0/4, pilotes actifs 0 |

Le MSI reste indisponible pour cette série. La dérogation MOE couvre la poursuite du travail. La fusion attend les deux machines sur le [nouveau candidat](v025-geometrie-ecam/README.md). Ces observations ne mesurent ni les E/S internes ni l’isolation DMA. A8 réseau physique reste fermé.

### MSI et Dynabook · image passive aca72410

La MOA confirme les quatre démarrages STANDARD et QR de [ce candidat](v025-r02-mmio/README.md), SHA-256 `aca72410eadc9d827501e45e4919b7733045b702acdb20ceddf7a3b7e4188764`. Aucun R02 observé, zéro pilote actif, aucune DRHD admise. La MOE valide visuellement la console Spleen. Les valeurs hexadécimales ci-dessous sont les observations communiquées pour chaque PC. Le détail par entrée, la vérification du support et le retour à Windows ne sont pas renseignés pour cette série.

| Relevé physique | MSI GE62 6QC | Dynabook TECRA A50-J |
|---|---|---|
| Pont et révision | 8086:1910, 07 | 8086:9A14, 01 |
| PCIEXBAR / MCHBAR | E0000001 / FED10001 | C0000001 / FEDC0001 |
| ECAM, longueur | E0000000, 10000000 | C0000000, 10000000 |
| Carte | EFI type 11, attributs 8000000000000001 | PI type 3, attributs 8000000000000001, capacités C300000000026001 |
| PCI, exclusions PCI, ressources attribuées | 16/16, 23, 17 | 21/21, 28, 18 |
| Obstacle, DRHD | Chaîne PCIe ambiguë après le contrôle EFI Runtime, 0/2 | Image PI inconnue, 0/4 |

Sur MSI, CAPID0_A 62012671 (VTDD à zéro), EPBAR FED19001 et DMIBAR FED18001 sont stables. Le lien PCIe fautif reste inconnu. Sur Dynabook, PI est complet, avec 42 exclusions PI, trois ressources plateforme et une enveloppe indéterminée. La protection du SPI interne DMI reste en place. Ces démarrages ne démontrent aucune isolation DMA. A8 réseau physique reste fermé.

### MSI et Dynabook · image passive 9a0de66a

La MOA confirme quatre démarrages physiques, STANDARD et QR sur chaque PC. Les quatre atteignent **PASSIF OK**, avec zéro pilote actif. L’image de référence porte le SHA-256 `9a0de66a574393e0ab60bd0c5c2f5e04cfb46266cdf7def6026156b4598373fa`. Les valeurs ci-dessous proviennent des relevés transmis par la MOA. [Candidat précédent](v025-ethernet-physique-integre/README.md)

| Observation | MSI GE62 6QC | Dynabook TECRA A50-J |
|---|---|---|
| Pont hôte et révision | 8086:1910, 07 | 8086:9A14, 01 |
| PCIEXBAR / MCHBAR | E0000001 / FED10001 | C0000001 / FEDC0001 |
| CAPID0_A / VTDD | 62012671 / 0 | F2006410 / 0 |
| EPBAR / DMIBAR | FED19001 / FED18001 | FEDA1001 / FEDA0001 |
| PCI, exclusions bornées, ressources attribuées | 16/16, 23, 17 | 20/21, 27, 18 |
| DRHD admises en lecture | 0/2 | 0/4 |

Sur le MSI, les deux services DXE/GCD sont déclarés en EfiBootServicesData. Les permissions effectives restent inconnues. Sur le Dynabook, SPI BAR0 vaut FE010000, Command vaut 0402, MSE vaut 1 et le descripteur EFI contient `79 00`. Aucune des trois fenêtres mémoire racine ne couvre ce BAR. La plus proche commence à 6A000000 en PCI et CPU, sur 1A420000 octets. Le type ou la géométrie GCD diverge.

La validation concerne le diagnostic passif. Le nouveau [parcours d’attribution native](v025-attribution-native/README.md) attend ses propres mesures physiques.

La MOA a précisé le modèle du Dynabook après les relevés historiques : **TECRA A50-J, Intel Core i7-1165G7, Intel I219-V13**. Le GE62 6QC utilise le Killer E2400. La nouvelle image commune à Secure Boot actif a été exercée exclusivement sous QEMU. [Rapport et décisions A8](preparation-a8/README.md)


| Jalon | Environnement et provenance | Résultat retenu | Limite de la preuve |
|---|---|---|---|
| [Observation des apertures · MSI GE62 6QC](vtd-mmio-physique/README.md) | Relevé MOA, source attendue `10d55bfe…`, Secure Boot inactif | 4/4 CPU, xAPIC étape 5, 0 erreur, 2 IRQ locales, 1 tick avant APIC, capture 199 µs, 16 183 Mio. 2 DRHD, 2 RMRR. Apertures `FED90000` et `FED91000` absentes de la carte EFI. Collision HPET/PCI. Configuration PCIe étendue illisible sur les ponts et contrôleurs réseau concernés. | BME Ethernet et stockage actifs, 0 pilote actif, verdict passif OK. Empreinte intégrale du support et retour à Windows en attente de confirmation MOA. |
| [Observation des apertures · Dynabook TECRA A50-J](vtd-mmio-physique/README.md) | Relevé MOA, même source attendue, Secure Boot inactif | 8/8 CPU, x2APIC étape 5, 0 erreur, 2 IRQ locales, 0 tick avant APIC, capture 206 µs, 24 038 Mio. 4 DRHD, 1 RMRR. Apertures `FED90000`, `FED84000`, `FED85000`, `FED91000` absentes de la carte EFI. Configuration étendue invalide à `00:07.0/.1`, ACS `001f/0000` à `00:1c.0` et `00:1d.0`. | BME Ethernet et stockage actifs, 0 pilote actif, verdict passif OK. Empreinte intégrale du support et retour à Windows en attente de confirmation MOA. |
| [Remise matérielle · MSI GE62 6QC](vtd-remise-materielle/README.md) | MOA, SHA-256 intégral de l’image et de la clé identiques, `239b1820…`, Secure Boot inactif | 4/4 CPU, xAPIC étape 5, 0 erreur, 2 IRQ, 1 tick avant APIC, capture 196 µs, 16 183 Mio. 2 DRHD, 2 RMRR. Killer E2400, ALX B0, BME 1, MSI 1/0, MSI-X 1/0. Collision de source HPET/PCI à `00:1f.0`. Verdict passif OK et retour Windows. | DRHD Ethernet `FED91000` partagée avec stockage et USB, 0 RMRR Ethernet, registres non établis, 0 pilote actif. |
| [Même image · Dynabook TECRA A50-J](vtd-remise-materielle/README.md) | MOA, même clé vérifiée intégralement, Secure Boot inactif | 8/8 CPU, x2APIC étape 5, 0 erreur, 2 IRQ, 0 tick avant APIC, capture 207 µs, 24 055 Mio. 4 DRHD, 1 RMRR. I219-V13, e1000e TGP, BME 1, MSI 1/0, MSI-X 0/0. BME NVMe actif. Verdict passif OK et retour Windows. | DRHD Ethernet `FED91000` partagée avec stockage et USB, 0 RMRR Ethernet, registres non établis, 0 pilote actif. |
| [Correctif passif · MSI GE62 6QC](ethernet-confinement-natif/README.md) | MOA, image source `a26ce854…`, même Kingston, Secure Boot désactivé | 4/4 CPU, xAPIC étape 5, zéro erreur, 2 IRQ locales, ALX B0 identifié en Ring 3, 0 actif, verdict OK, affichage corrigé et retour Windows. | Relecture intégrale de la clé omise, réserve acceptée pour cet essai. VT-d indéterminé. |
| [Même correctif · Dynabook TECRA A50-J](ethernet-confinement-natif/README.md) | MOA, même Kingston et même image source, Secure Boot désactivé | 8/8 CPU, x2APIC étape 5, zéro erreur, 2 IRQ locales, e1000e TGP identifié en Ring 3, 0 actif, verdict OK, affichage corrigé et retour Windows. | Même réserve. Correction validée fonctionnellement. Cause physique historique et isolation DMA indéterminées. |
| Admission Ethernet passive, image `fc1bbe42…`, MSI GE62 6QC | Relevé MOA, Kingston, Secure Boot inactif | ALX B0 identifié en Ring 3, 0 actif, verdict passif OK et arrêt local. | SHA de l’image source connu, relecture intégrale de la clé non effectuée. Rejet observé avec Secure Boot OEM actif. |
| Même image et même Kingston, Dynabook TECRA A50-J | Relevé MOA, Secure Boot inactif | Dernier message d’inventaire concernant VT-d, 8 CPU découverts, 1 démarré et ordonnancé, aucune ligne PCI et aucun verdict. | Essai incomplet. État physique d’IRQ0 inconnu. Rejet observé avec Secure Boot OEM actif. |
| [Correctif de séquence SMP et d’affichage](correction-regression-dynabook/README.md), image `a26ce854…` | Q35 x86_64 et non-régression SMP ArmVirt | Blocage reproduit et levé par rétablissement du seul IRQ0 sur l’ancien Q35. Nouveau Q35 fonctionnel malgré la même perte. | Les deux essais physiques ultérieurs figurent ci-dessus. A8 réseau actif fermé. |
| [5W · STANDARD et RENFORCÉ](../diagnostic-uefi-5w.md) | QEMU Q35, OVMF, traces des périphériques, journal RAM et écran | STANDARD termine l’inventaire dans les deux modes Secure Boot. Les refus cryptographiques et le repli OVMF ont été observés. | Mesures sur périphériques émulés. Les garanties RENFORCÉ portent sur le PE et les reçus de ce profil. |
| [5X · Candidat figé](../diagnostic-uefi-5x.md) | Reconstructions sur hôte, copies sur fichiers ordinaires et refus de console sous QEMU | PE STANDARD reproductible, GPT/FAT32 à capacité exacte, refus 17 et arrêt CPU observé par le moniteur. | La décision préparatoire 5X maintenait A8 fermé. Les lectures internes du firmware précédaient déjà l’entrée EFI sur le banc. |
| [5Y · 28 novembre 2026 · premier démarrage physique](../diagnostic-uefi-5y.md) | Relevé du MSI GE62 6QC et vérification du support par la MOA | Premier EFI STANDARD x86_64 depuis la Kingston, Secure Boot inactif. Inventaire terminé, zéro activation, journal RAM, arrêt local et retour à Windows confirmé. **A8 clôturé pour cet essai unique.** | Noyau complet hors du parcours. Attribution VT-d ambiguë. Absence d’E/S internes et isolation DMA effective non démontrées sur le MSI. |
| [5Z · 28 novembre 2026 · noyau depuis USB](../diagnostic-uefi-5z.md) | Q35 x86_64, OVMF standard, Secure Boot inactif, SATA témoin et e1000e | Même image à 1, 2 et 4 vCPU. Sortie UEFI réussie, entrée ELF, 1 192 pages noyau contrôlées et ordonnanceur SMP exécuté. Zéro E/S SATA après l’entrée EFI. | Six lectures SATA du firmware avant le premier EFI. Protection DMA physique indéterminée. A8 noyau fermé. |
| [Deuxième essai EFI STANDARD · Dynabook](../diagnostic-standard-dynabook.md) | Relevé physique de la MOA, même Kingston, Secure Boot inactif | Inventaire terminé, 8 CPU MADT, 28 tables ACPI, 21 fonctions PCIe, zéro activation et retour à Windows confirmé. | VT-d indéterminé (`Table`). Aucune mesure physique des E/S internes ou de l’isolation DMA. |
| [6A · Diagnostic visible du noyau](../live-noyau-6a.md) | QEMU Q35 x86_64, OVMF standard, 256/384/512 Mio et 1/2/4 vCPU | Cinq jalons visibles, recoupés avec le CPU et la mémoire. Verdict stable, six pannes noyau exercées, quatre refus du premier EFI. | A8 noyau fermé. Framebuffer hérité exécutable jusqu’au changement de CR3. Zéro E/S SATA observé entre l’entrée EFI et l’arrêt sous QEMU. |
| Noyau 6A · MSI GE62 6QC · 28 novembre 2026 | Relevé physique de la MOA, même Kingston, SHA-256 du support vérifié intégralement après écriture | Entrée noyau, mémoire initialisée, ordonnanceur actif, SMP vérifié à 04 CPU, verdict OK et arrêt local. Extinction manuelle puis retour à Windows confirmé. | Ce résultat concerne cette machine et cette image. Les E/S internes et l’isolation DMA restent sans mesure physique. |
| [Noyau 6B.1 · calibrage APIC](../live-noyau-6b1.md) | QEMU Q35, OVMF, xAPIC/x2APIC | Six topologies nominales de 1 à 16 vCPU, sept refus de calibrage et deux témoins de repli ou perte IRQ0. Comparaison des images intactes 6B R05, 6B.1 R00 à perte IRQ0 identique. E/S SATA mesurées entre entrée EFI et arrêt, delta nul. | Mesures QEMU exclusivement. Qualification physique 6B.1 ouverte, A8 fermé. |
| Noyau 6B.1 · Dynabook · 28 novembre 2026 | Relevé physique et SHA-256 intégral de la clé après écriture confirmés par la MOA | Entrée, mémoire, ordonnanceur OK. 8 CPU découverts, démarrés et ordonnancés. RDV/fin 00FF/00FF, verdict terminal OK, retour à Windows. x2APIC, capacités 0xFF, diviseur 16, TSC CPUID 0x15 à 2 803 200 000 Hz, estimation 2 803 195 500 Hz, LAPIC 38 399 195 Hz sur 20 000 µs, 2 interruptions locales, A00. | Parcours TSC.15H qualifié de bout en bout sur cette configuration. État historique d’IRQ0 indéterminé. Mesures physiques de DMA et d’E/S internes indisponibles. Le relevé MSI figure à la ligne suivante. A8 fermé pour tout nouvel essai. |
| Noyau 6B.1 · MSI GE62 6QC · 28 novembre 2026 | Relevé physique communiqué par la MOA. Identité de la clé utilisée à confirmer. | Entrée noyau, mémoire et ordonnanceur OK. 4 CPU découverts, démarrés et ordonnancés, APIC 0, 2, 4, 6. RDV/fin 000F/000F. xAPIC, capacités 0xBF, diviseur LAPIC 16. PIT0 à 1 193 182 Hz, LAPIC à 24 000 072 Hz, TSC à 2 304 004 928 Hz sur 20 024 µs. Deux interruptions locales, A00, verdict terminal OK et redémarrage Windows confirmé. | Non-régression physique 6B.1 réussie pour le scénario observé. L’isolation DMA et les E/S internes restent sans mesure physique. A8 fermé pour les nouveaux essais. |
| Noyau 6B · Dynabook · 28 novembre 2026 | Relevé de la MOA, SHA-256 de l’image source vérifié ; relecture intégrale du support après écriture à confirmer | Entrée, mémoire et ordonnanceur atteints. R05, dernière étape « Calibrage APIC ». 8 CPU découverts, 1 démarré, 1 dans l’ordonnanceur, RDV/fin 0000/0000. APIC 0, 2, 4, 6, 1, 3, 5, 7. Extinction manuelle, redémarrage Windows confirmé. | Cause matérielle indéterminée. A8 fermé pour un nouvel essai. |
| Noyau 6A · Dynabook · 28 novembre 2026 | Relevé physique de la MOA, même image et même Kingston. Constructeur précédemment désigné Lenovo, modèle exact inconnu. | Entrée noyau, mémoire initialisée, ordonnanceur actif, puis blocage persistant. Extinction manuelle et retour à Windows confirmé. | Aucun verdict SMP ou terminal. Les 8 CPU proviennent de l’inventaire EFI précédent. Essai partiel. Cette consignation rétrospective ne vaut pas autorisation A8 préalable. A8 fermé pour les nouveaux essais. |

### Diagnostic passif MMIO · relevés communiqués le 2 décembre 2026

Image source identifiée par la MOA, SHA-256 `6bdb117dafd0018bf9360e2a94dcea44380ba32ad7dfa801c38a942b1a60fd10`. Le diagnostic physique a atteint le verdict passif OK avec zéro pilote Ethernet actif sur chaque PC.

| Observation | MSI GE62 6QC | Dynabook TECRA A50-J |
|---|---|---|
| CPU, minuterie et mémoire utilisable | 4/4, xAPIC, étape 5, 0 erreur, 2 IRQ, capture 200 µs, 16 185 Mio | 8/8, x2APIC, étape 5, 0 erreur, 2 IRQ, capture 207 µs, 24 056 Mio |
| DRHD déclarées, sans attribution | FED90000, FED91000 | FED90000, FED84000, FED85000, FED91000 |
| RMRR | 2 | 1 |
| Pilote identifié | ALX B0 | e1000e TGP |
| ACS observé avant EBS | Absent sur 00:01.0 et les contrôleurs réseau concernés. 000f/0000 sur 00:1c.0 et 00:1c.3. Collision HPET/PCI. | 001f/0000 sur 00:07.0, 00:07.1, 00:1c.0 et 00:1d.0. Les deux premiers ponts sont désormais décodés. |
| ATS, PRI et PASID sur les fonctions observées | Capacités/activation 0/0 | Capacités/activation 0/0 |
| Après ExitBootServices | « PCIEXBAR indisponible », « inventaire PCI incomplet » | Mêmes refus |

Ces observations PCIe proviennent des lectures du firmware. La lecture native ECAM et celle des registres VT-d restent sans mesure physique. L’identification du support, les photographies, la relecture intégrale après écriture, l’état Secure Boot et le retour sous Windows ne sont pas renseignés dans cette transmission. Les chiffres ci-dessus proviennent du relevé de la MOA.

Le candidat suivant conservait la lecture du pont hôte et localisait les refus de ressources. Les observations physiques de ce candidat figurent dans le relevé ci-dessous. [Qualification en laboratoire et fiche opérateur](vtd-ressources-console/README.md)

### Diagnostic passif PCIEXBAR et console · relevés communiqués le 2 décembre 2026

Image source identifiée par la MOA, SHA-256 `5abd30d5642146e9cebed5d372f562ec8c47e6257ad88d8cac5eb892e4497046`.

| Observation physique | MSI GE62 6QC | Dynabook TECRA A50-J |
|---|---|---|
| CPU opérationnels et mode APIC | 4/4, xAPIC | 8/8, x2APIC |
| Surface automatique, police, grille, page | 1920 × 1080, 8 × 8, 240 × 135, 1/1 | 1920 × 1080, 8 × 8, 240 × 135, 1/1 |
| PCIEXBAR, capacité du décodeur | Actif, 256 Mio | Actif, 256 Mio |
| Inventaire de ressources PCI | Incomplet. Contradiction signalée au pont racine | Incomplet. Anomalie apparente de type ou d’alignement de BAR sur le GPU intégré 00:02.0 |
| ECAM natif après EBS et DRHD lisibles | Refusé, 0/2 | Refusé, 0/4 |
| Pilotes actifs et verdict | 0, passif OK | 0, passif OK |

La photographie ne permet pas de confirmer tous les champs bruts. La relecture SHA-256 du support après écriture et le retour Windows n’ont été vérifiés sur aucun des deux PC. Les observations portent sur cette image et ces deux démarrages. [Analyse des descripteurs et qualification du correctif](vtd-normalisation-ressources/README.md)

### Collecteur normalisé · résultats communiqués par la MOA le 2 décembre 2026

Image source `43e0dd72f4a46e1123e4cb74caf76813839e8e1d8728377ed43e03ccc76fd7a6`. Les valeurs ci-dessous proviennent des deux démarrages physiques.

| Observation | MSI GE62 6QC | Dynabook TECRA A50-J |
|---|---|---|
| CPU opérationnels, RAM utilisable, capture APIC | 4/4, 16 184 Mio, 201 µs | 8/8, 24 055 Mio, 214 µs |
| Étape EFI, BDF, détail | Descripteur racine (8), 0000:00:00.0, 0000 | Descripteur BAR (16), 0000:00:02.0, 0010 |
| Motif et statut EFI | Intervalle contradictoire (5), statut 0 | Ressource attendue absente (8), statut 0 |
| PCIEXBAR, MCHBAR | E0000001, FED10001 | C0000001, FEDC0001 |
| Décodeur, DRHD lisibles | 256 Mio, 0/2 | 256 Mio, 0/4 |
| Console | 1920 × 1080, police 8 × 8, 240 × 135 | 1920 × 1080, police 8 × 8, 240 × 135 |
| Pilotes actifs et verdict | 0, passif OK | 0, passif OK |

La relecture SHA-256 du support après écriture et le retour Windows restent non vérifiés. Les codes situent le refus. L’attribution de sa cause physique attend les octets UEFI correspondants. [Collecte passive et restitution](vtd-collecte-descripteurs/README.md)

### Relecture optique privée du MSI et du Dynabook · 2 décembre 2026

Les deux démarrages du diagnostic PCI ont été filmés avec l’image `8f4cdc1adb67b98208c2fe38527bdcadb2b90830e24187b769d414e99de02a94`. Les en-têtes identifient le GE62 6QC et le TECRA A50-J. Sur le MSI, 17 des 25 pages sont disponibles. La quatrième fenêtre de la racine est une fenêtre mémoire de longueur nulle. Sur le Dynabook, 23 des 30 pages sont disponibles. Le premier refus enregistré est un End Tag seul sur le BAR nul du pont hôte 0000:00:00.0. Le refus du GPU 0000:00:02.0 est également reproductible hors ligne. Les octets de fin et les verdicts physiques postérieurs restent inconnus. Le nouveau candidat a été exercé uniquement sous Q35. [Rejeu, mesures, candidats et limites](vtd-correction-descripteurs-reels/README.md)

### Attribution des six unités VT-d · relecture du 2 décembre 2026

Les préfixes PCI et les DMAR déjà collectées identifient les deux registres à observer sur le MSI et les quatre sur le Dynabook, dont ceux des ports Thunderbolt 00:07.0 et 00:07.1. La valeur des décodeurs manque pour les six unités. Quatre nouveaux démarrages Q35 ont exercé le refus et un binaire distinct a qualifié le lecteur passif et le retrait de sa page en laboratoire. Aucun nouveau démarrage physique. [Rapport, sources et preuves](vtd-decodeurs-natifs/README.md)

### Validation physique de la correction R02 · décision du 3 décembre 2026

La MOA a confirmé le verdict terminal pour les deux entrées, standard et collecte QR, sur le MSI GE62 6QC et le Dynabook TECRA A50-J avec la révision `8d458527f49c3046f8933f15323eef894ac65daa`. Les quatre démarrages ont terminé avec zéro pilote actif. Le scénario physique est validé. La cause exacte du R02 initial du MSI reste indéterminée.

Le MSI a refusé la carte GCD au contrôle 3 avec 33 descripteurs EFI et deux DRHD refusées. Sur le Dynabook, le descripteur du BAR0 SPI contenait seulement `79 00` et les quatre DRHD ont été refusées. Le candidat suivant relève les preuves manquantes au démarrage. [Diagnostic PCI et GCD et critères de relecture](pci-gcd-ressources-fixes/README.md)

### MSI et Dynabook · image passive 7f6044f8

La MOA confirme quatre photographies, STANDARD et QR sur chaque PC, avec verdict PASSIF OK et zéro pilote actif. Sur le MSI, inventaire 16/16, 23 exclusions bornées, 17 ressources attribuées, table DXE `75563cb0`, entrées `75567858` et `75567764`, type 04, attributs F, refus local 21. Sur le Dynabook, inventaire 19/21, 26 exclusions bornées, 17 ressources attribuées, SPI BAR0 `fe010000`, commande `0402`, MSE 1, descripteur `79 00`, route CPU non prouvée. Les séquences QR intégrales et les fenêtres détaillées de traduction restent indisponibles. Les mesures DMA, IRQ, E/S et trames de laboratoire ont une portée distincte. [Candidat suivant et preuves](v025-ethernet-physique-integre/README.md)


### Retour MOA sur l’image 20a5d513 et candidature suivante

Sur les quatre écrans finaux signalés par la MOA, le MSI GE62 6QC atteint une fois PASSIF OK et une fois R02, étape Topologie Limine, `HHDM herite / Missing ffff800100000000`, APIC 0, 2, 4, 6. L’entrée du menu en échec demeure inconnue. Le succès MSI donne PCI 16/16, 23 exclusions, 17 ressources, PI incomplet, DXE non appelé, veto EFI Runtime, 0/2 DRHD, zéro pilote. Les deux essais Dynabook TECRA A50-J aboutissent à PASSIF OK, PCI 21/21, 28 exclusions, 18 ressources, une enveloppe indéterminée, PI complet, 42 exclusions PI, trois ressources plateforme, veto PI, 0/4 DRHD et zéro pilote. La page SPI reste exclue.

La MOA a communiqué cette transcription. La vérification de l’empreinte source, la relecture du support, les détails de l’arrêt et le retour Windows pour ces essais restent non communiqués. Les préfixes PCI plus anciens sont partiels. Le [nouveau candidat](v025-r02-mmio/README.md) attend quatre résultats distincts, avec identification de chaque entrée. Intégration bloquée et A8 réseau physique fermé.
