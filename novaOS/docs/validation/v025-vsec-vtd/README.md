# NovaOS v0.25.0 · Intel DevIdle, admission VT-d et Spleen 9 × 18

[English](README.en.md) · [Lecture PCI et limites](attribution.fr.md) · [Comparaison visuelle](console.md) · [Ethernet Q35](ethernet.fr.md) · [Reproduction](reproduire.md) · [Empreintes](SHA256SUMS) · [Wi-Fi](wifi.md) · [Sources](references.md)

**Décision proposée le 4 décembre 2026.** Soumettre le candidat passif commun à la MOE. Conserver `main` à `590cf1f995b1af25fe8664a7c5055890a8f94371`. La dérogation MSI permet le développement. La fusion attend la validation physique des deux ordinateurs et la décision MOE. A8 réseau physique reste fermé.

## Candidat

| Élément | Valeur |
|---|---|
| Branche et base | `codex/v025-ethernet-physique-integre`, base `d99c9eab2f9b1c64e3fafce61d0261bf3ab8188a` |
| Code qualifié | [`1b836c85b83b9991b8769ff095709c2975ef724e`](https://github.com/NaviStorm/NovaOS/commit/1b836c85b83b9991b8769ff095709c2975ef724e) |
| Archive privée relative au parent de OS | `OS-archives/v025-vsec-vtd/novaos-passif.img` |
| Fichier brut x86_64 | 4 005 560 320 octets |
| SHA-256 intégral | `9ea4c34f2e564f39e30d78a4737f0f8e04005f57d763f426290355ed8c197644` |
| Contrôles | Deux constructions distinctes du chargeur et des composants. Quatre fichiers identiques, comparaison intégrale des deux images par `cmp`, double empreinte, relecture de l'archive. [Manifeste](qualification.json) |
| Menu | Diagnostic passif par défaut après 8 s, collecte QR sur choix explicite. Même noyau, option `sans-qr` sur la première entrée. |

Cette image est conservée pour les deux validations matérielles et l'identification exacte du support. Aucune VM permanente n'en dépend. Les octets complets restent nécessaires jusqu'à décision de remplacement et clôture des comparaisons. Le dossier de l'archive occupe 16 404 Kio alloués, empreinte comprise. Le fichier est clairsemé. Utiliser sa longueur logique pour identifier la cible. Aucun support physique n'a été préparé.

## Décision du lecteur

Le [relevé physique précédent](../qualifications-demarrage.md) concerne `37432fca…`. Les deux entrées Dynabook ont franchi SR-IOV puis buté sur 00:14.3, avec 0/4 DRHD admises. Les deux mots observés identifient Intel CNVi DevIdle. L'ancien lecteur refusait ces en-têtes avant lecture du corps. Le candidat contrôle trois mots supplémentaires et exige l'inclusion dans un BAR0 attribué et exclu. Il ne touche jamais à la commande référencée. Toute preuve manquante reste bloquante. Seules les simulations complétées atteignent les six unités VT-d. Aucune nouvelle mesure physique.

Aucun droit ajouté au noyau ou aux applications. Le relevé du lecteur reste interne au noyau. Les 48 sélecteurs, les contrats IPC, les versions, les baux matériels et le refus physique restent inchangés. Le profil Ethernet actif a sa propre image de laboratoire.

## Qualification rejouée

| Périmètre | Résultat et preuve |
|---|---|
| Darwin ARM64 et x86_64 sous Rosetta | Par architecture, 58 tests Rust de remise, photo, MMIO, registres, parcours et héritage, tests EFI C, 3 tests console. Générateur ABI conforme et 48 sélecteurs. [Journaux](traces.zip) |
| PCI, MCFG, SPI | Deux populations de 16 et 21 fonctions. Géométrie partielle, retour dans la chaîne, mono/multifonction, BAR, EFI/PI, contrôles négatifs de titres et de retrait. 24 mutations VF nommées, variations de chaque mot, collisions, cas tronqués et différentiel ancien/nouveau. [Provenance](population.md)  DevIdle et DVSEC, 26 entrées négatives nommées, changements et disparition. [Différentiel](hotes-bar.json) |
| VT-d simulé | Les deux parcours complétés atteignent les 2 et 4 DRHD, unité Ethernet en premier. 5 951 et 12 643 retraits dans les parcours nominaux. Zones interdites et pointeurs témoins intacts. Les registres manquants ont été simulés. |
| Q35 passif | 9/9 verdicts attendus sur le candidat. STANDARD et QR, mémoire fragmentée et haute, 1/2/4/6/8 vCPU, IDs 0/2/4/6 et 0/1/2/4/5/6, xAPIC et x2APIC à huit. Les configurations sont complémentaires. Chaque démarrage rapporte 9 fonctions, 738 retraits vérifiés, zéro incertain, aucun pilote et refus du décodeur VT-d indépendant absent. |
| R02 et HHDM | Le témoin historique fragmenté reproduit Occupied. Avec le même ELF candidat et deux chargeurs de contrôle, l'ancien calcul reproduit [Missing à ffff800100000000](hhdm-ancienne.png). La correction couvre la feuille de 2 Mio à 4 Gio et atteint le verdict en [Full HD](hhdm-corrigee.png) et [1024×768](hhdm-compacte.png). [Marches des tables et variations de placement](comparaison.json) |
| Console et QR | Concordance des pixels contrôlés sur les neuf écrans terminaux Q35 à 2048×2048 et les zones HHDM vérifiées. Full HD à 192×54 cellules, pied compris. Reconstructions optiques QR normale, fragmentée et haute, chacune sur 13 pages pour 6 166 octets. |
| Supports passifs | Intégrité des fichiers USB et témoins SATA/NVMe contrôlée. Compteurs inchangés sur l'intervalle instrumenté, zéro écriture et captures Ethernet vides. Les lectures de chargement précèdent cet intervalle. |
| ArmVirt/GICv2 | Prévol GIC, rendez-vous et code en lecture seule sur 1/2/4/8 CPU. Cette non-régression SMP ne qualifie aucun contrôleur Intel sous ARM. |
| Acteurs et réseau | [Sonde Ring 3](acteurs.json) avec les deux pilotes du candidat, 6 cas valides et 8 refus attendus sur modèles. [Campagne Q35 distincte, mesures et limites](ethernet.fr.md). |
| Magasins | Verrou partagé. Une copie inactive par campagne et profil, contrôle des bases avant et après chaque démarrage, retrait des copies et vérification des originaux. Secure Boot actif, UTM et essais physiques non exécutés. |

Deux contrôles hôtes ont d'abord échoué. Un changement de lien a révélé le second parcours ACS, supprimé et couvert par une assertion d'absence de lecture. Le test de curseur attendait l'ancienne chasse. Il vérifie maintenant les deux largeurs. Les deux suites passent après correction. Les preuves antérieures BAR et SR-IOV ont aussi été relues avec succès. Aucune sonde physique, aucun pilote radio, aucune distribution de firmware, activation SR-IOV, écriture NOVALOGS ou opération sur support réel. La [décision de connectivité](../../reconciliation-v0300/connectivite.md) maintient Ethernet PCIe prioritaire pour v0.25.0 et impose les autres liaisons avant v0.30.0.

## Relevé demandé après accord pour le passif

Sur chaque machine, contrôler le SHA-256 source et identifier la clé dédiée. Conserver la politique de démarrage autorisée. Relever séparément les deux entrées, le nombre de CPU, le verdict, le premier obstacle, le BDF et les mots PCIe, l'état SR-IOV, les décodeurs, chaque DRHD et le compteur de retraits. Photographier les pages utiles. Si la synthèse ne suffit pas, conserver toutes les pages QR. Noter les contrôles omis, l'extinction et le retour éventuel au système habituel. Ne modifier ni clés ni firmware pour obtenir un succès. Sur le Dynabook, relever +16C/+170/+174, le titre BAR0 et le premier refus restant. Sur le MSI, relever tout identifiant constructeur, offset et mots disponibles même si le profil est inconnu. Contrôler FED91000 en premier sur les deux PC. Écarter les valeurs injectées du relevé physique.

Exiger l'absence de R02, zéro pilote, zéro retrait incertain et la lisibilité du motif. Un refus motivé peut valider le diagnostic. L'admission d'une unité demande séparément une route, un propriétaire, des exclusions concordantes, des lectures stables et une dépose vérifiée. Arrêter en cas d'écart. Ni le succès du diagnostic ni les résultats du 82574L ne permettent l'activation physique.
