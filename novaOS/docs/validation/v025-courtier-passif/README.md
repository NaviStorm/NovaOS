# NovaOS v0.25.0 · Candidat physique passif commun

[English](README.en.md) · [Préparation USB et fiche opérateur](operateur.md) · [Reproduction](reproduire.md) · [Empreintes des preuves](SHA256SUMS)

**7 décembre 2026. [Six démarrages passifs réussis, 53 QR vérifiés](physique.md).** [Relecture des preuves](relecture-physique.md). Intégration en attente de décision MOE. A8 physique fermé.

## Préparation du 6 décembre 2026

Aucune écriture de clé, aucun démarrage physique, aucune fusion. Aucun changement du noyau, du chargeur ou des pilotes.

| Identité | Valeur |
|---|---|
| Source | `abd6ed0639f36eca99e6272cb21b9a8ff5b7a616` sur `codex/v025-ethernet-physique-integre` |
| Archive privée depuis OS | `../OS-archives/v025-courtier-passif/novaos-passif.img` |
| Taille logique | 4 005 560 320 octets |
| SHA-256 intégral | `965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b` |
| Destination | Même image x86_64 UEFI pour MSI GE62 6QC et Dynabook TECRA A50-J |

Conserver cette image comme référence des six démarrages. À l'archivage, 34 592 blocs de 512 octets alloués au fichier clairsemé. Cette mesure inclut les blocs éventuellement partagés. Retrait après remplacement validé et vérification des dépendances. Le dépôt public contient les preuves et la recette.

## Contrôles nouveaux

- Révision locale et distante identique au départ. Aucun écart de source NovaOS hors documentation par rapport au code qualifié `4cd3817e`. Deux constructions complètes dans des répertoires distincts. Comparaison octet par octet, deux SHA-256 identiques et relecture indépendante de l'archive. Voir [construction](construction.json) et [contrôle de l'image](controle.json).
- GPT primaire et secondaire, ESP FAT32, EFI, noyau, menu, notices et huit emplacements NOVALOGS vierges vérifiés. Les trois entrées désignent le même ELF par BLAKE2b. Le chargeur lie sa configuration. Ce contrôle ne certifie pas une signature OEM.
- L'ELF de travail non dépouillé des deux compilations est identique entre elles. Sa SHA-256 diffère du [témoin de pile antérieur](../v025-courtier-ethernet/pile.txt). La comparaison textuelle initiale de ce relevé a donc échoué. L'ancien intermédiaire a été nettoyé, la cause exacte de cet écart reste inconnue. Le contrôle du prologue donne à nouveau 49 368 octets hors registres sauvegardés, sans prétention de borne globale. Un second dépouillement de chaque ELF rend exactement le noyau embarqué déjà qualifié, SHA-256 `02c0b1d1f8e024de9828598a9f8e2951bebde501254f54966c9ec51d18608a21`. L'image entière correspond aussi à la référence.
- 75 tests réussis par cible Darwin arm64 native et x86_64 sous Rosetta. Surveillance R05 (1), mémoire héritée (1), remise et exclusions (25), MMIO (16), parcours natif (32). Le rejeu PEG correspond au témoin sur les deux cibles, avec veto DMA/IRQ/USB et douze refus attendus. Deux tests supplémentaires du vérificateur de premier échange réussis hors réseau. Générateur ABI vérifié, 48 sélecteurs.

## Régressions critiques relues sans redémarrage

La [qualification précédente](../v025-courtier-ethernet/qualification.md) porte sur la même image passive intégrale, les mêmes modes, la même architecture et les mêmes restrictions. Les 39 empreintes ont été revérifiées. Les vérificateurs de traces, HHDM et Ethernet avec exigence réseau ont été réexécutés hors ligne. Aucune VM ni copie firmware nouvelle.

| Domaine | Preuve et limite |
|---|---|
| Q35 passif | Dix verdicts PASSIF OK sur le candidat. STANDARD, QR et QR brut, xAPIC/x2APIC, 1/2/4/6/8 CPU, y compris 0/2/4/6. Masques en ligne complets avant stationnement, étape 5 sans erreur, au moins deux IRQ locales. Aucun compteur de rendez-vous absent n'est reconstitué. |
| Mémoire et refus | Ancien témoin fragmenté R02 attendu. Passage des cas corrigés, traduction haute à 4 Gio et contre-épreuve HHDM à trois démarrages archivés. Recalcul des attributs RO/NX/UC et du retrait terminal à partir des entrées de pages et du PAT du cas STANDARD instrumenté. Zéro retrait incertain dans les dix cas. |
| R05 | Test de progression et de panne rejoué sur hôte. [Horloge historique](../v025-courtier-ethernet/horloge.txt) identique au témoin de correction, ancien échec simulé au retrait 4 379, variante corrigée à 4 999. Ces durées simulées ne mesurent aucun PC. |
| Supports et réseau | Compteurs d'écriture et FLUSH nuls sur les trois témoins Q35. Captures Ethernet passives limitées aux en-têtes PCAP. Les treize scénarios Ethernet actifs archivés concernent un binaire Q35 distinct, exclu de l'image. |
| Autres contrôles | Reconstruction QR et pixels vérifiés dans les preuves précédentes. Quatre rendez-vous ArmVirt/GICv2 relus comme non-régression du code commun. Cette image est exclusivement x86_64. |

## Périmètre de sécurité

Le [menu](../../../boot/preparation-a8/candidat.py) ouvre le diagnostic passif. Les paquets pilotes embarqués servent à l'identification en Ring 3. Zéro pilote Ethernet actif, aucun prêt DMA ou IRQ supplémentaire, aucun remplacement de racine OEM. Le [chemin de reprise Q35](../../../kernel/src/main.rs) exige une option de compilation absente. La [sortie optique](../../../kernel/src/admission_a8.rs) reste en RAM. Malgré le nom de la dépendance de collecte USB, le profil d'export Q35 est absent. Aucune écriture native sur NOVALOGS ni sur les disques internes. Le veto GM107 reste en vigueur.

Les contrôles virtuels ne démontrent pas les accès physiques du firmware, la protection DMA continue, la remise d'une racine inconnue ou la compatibilité Secure Boot OEM. Aucun essai physique, câble, changement UEFI, essai de charge exhaustif ou nouvelle campagne passive. Ces limites décrivent le laboratoire du 6 décembre. La clôture physique du lendemain couvre les deux ordinateurs en mode passif.
