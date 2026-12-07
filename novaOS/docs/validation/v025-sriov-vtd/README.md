# NovaOS v0.25.0 · SR-IOV, admission VT-d et console

[English](README.en.md) · [Lecture PCI et limites](attribution.fr.md) · [Comparaison visuelle](console.md) · [Ethernet Q35](ethernet.fr.md) · [Reproduction](reproduire.md) · [Empreintes](SHA256SUMS)

**Décision proposée le 4 décembre 2026.** Soumettre le candidat passif commun à la MOE. Conserver `main` à `590cf1f995b1af25fe8664a7c5055890a8f94371`. La dérogation MSI permet le développement. La fusion attend la validation physique des deux ordinateurs et la décision MOE. A8 réseau physique reste fermé.

## Candidat

| Élément | Valeur |
|---|---|
| Branche et base | `codex/v025-ethernet-physique-integre`, base `347973937893df88aa15a07e3b4381e91451c3b0` |
| Code qualifié | [`ade09eb544338aa086d46200c6474462aca4018b`](https://github.com/NaviStorm/NovaOS/commit/ade09eb544338aa086d46200c6474462aca4018b) |
| Archive privée relative au parent de OS | `OS-archives/v025-sriov-vtd/novaos-passif.img` |
| Fichier brut x86_64 | 4 005 560 320 octets |
| SHA-256 intégral | `37432fca6e5c6adc9aabfd2258cf3588f6c5b0693b1549b5522ec335aa85800c` |
| Contrôles | Deux constructions distinctes du chargeur et des composants. Quatre fichiers identiques, comparaison intégrale des deux images par `cmp`, double empreinte, relecture de l'archive. [Manifeste](qualification.json) |
| Menu | Diagnostic passif par défaut après 8 s, collecte QR sur choix explicite. Même noyau, option `sans-qr` sur la première entrée. |

Cette image est conservée pour les deux validations matérielles et l'identification exacte du support. Aucune VM permanente n'en dépend. Les octets complets restent nécessaires jusqu'à décision de remplacement et clôture des comparaisons. Le dossier de l'archive occupe 16 356 Kio alloués, empreinte comprise. Le fichier est clairsemé. Utiliser sa longueur logique pour identifier la cible. Aucun support physique n'a été préparé.

## Décision du lecteur

Le [relevé Dynabook](../qualifications-demarrage.md) concerne uniquement `dce5dc0e…`. L'ancien lecteur opposait un veto sur l'identifiant SR-IOV avant la lecture du contrôle. Le nouveau sépare présence, activité et attribution des pages CPU. Une PF cohérente dont les VF sont désactivées peut laisser continuer l'inventaire. Les VF actives, les plages concurrentes sans preuve et les changements d'état bloquent. Le mot observé seul ne permet pas de prédire le prochain verdict. [Comparaison sur les mêmes entrées](hotes-bar.json) · [Références](references.md)

Aucun droit ajouté au noyau ou aux applications. Les nouveaux relevés et la séquence du courtier sont privés. Les 48 sélecteurs, les contrats IPC, les versions, les baux matériels et le refus physique restent inchangés. Le profil Ethernet actif a sa propre image de laboratoire.

## Qualification rejouée

| Périmètre | Résultat et preuve |
|---|---|
| Darwin ARM64 et x86_64 sous Rosetta | Par architecture, 53 tests Rust de remise, photo, MMIO, registres, parcours et héritage, tests EFI C, 3 tests console. Générateur ABI conforme et 48 sélecteurs. [Journaux](traces.zip) |
| PCI, MCFG, SPI | Deux populations de 16 et 21 fonctions. Géométrie partielle, retour dans la chaîne, mono/multifonction, BAR, EFI/PI, contrôles négatifs de titres et de retrait. 24 mutations VF nommées, variations de chaque mot, collisions, cas tronqués et différentiel ancien/nouveau. [Provenance](population.md) |
| VT-d simulé | Les deux parcours complétés atteignent les 2 et 4 DRHD, unité Ethernet en premier. 5 951 et 12 643 retraits dans les parcours nominaux. Zones interdites et pointeurs témoins intacts. Les registres manquants ont été simulés. |
| Q35 passif | 9/9 verdicts attendus sur le candidat. STANDARD et QR, mémoire fragmentée et haute, 1/2/4/6/8 vCPU, IDs 0/2/4/6 et 0/1/2/4/5/6, xAPIC et x2APIC à huit. Les configurations sont complémentaires. Chaque démarrage rapporte 9 fonctions, 738 retraits vérifiés, zéro incertain, aucun pilote et refus du décodeur VT-d indépendant absent. |
| R02 et HHDM | Le témoin historique fragmenté reproduit Occupied. Avec le même ELF candidat et deux chargeurs de contrôle, l'ancien calcul reproduit [Missing à ffff800100000000](hhdm-ancienne.png). La correction couvre la feuille de 2 Mio à 4 Gio et atteint le verdict en [Full HD](hhdm-corrigee.png) et [1024×768](hhdm-compacte.png). [Marches des tables et variations de placement](comparaison.json) |
| Console et QR | Zéro pixel divergent sur les neuf écrans terminaux Q35 2048×2048 et les témoins HHDM contrôlés. À 1080 lignes, passage de 41 à 49 lignes de console. QR normal, fragmenté et haut reconstruits optiquement, 13 pages et 6 166 octets par série. |
| Supports passifs | Intégrité des fichiers USB et témoins SATA/NVMe contrôlée. Compteurs inchangés sur l'intervalle instrumenté, zéro écriture et captures Ethernet vides. Les lectures de chargement précèdent cet intervalle. |
| ArmVirt/GICv2 | Prévol GIC, rendez-vous et code en lecture seule sur 1/2/4/8 CPU. Cette non-régression SMP ne qualifie aucun contrôleur Intel sous ARM. |
| Acteurs et réseau | [Sonde Ring 3](acteurs.json) avec les deux pilotes du candidat, 6 cas valides et 8 refus attendus sur modèles. [Campagne Q35 distincte, mesures et limites](ethernet.fr.md). |
| Magasins | Verrou partagé. Une copie inactive par campagne et profil, contrôle des bases avant et après chaque démarrage, retrait des copies et vérification des originaux. Secure Boot actif, UTM et essais physiques non exécutés. |

Un premier test hôte ajouté visait par erreur un en-tête nul hors du corps AER. Le lien synthétique corrigé pointe à +1A0h dans le corps commençant à +180h. Les deux suites ont vérifié le refus avant les essais invités. Le premier essai de ce test n'a exercé aucun magasin.

## Relevé demandé après accord pour le passif

Sur chaque machine, contrôler le SHA-256 source et identifier la clé dédiée. Conserver la politique de démarrage autorisée. Relever séparément les deux entrées, le nombre de CPU, le verdict, le premier obstacle, le BDF et les mots PCIe, l'état SR-IOV, les décodeurs, chaque DRHD et le compteur de retraits. Photographier les pages utiles. Si la synthèse ne suffit pas, conserver toutes les pages QR. Noter les contrôles omis, l'extinction et le retour éventuel au système habituel. Ne modifier ni clés ni firmware pour obtenir un succès.

Exiger l'absence de R02, zéro pilote, zéro retrait incertain et la lisibilité du motif. Un refus motivé peut valider le diagnostic. L'admission d'une unité demande séparément une route, un propriétaire, des exclusions concordantes, des lectures stables et une dépose vérifiée. Arrêter en cas d'écart. Ni le succès du diagnostic ni les résultats du 82574L ne permettent l'activation physique.
