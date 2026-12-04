# Quand poursuivre malgré une base nulle

[English](attribution.en.md) · [Rapport](README.md) · [Sources techniques](references.md) · [Résultats machine](hotes-bar.json)

## Établissement du défaut et limites de causalité

Sur l'image `9ea4c34f…`, le [relevé Dynabook](../qualifications-demarrage.md) donne deux arrivées sans R02, 167 retraits vérifiés, zéro incertitude, zéro pilote, 0/4 DRHD. Le contrôle CNVi franchi concorde avec les cinq mots observés à 00:14.3 aux déplacements 164, 168, 16C, 170 et 174 en hexadécimal, respectivement `0001000B 01400010 00000000 31800001 00000800`. Le déplacement annoncé 318h tient dans BAR0 `603D164000 + 4000h`. Le lecteur contrôle le descripteur sans lire sa cible.

Le refus suivant est reproductible à 0000:00:15.0, 8086:A0E8, en-tête 80h. PCI Command 0004h donne MSE=0, BME=1. Les mots 00000004 et 00000000 à +10h/+14h décrivent un BAR mémoire 64 bits de base nulle. Le [différentiel](../../../boot/preparation-a8/comparer_inactif.py) rejoue les mêmes entrées contre `7519a841` et le lecteur actuel. L'ancien rapprochement s'arrêtait sur toute base typée nulle avant de distinguer le décodage et le titre. Il refuse les trois variantes. Le nouveau franchit seulement la variante stable, documentée, MSE coupé et titre conservé. MSE actif et titre manquant produisent chacun un refus distinct.

Le [QR EFI antérieur](../../../boot/preparation-a8/rejeu_bar/dynabook.pci) décrivait la même fonction avec Command 0006h et BAR0 brut `603D16F004`, ressource `603D16F000 + 1000h`. L'allocation Windows est encore différente. Les observations ne datent ni une éventuelle désassignation ni son auteur. Elles expliquent pourquoi la taille et la plage antérieure comptent. Seule la remise EFI du démarrage en cours peut fournir le titre testé. Une photographie ancienne ne peut combler son absence. Si EFI refuse déjà l'attribution avant la remise, ce refus demeure.

Le refus générique apparaît dans [a4a9094a](https://github.com/NaviStorm/NovaOS/commit/a4a9094a6086d0369de7c32775207c762195e954). Sa présence identifie l’origine de la décision logicielle. L’affectation physique antérieure reste à établir pour ce démarrage.

## Règle implémentée

| Observation stable | Conséquence pour l'inventaire CPU |
|---|---|
| Emplacement absent selon la disposition documentée | Non implémenté pour ce profil. Un zéro nu ailleurs reste indéterminé. |
| Type établi, base nulle | Refus sauf preuve restreinte ci-dessous. Ne jamais mapper zéro. |
| Base attribuée, MSE=0 | Réserver la plage justifiée même si le décodage est coupé. |
| Base attribuée, MSE=1 | Vérifier taille, route et collisions. La permission de décoder seule ne prouve aucune propriété. |
| Ressource fixe | Appliquer son propre titre, notamment SPI. Aucune dérogation sur un BAR voisin. |
| Collision, dérive, largeur, route ou propriétaire incertain | Arrêt du chemin dépendant. Aucun rattrapage par une lecture favorable ultérieure. |

Le [profil](../../../boot/preparation-a8/bar_passif.rs) cible les fonctions PCI visibles Intel Serial IO I²C du segment et bus zéro, D21:F0–3 A0E8–EB ou D25:F0–1 A0C5–C6, classe 0C8000, révisions 00/10/20, type 0. Aucune sélection par marque de PC ou adresse physique. L'exception passive exige simultanément les conditions suivantes.

1. Deux vues concordent, MSE=0, BAR0=4/0, disposition et capacités reconnues, aucun redimensionnement ambigu. Contrôler les formes admises des descripteurs de veille sans suivre leurs pointeurs. Les deux derniers emplacements documentés absents doivent être nuls. Un second BAR optionnel nul et sans titre reste de présence indéterminée, sans décodage. S'il est attribué, rapprocher et exclure sa plage séparément.
2. Conserver pour ce BDF et ce registre un titre EFI mémoire du même démarrage de 4 Kio, direct, non nul, borné, inclus dans une seule racine prouvée, sans autre recouvrement ni translation non établie. Le registre des exclusions reste intact. Aucun accès à la page historique, aucun dimensionnement par écriture, aucune réassignation.
3. Le [rapprochement](../../../boot/preparation-a8/ressources_natives.rs) et le [suivi inter-inventaires](../../../kernel/src/memory/mmio_passif.rs) comparent les observations avant de poursuivre vers les apertures. La commande entière, dont BME, compte. Dérive, échec d'allocation, lecture ou retrait incertain bloquent la suite. Les observations discrètes ne détectent pas une mutation transitoire entièrement entre deux lectures.
4. La [synthèse](../../../kernel/src/admission_a8.rs) distingue le relevé EFI, l'état CPU, MSE/BME, l'exclusion maintenue et les refus. BME actif laisse un risque DMA. Ni le contrôle CPU ni l'absence de pilote NovaOS ne démontrent l'inactivité de l'appareil, le drainage du firmware ou l'isolation des interruptions. Aucun prêt, aucune activation.

## Jusqu'aux unités VT-d

Les [tests du profil](../../../boot/preparation-a8/rejeu_bar/inactives.rs) croisent titre, MSE et BME, second BAR, absence ambiguë, collisions, changements et translations. Les [populations](../../../boot/preparation-a8/rejeu_bar/populations.rs) couvrent les 37 fonctions projetées, les refus par perte de titre, les fenêtres fixes, SR-IOV, VSEC et une deuxième instance I²C à 00:15.2, également simulée sans base. L'essai change séparément BME, la base et un descripteur entre inventaires. Chaque écart interdit la poursuite, même après retour apparent. Les autres familles, fonctions cachées, variantes et capacités inconnues gardent leurs refus. Les futures observations doivent établir leur propre preuve.

**Simulation enrichie.** Les projections partielles du MSI (16) et du Dynabook (21) ont été recoupées avec les archives disponibles. Les champs manquants, dont les titres nécessaires au cas favorable, sont synthétiques. Voir la [provenance de la projection de départ](../v025-vsec-vtd/population.md) et les ajouts ci-dessus. Après ECAM et exclusions, le lecteur contrôle MCHBAR, confronte décodeurs et DRHD, traite d'abord FED91000 sur ces topologies puis vérifie individuellement VER, CAP, ECAP, GSTS, FSTS sur 2 puis 4 unités. Les valeurs injectées 10h, 1234h, Ah, 0, 0 testent la lecture. Le simulateur vérifie les adresses effectivement touchées, chaque retrait RO/NX/UC et l'absence de lecture des cibles SPI, CNVi, I²C et des tables héritées. Aucun de ces résultats n'atteste la machine réelle. La première donnée discriminante reste le titre EFI courant de 00:15.0 et la stabilité de la vue CPU.
