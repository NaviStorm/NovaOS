# Ethernet actif sur Q35 et remise ALX / Intel

[English](ethernet.en.md) · [Bilan](README.md) · [Reproduction](reproduire.md) · [Captures et contrôles](ethernet.zip) · [Mesures / Measurements](mesures-reseau.json)

## Décision

Les 13 scénarios de `lot_ethernet.py --double` réussissent sur le 82574L émulé. Le contrôle `--exiger-reseau` est positif. Il exige les deux charges du candidat et relit séparément les 930 trames de la [référence](../v025-geometrie-ecam/ethernet.zip). Les cas de refus réussissent si le confinement attendu est observé. L'image USB passive ne contient aucune activation de ce banc.

Le noyau chargé pendant les 13 essais porte l'empreinte `3bad78d35034a2883042a65f02fcc1777567040ffd028d48bb8a931c41d9240f`. Le support virtuel des deux charges porte l'empreinte `d13c66f50c43c2666a366920d06e0bd7f02da2e6211c9a1315cd8e2fec8ea48d`. Chaque `controle.json` identifie sa propre image, les deux observations du stockage, les contrôles de tables et le pair. Le banc maintient le confinement macOS et le lien AF_UNIX privé, sans TAP, pont ni sortie IP. Une seule copie 5M inactive a servi aux 13 démarrages sous verrou partagé. Les contrôles de PK, KEK, db, dbx et des exceptions OVMF sont chaînés dans `ovmf.json`. Copie retirée, originaux relus et verrou libéré.

Le [refus MSI-X et son correctif](retrait-msix.md) sont conservés séparément. Le tableau porte uniquement sur la campagne finale.

## Mesures sur les captures nouvelles

`ethernet.pcap` contient les deux sens avant les pertes du banc. `livraison.pcap` des deux charges contient les seules émissions livrées au pair. Les numéros TX commencent à 1. Le [lecteur](../../../tests/vtd_natif/verifier_bar.py) rapproche les octets, l'ordre et les journaux. Le [contrôle négatif](../../../tests/vtd_natif/verifier_attribution.py) refuse chacune des 319 réponses modifiées séparément et une substitution simultanée dans les deux témoins.

| Mesure | suite | prolonge |
|---|---:|---:|
| Trames avant pertes, deux sens | 930 | 2 142 |
| Émises par NovaOS / livrées | 611 / 608 | 1 500 / 1 496 |
| Du pair vers NovaOS | 319 | 642 |
| TX écartées | 7, 8, 25 | 7, 8, 30, 38 |
| Premier au dernier paquet du pair, ms | 142 232 | 157 297 |
| Reprise TCP IPv4 / IPv6, horloge du pair, ms | 2 449 / — | 2 879 / 2 685 |
| Attente avant réemploi du tuple, ms | 124 024 | 124 022 |
| Remappages IRQ Ethernet | 1 111 | 2 355 |

Reprises TCP PCAP, rang perdu → rang livré et délai. 25 → 162 (2 448 756 µs), 30 → 227 (2 879 359 µs), 38 → 228 (2 685 214 µs). Les autres pertes concernent les renouvellements DHCP. Les durées incluent les attentes imposées et excluent l’expiration après le dernier paquet. Aucune mesure de débit physique.

Dans chaque charge, le pilote, le service Ethernet, le client réseau et deux applications SDK ont cinq PID Ring 3 distincts et cinq sorties réussies. Les scénarios couvrent UDP, résolution, baux et expiration. La charge prolongée vérifie la reprise à T2 sur les serveurs autorisés, RA/SLAAC, la communication hors préfixe et le retrait de route. Elle termine 600 tours TCP (96 IPv4 puis 240, 72, 64 et 128 IPv6). Les quatre flux IPv6 renvoient respectivement 5 543, 1 865, 1 256 et 2 818 octets. Un autre flux progresse pendant la perte. Le troisième SYN au quota de deux reste sans admission, puis une tentative réussit après libération. Aucun doublon en transit n'a été observé dans cette exécution.

Comparaison avec la [charge précédente](../v025-vsec-vtd/ethernet.zip), avant → après. rx 642 → 642, tx_hors_tcp6 221 → 223, tx_tcp6_ack 508 → 508, tx_tcp6_controle 10 → 10, tx_tcp6_donnees 506 → 506, tx_tcp6_fenetre 241 → 253. La variation de fenêtre est comptée sur les ACK purs à séquence et acquittement inchangés. Sa cause temporelle reste inconnue.

## Retraits et erreurs

| Cas | Observation vérifiée |
|---|---|
| suite, prolonge | Retour des crédits, fermeture, invalidations, contexte et route IRQ retirés, FSTS nul. Huit pages réallouées au CPU avec marques distinctes et reste nul sous contrôle QMP. |
| icmp, udp4, msix | Un échange et huit pages restituées par cas. |
| multi-icmp | Deux incarnations, domaines 1 puis 3, deux échanges et deux restitutions de huit pages. Le domaine bloc continue pendant le retrait Ethernet. |
| multi-faute, dmafaute | Faute du RID 0038, cause 6, aux IOVA 10000h et 5000h respectivement. Quarantaine sans réemploi. Le témoin bloc indépendant reste utilisable dans le premier cas. |
| irqinattendue, piloteperdu | Interruption sans notification hors session ou disparition du pilote après un échange. Masquage, invalidation et quarantaine sans réemploi. |
| sata, nvme, xhci | Refus sur activité héritée ou absence de remise. Aucun paquet et commandes PCI protégées inchangées. |

Au total, 3 084 trames avant pertes dans les 13 scénarios. Le témoin interne conserve son empreinte. Ses compteurs de lecture, écriture et FLUSH restent nuls sur les intervalles observés. Le disque de données jetable distinct en lecture seule comptabilise 273 lectures pour multi-icmp et 5 pour multi-faute sans écriture ni FLUSH supplémentaire. Les compteurs du disque de démarrage restent stables sur ces deux intervalles. Aucune extrapolation au firmware physique.

## Producteurs de preuves physiques

Deux lectures égales pouvaient encadrer un retrait suivi d'une restitution à l'identique. Le [producteur privé](../../../user/ethernet-pci/producteur.rs) exige une séquence du gestionnaire sous bail exclusif. Elle couvre BAR, PHY, pages, domaine et route. Toute mutation la rend impaire puis la fait avancer, sans réemploi dans l'incarnation. Sans suivi, à épuisement ou en cours de mutation, le gestionnaire doit refuser la preuve. Le collecteur exige la même valeur paire non nulle avant et après les lectures, y compris pour réunir repos et transition MSI remappée. Une transition sans changement ne suffit pas. Par défaut, le producteur refuse de délivrer une preuve.

Les [tests permanents](../../../tests/ethernet_pci/validation.rs) exercent ces refus sur hôte. Les deux architectures Darwin passent chacune 86 tests réseau (57 service, 14 pilotes, 15 TCP). Les 19 tests Python initiaux sont complétés par 5 tests de retrait lors de la relecture finale. La [sonde Ring 3](acteurs.json) emploie le noyau historique du banc et les deux pilotes du candidat sur modèles (6 succès, 8 refus). La séquence constante de l'acteur exclusif modélisé ne prouve aucune surveillance du matériel. Pour ALX B0 et I219 TGP, il reste à acquérir les titres physiques, observer toutes les mutations, établir l'état PHY, le repos des anneaux, le remappage IRQ, les invalidations du domaine et la restitution. Aucun nouveau droit, aucun essai physique. A8 réseau reste fermé.
