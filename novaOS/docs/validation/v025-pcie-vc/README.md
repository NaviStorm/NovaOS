# NovaOS v0.25.0 · Virtual Channel et admission passive VT-d

[English](README.en.md) · [Attribution](attribution.fr.md) · [Catalogue PCIe](catalogue.md) · [Ethernet](ethernet.fr.md) · [Console](console.md) · [Reproduction](reproduire.md) · [Empreintes](SHA256SUMS)

**Décision proposée le 4 décembre 2026.** Soumettre l'image passive commune aux quatre validations MSI et Dynabook. Garder la branche de développement séparée. A8 réseau physique reste fermé. Les essais du parent sont consignés au [registre permanent](../qualifications-demarrage.md) et la dérogation MSI est levée.

## Image à identifier

| Élément | Valeur |
|---|---|
| Base acceptée et intégrée dans main par avance directe | `7d7e9ea8f082063edc24b8f81582d37e91229f7a` |
| Branche réutilisée | `codex/v025-ethernet-physique-integre` |
| [Code qualifié](https://github.com/NaviStorm/NovaOS/commit/db71f4fad39965763a402da3c7c58707f9fcdaaf) | `db71f4fad39965763a402da3c7c58707f9fcdaaf` |
| Archive privée, chemin depuis le parent du dépôt | `OS-archives/v025-pcie-vc/novaos-passif.img` |
| Taille brute x86_64 | 4 005 560 320 octets |
| SHA-256 complet | `fab25cc799538383d247565a44d93d64ce562435a12bf805c097ec2265d23c43` |
| Menu | Diagnostic passif par défaut après 8 s, entrée QR sur choix explicite. Même ELF. |

Deux constructions séparées de Limine et des composants, quatre fichiers identiques, comparaison complète des deux images puis de l'archive privée contre l'image testée. Les [mesures de construction](construction.json) et les [empreintes des composants](qualification.json) permettent le contrôle. L'archive clairsemée occupe 19 Mio alloués à sa création. Conserver cet exemplaire pour identifier les prochains essais. Réexaminer après remplacement validé, contrôle de la reproductibilité et des dépendances. Aucun disque virtuel de campagne n'est nécessaire pour relire les résultats.

## Ce que le correctif établit

Les deux derniers arrêts d'attribution au mot VC version 1 provenaient de son absence dans la liste du lecteur. La [comparaison avec le parent](hotes-bar.json) montre que le candidat analyse une structure cohérente et continue à refuser les contradictions. VC décrit l'arbitrage du trafic. Un lien mémoire RCLD ajoute une exclusion. Aucun de ces constats ne délègue de droit.

| Preuve | Résultat et frontière |
|---|---|
| Physique, image précédente `bbc3949a` | STANDARD et QR réussis sur les deux PC. MSI 13 retraits par démarrage, Dynabook 1 016. Aucun R02, pilote actif ou retrait incertain. Deux exclusions I²C confirmées. **0/6 DRHD admises**. |
| [Populations complétées](population.md) | 37/37 fonctions, MCHBAR puis 2+4 unités corroborées dans le modèle. FED91000 en premier. Corps VC, successeurs et réponses VT-d simulés. Aucune conclusion physique supplémentaire. |
| [Registre des versions](capacites.md) | 59 positions recensées. Sur chaque hôte les 1 048 541 couples hors profil sont refusés avant lecture du corps. 35 couples entrent dans une analyse conditionnelle. Couverture des révisions récentes limitée par les [sources accessibles](references.md). |
| Darwin ARM64 et x86_64 sous Rosetta | Par architecture, 70 essais Rust de remise, photo, MMIO, registres, parcours et héritage, contrôles EFI C et 3 essais console. MCFG partielle, listes non monotones, EFI/PI, SPI, BAR actifs et non assignés, ReBAR, SR-IOV, VSEC, DVSEC et VC/MFVC. ABI conforme, 48 sélecteurs. [Journaux](traces.zip). |
| Q35 passif | **9/9** verdicts attendus. STANDARD à 4, QR à 2, compléments à 1, 6 et 8 vCPU, mémoire fragmentée sur les deux entrées à 4, mémoire haute à 4 et 2. xAPIC, dont ID 0/2/4/6 et 0/1/2/4/5/6, x2APIC à 8. Chaque cas donne 9 fonctions, 738 retraits RO/NX/UC vérifiés, zéro incertain et zéro pilote. Refus attendu du décodeur VT-d indépendant absent. |
| R02 | Le témoin fragmenté antérieur reproduit Occupied. Avec le même noyau candidat et les variantes de contrôle du chargeur, l'ancien HHDM reproduit [Missing à ffff800100000000](hhdm-ancienne.png). Le correctif couvre la feuille de 2 Mio à 4 Gio. [Marches de tables](comparaison.json). |
| Console et QR | Zéro pixel divergent sur les neuf écrans terminaux à 2048×2048. [Full HD](hhdm-corrigee.png) conserve Spleen 8×16, cellules 9×18, 213×60 pied compris. [Format compact](hhdm-compacte.png). Trois reconstructions optiques, normale, fragmentée et haute, chacune de 6 166 octets sur 13 pages. |
| Supports passifs | Images USB et témoins SATA/NVMe inchangés. Compteurs stables sur l'intervalle instrumenté et captures Ethernet vides. Des lectures de chargement précèdent la fenêtre, dont 4 608 octets sur le témoin interne du cas STANDARD. |
| ArmVirt/GICv2 | Prévol cohérent, rendez-vous et protection du code sur 1/2/4/8 vCPU. Ce test vérifie le SMP AArch64. |
| Ethernet séparé | [Sonde Ring 3](acteurs.json) sur modèles, six succès et huit refus. [Treize scénarios Q35](ethernet.fr.md) conformes, contrôle MSI-X, révocation, quarantaine et réemploi. Relecture positive avec `--exiger-reseau`. |
| Magasins | Verrou partagé, une copie inactive par banc et profil, contrôle des bases avant et après chaque démarrage, retrait des copies et vérification des originaux. |

Aucun nouvel essai physique, aucune écriture NOVALOGS, aucun essai Secure Boot actif ou UTM. Q35 ne présente pas les deux corps VC réels. Les lignes de détail correspondantes restent à vérifier sur les dalles. L'[audit post-quantique](../../reconciliation-v0300/cryptographie/README.md) et la [feuille de route](../../reconciliation-v0300/proposition.md) restent en vigueur. Aucun développement cryptographique. Ethernet PCIe reste prioritaire.

## Relevé attendu après accord MOE

1. Sur macOS, depuis le dépôt, vérifier `(cd ../OS-archives/v025-pcie-vc && shasum -a 256 -c SHA256SUMS)`. Confirmer la clé dédiée et sa capacité. Conserver les réglages et clés du firmware. Consigner la vérification éventuelle du support écrit.
2. Démarrer ponctuellement STANDARD puis QR sur le MSI GE62 6QC et sur le Dynabook TECRA A50-J. Noter pour chaque démarrage l'entrée, la date, la résolution, le dernier jalon et le verdict. Photographier la synthèse et les détails VC ou le premier refus. Conserver la série QR si nécessaire.
3. Vérifier les BDF, en-têtes, trois mots de port, triplets, états et tables. Identifier la vraie suite à +140 sur MSI et +260 sur Dynabook. Sur Dynabook relever aussi les deux exclusions 00:15.0 et 00:15.2. Relever le premier obstacle, les compteurs et chaque unité, d'abord FED91000 si attribuable. Exiger titre, route, exclusions, stabilité, cinq registres et retrait vérifié pour compter une admission.
4. Exiger la lisibilité, l'absence de R02, zéro pilote et zéro retrait incertain. Un refus explicite peut valider le diagnostic tout en laissant l'unité fermée. Arrêter en cas d'écart. Consigner l'extinction, le retour éventuel à Windows et les contrôles omis. Attendre les quatre résultats et la validation MOE avant toute intégration. Aucun de ces essais n'autorise le réseau physique.
