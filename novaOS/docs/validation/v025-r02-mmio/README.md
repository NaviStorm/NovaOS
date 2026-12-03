# NovaOS v0.25.0 · R02 Missing et attribution MMIO · 3 décembre 2026

**Décision proposée.** Soumettre le candidat passif à quatre démarrages identifiés après accord MOE. Maintenir le blocage de la fusion et de l’Ethernet physique. Les résultats de laboratoire établissent une cause reproductible du refus. La carte du démarrage MSI en échec manque pour conclure sur ce PC. [English](README.en.md) · [Reproduction](reproduire.md) · [Registre physique](../qualifications-demarrage.md)

| Livraison | Valeur |
|---|---|
| Branche | `codex/v025-ethernet-physique-integre`, issue ici de `40e4d02d703d2d33cfe3f7178eb9462136394f4b` |
| Source de l’image | `7b4e938c5bd325c8d770945629871ad1dca3f80a` |
| Point accepté de main | `eaa21db2710c5846cdd8d2c4ccbf35aaa9cfff91` |
| Image privée commune x86_64 | `OS-archives/v025-r02-mmio/novaos-passif-4005560320-aca72410.img` |
| Taille logique | 4 005 560 320 octets |
| SHA-256 intégral | `aca72410eadc9d827501e45e4919b7733045b702acdb20ceddf7a3b7e4188764` |

Deux constructions isolées ont produit les mêmes quatre fichiers et le même disque entier, vérifié par comparaison binaire puis relecture de l’archive. Conserver ce seul exemplaire de livraison, 32 672 blocs alloués de 512 octets lors de la copie, jusqu’au remplacement validé et au rattachement des observations. Les journaux seuls ne permettent pas de remettre le support exact à la MOA. [Empreintes des composants et mesures](qualification.json)

## Pourquoi R02 survient avant le démarrage des AP

Le BSP a déjà inscrit « Topologie Limine ». Dans `Memory::init` (kernel/src/memory/mod.rs, 182–215), le noyau parcourt les régions à reprendre, réunit les seuls voisins contigus de même type, calcule offset + adresse physique et exige une traduction héritée vers cette même page. Le parcours de CR3 dans `tables.rs` et `heritage.rs` renvoie Missing au premier bit Present nul. Le refus précède l’insertion dans la nouvelle racine. L’ancien Occupied survenait à l’insertion répétée d’une page arrondie commune à deux fragments. Les deux témoins restent permanents.

Dans Limine 10.8.5 non corrigé, `common/protos/limine.c:198` mémorise le nombre d’entrées, alloue la copie puis parcourt ce nombre dans la carte désormais modifiée. Dans `common/mm/pmm.s2.c:615–689`, l’allocation préfère la RAM sous 4 Gio, réserve un intervalle puis réordonne et fusionne la carte. Une scission déplace la dernière entrée hors de la copie. Le constructeur HHDM utilise cette copie. La remise ultérieure utilise la carte courante (`limine.c:1506,1634`). La dépendance épinglée est déjà présente dans `76cc5888cfdaec2b33e950a6d4047610294f1ac5` (5Z). Le premier commit déclenchant le symptôme physique reste inconnu.

Le [correctif](../../../boot/preparation-a8/carte-hhdm.patch) provisionne les deux entrées supplémentaires possibles lors de la découpe d’un intervalle, vérifie les calculs et relit le compte après allocation. Un dépassement arrête le chargeur. Les deux passes utilisent la copie complète. Les contrôles de présence, de destination, de cache et d’alias du noyau restent obligatoires. Les trous conservent leur statut.

Les deux entrées partagent PE et ELF. STANDARD passe `smp-test sans-qr`. QR passe `smp-test` et prépare aussi la collecte avant ExitBootServices. Les allocations, l’alignement et la fusion des voisins peuvent donc varier, y compris entre deux amorçages de la même entrée. La temporisation de présentation QR intervient plus tard. La MOA ignore quelle entrée MSI a échoué.

### Contre-épreuve causale

Q35, 768 Mio dont 256 Mio à partir de 4 Gio, APIC 0/2/4/6, même ELF de livraison. Deux chargeurs témoins ajoutent chacun une page de type module pour provoquer la frontière et y noter les comptes. Le banc lit cette page, la carte finale et les entrées physiques des tables avant la première instruction du noyau. Aucune invalidation artificielle de PTE. La carte EFI contient 65 536 pages conventionnelles, attributs 0xF. La remise indique de la RAM utilisable. Avec le décalage observé `ffff800000000000`, la première traduction attendue est `ffff800100000000`. Cette interprétation physique de l’adresse vaut pour ce décalage mesuré sous Q35. [Relevé](comparaison.json)

| Observation | Copie ancienne | Copie corrigée |
|---|---|---|
| Entrées avant puis après allocation | 180 puis 181 | 180 puis 181 |
| Entrées copiées, dernière base | 180, 0xe0000000 | 181, 0x100000000 |
| Entrée de niveau 3 à la frontière | zéro | présente, puis feuille de 2 Mio vers 4 Gio |
| Écran 1920 × 1080 | [R02 exact, 1 parti, 0 ordonnancé](hhdm-ancienne.png) | [PASSIF OK, quatre CPU](hhdm-corrigee.png) |

Les anciennes petites cartes pouvaient tenir sous 4 Gio. Le test Occupied scindait la remise après construction des tables. Il manquait une variation du placement **avant** la copie et une lecture indépendante de la dernière traduction. Les tests ajoutent ce couple, les deux entrées avec RAM haute, un trou entouré de pages valides, l’absence à chacun des quatre niveaux, les feuilles 4 Kio/2 Mio/1 Gio, PAT et les refus EFI. Les types exécutables/modules changent effectivement de base selon les profils. Le test de 1 Gio utilise des tables synthétiques. L’hypothèse MSI reste réfutable par une carte et un parcours différents.

## Attribution et limites physiques

Les deux préfixes privés antérieurs `vtd-collecte-descripteurs` contiennent respectivement 11 et 17 fonctions, 327 et 483 enregistrements dont 29 et 20 descripteurs, avec 10 et 12 octets résiduels de TLV incomplet. Ce sont des vues PCI d’autres démarrages. Les observations MOA du candidat précédent ne contiennent ni le descripteur EFI final en faute ni le couple réservation/titulaire PI en faute. Toute plage précise ou identité de titulaire pour ces deux refus reste inconnue.

| Machine et constat sur 20a5d513 | Décision nouvelle et mesure attendue |
|---|---|
| MSI, succès PCI 16/16, DXE non appelé, veto Runtime, 0/2 DRHD | Pour une cible reconnue, photographier la page, la plage EFI, le type et les attributs. Seul un MMIO exact compatible peut franchir le veto Runtime. Une carte EFI seule ne nomme aucun titulaire. |
| Dynabook, deux succès PCI 21/21, veto PI, 0/4 DRHD | Photographier cible, page, intervalle, type, capacités, attributs et classe de titulaire. Vérifier la persistance de l’exclusion SPI interne DMI, BAR 0xfe010000, commande 0x0402, MSE actif, longueur 0x1000. Rien ne relie cette page au veto observé. |

La remise privée V3 lie chaque exclusion PI à un enregistrement de 40 octets de même rang et même intervalle, sans adresse de handle. Le noyau rejette troncature, incohérence et type inconnu. Les anciennes remises restent lisibles. Le premier veto remplace le premier constat compatible de la même source. Un échec antérieur peut empêcher toute lecture suivante. L’absence de PI sur le chemin natif documenté ne crée aucun droit.

* EFI Runtime qualifie la persistance du mapping firmware. Code, données, réservation indéterminée, plage élargie, adresse virtuelle déjà attribuée, lecture protégée et cache contradictoire restent bloquants sur le nouveau chemin Runtime. Seul le type 11 UC de géométrie exacte et attributs admis peut être confronté au décodeur. La règle de lecture ordinaire reste stricte.
* PI distingue l’image qui réserve et l’éventuel périphérique. Pour une exclusion exacte Reserved ou MMIO, exiger UC, attributs compatibles, carte PI complète et absence de titulaire concurrent. Un couple sans handle exige toujours le titre matériel indépendant. Pour ECAM seulement, reconnaître aussi le producteur du pont unique par le code des protocoles racine et allocation, ou une réservation de plateforme sans appareil dont l’image couvre les deux services DXE. Refuser une image seule inconnue, une occupation partielle ou une identité contradictoire.
* Vérifier séparément MCFG et PCIEXBAR, MCHBAR et les fenêtres voisines, puis le décodeur VT et la portée DMAR avant la DRHD. Les exclusions PCI, SPI, ACPI, RMRR, RAM et les contrôles d’alias restent opposables. Sur BSP seul, vérifier la feuille temporaire RO/NX/UC et son retrait. Aucun changement de domaine, aucun suivi de table DMA héritée. Une observation passive ne délivre aucun bail.
* Un premier essai de correction bloquait même la réservation ECAM de Q35. La preuve par les deux services du cœur DXE a résolu ce cas. La relecture exige désormais cette identification sur Q35. Les parcours synthétiques exercent l’admission jusqu’aux registres et les refus. Q35 réel du banc atteint ECAM 9/9 puis refuse sa DRHD faute de décodeur indépendant. Le contrôle de feuille porte sur les pages xHCI observables. La levée des deux obstacles physiques demeure à vérifier.

Linux 7.4-rc2 local, lu sans modification, écarte certaines grandes fenêtres MMIO d’E820 pour l’allocation PCI et conserve les mappings Runtime (`arch/x86/platform/efi/efi.c:304–340,622–629`). FreeBSD amd64 construit une carte d’appel Runtime avec le cache approprié. Ces politiques de services firmware ne prouvent aucune propriété de décodeur. Aucun code GPL repris. [FreeBSD, efi_create_1t1_map](https://github.com/freebsd/freebsd-src/blob/main/sys/amd64/amd64/efirt_machdep.c#L173) · [UEFI 2.11, GetMemoryMap](https://uefi.org/specs/UEFI/2.11/07_Services_Boot_Services.html) · [PI 1.8, services GCD](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html)

## Console et qualification

Limine 10.8.5 emploie une matrice 8×16, une colonne d’espace et une échelle entière via Flanterm (`common/lib/gterm.c:693,747,801–832`, référence TOSH-SAT.F16 dans le backend). NovaOS dessine directement Spleen 2.3.0 sous BSD-2-Clause, avec notice dans TIERS.TXT. Les dessins 8×16 et 12×24 ont des cellules de 9×18 et 13×26. L’agrandissement entier conserve les proportions. Blanc sur #050c16, contraste théorique voisin de 19,6:1. La surface GOP choisie automatiquement détermine la grille. Le bandeau, la saisie, les jalons précoces, R02, le rapport paginé et le pied QR partagent le tracé sans allocation par glyphe. Une surface précoce trop petite conserve le secours compact 8×8. Le menu Limine, les anciens produits EFI autonomes et le motif de refus préalable au noyau gardent leur rendu propre. La comparaison perceptive sur dalle physique reste à faire. [Licence et provenance](../../../licenses/Spleen.txt) · [1024 × 768](hhdm-compacte.png) · [2048 × 2048](standard.png)

| Banc | Résultat et portée |
|---|---|
| Q35 passif | Neuf verdicts sur l’image exacte, 1/2/4/6/8 vCPU, xAPIC et x2APIC à huit, APIC discontinus, 384 à 1 536 Mio, STANDARD et QR, fragmentation et RAM haute. Le dixième démarrage est le refus Occupied historique. Zéro divergence sur 37 748 736 pixels terminaux automatiques. Le GOP virtuel a choisi 2048 × 2048. Les trois images de comparaison imposent leur résolution de test, dont deux à 1920 × 1080, même ELF. |
| QR et supports | Trois reconstructions indépendantes de 13 pages et 6 166 octets chacune. Compteurs USB/SATA/NVMe stables de nova_start au terminal, zéro écriture, captures réseau passives vides. Le firmware a déjà lu 4 608 octets SATA dans le profil STANDARD. Aucune extrapolation aux PC. [Traces](traces.zip) |
| Hôtes Darwin ARM64 et x86_64 Rosetta | Par cible, essais EFI C, 40 tests Rust de remise/MMIO/présentation/registres/parcours/héritage, deux tests console dont neuf géométries dans les deux ordres couleur, garde de pas, pagination, accents et curseur. Vérification des 48 sélecteurs. |
| ArmVirt GICv2 | Quatre rendez-vous à 1/2/4/8, masques 1/3/15/255, code protégé. Il s’agit du noyau AArch64 de non-régression. |
| Q35 Ethernet isolé | Noyau actif distinct, 12 profils dont 17 échanges et 34 trames en une incarnation, 38 remappages du profil suite, fautes DMA/IRQ, perte du pilote, retrait, quarantaine et témoins de stockage. Les 17 réponses modifiées séparément sont rejetées en relecture. Deux pilotes Ring 3 exercés sur modèle. Par hôte, 13 tests pilotes, 51 services et 14 TCP. 14 contrôles Python du banc. [Captures](ethernet.zip) · [Acteurs](acteurs.json) |

Les essais de rendu de saisie utilisent le code de console sur tampon hôte. Les campagnes interactives historiques complètes 6D/6E, le pilote AArch64 DMA GICv3, UTM et Secure Boot actif sortent de cette matrice ciblée. Chaque campagne utilise le verrou partagé et une copie inactive contrôlée avant/après chaque démarrage puis retirée. Les originaux sont vérifiés. La reproduction consigne aussi les erreurs d’outillage corrigées.

## Décision physique à venir

Après accord uniquement, vérifier le SHA source et identifier le support dédié de même capacité. Sur chaque PC, noter le choix avant de lancer une fois STANDARD puis une fois QR. Photographier le terminal ou R02. Relever les lignes EFI et PI si présentes, la première cause, chaque DRHD, le nombre de pilotes, l’arrêt et les contrôles effectués ou omis. Abandonner devant une anomalie, une activation ou une demande de changement de firmware. Exiger quatre verdicts passifs, zéro activation, les inventaires attendus et des refus explicables. Pour conclure à l’attribution d’une unité, exiger aussi le décodeur concordant, les exclusions, les lectures autorisées et le retrait vérifié. Même quatre succès ponctuels laisseraient à documenter la variabilité du MSI.
