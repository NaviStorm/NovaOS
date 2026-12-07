# Ethernet actif sur Q35 et remise ALX / Intel

[English](ethernet.en.md) · [Bilan](README.md) · [Reproduction](reproduire.md) · [Captures et contrôles](ethernet.zip)

## Décision

Les 13 scénarios de `lot_ethernet.py --double` réussissent sur le 82574L émulé. Le contrôle `--exiger-reseau` est positif. Il exige les deux charges du candidat et relit séparément les 930 trames de la [référence](../v025-geometrie-ecam/ethernet.zip). Les cas de refus réussissent si le confinement attendu est observé. L'image USB passive ne contient aucune activation de ce banc.

Le noyau chargé pendant les 13 essais porte l'empreinte `48857956624a5e4ef0e82390cca480c4c843a86d8f7ebaf92e76da7f7b420d79`. Le support virtuel des deux charges porte l'empreinte `263909029c85ddedcb23a4c7f27f2e7227c78076fa67aad7946eeb9c48e71cc3`. Chaque `controle.json` identifie sa propre image, les deux observations du stockage, les contrôles de tables et le pair. Le banc maintient le confinement macOS et le lien AF_UNIX privé, sans TAP, pont ni sortie IP. Une seule copie 5M inactive a servi aux 13 démarrages sous verrou partagé. Les contrôles de PK, KEK, db, dbx et des exceptions OVMF sont chaînés dans `ovmf.json`. Copie retirée, originaux relus et verrou libéré.

## Mesures sur les captures nouvelles

`ethernet.pcap` contient les deux sens avant les pertes du banc. `livraison.pcap` des deux charges contient les seules émissions livrées au pair. Les numéros TX commencent à 1. Le [lecteur](../../../tests/vtd_natif/verifier_bar.py) rapproche les octets, l'ordre et les journaux. Le [contrôle négatif](../../../tests/vtd_natif/verifier_attribution.py) refuse chacune des 319 réponses modifiées séparément et une substitution simultanée dans les deux témoins.

| Mesure | suite | prolonge |
|---|---:|---:|
| Trames avant pertes, deux sens | 930 | 2 141 |
| Émises par NovaOS / livrées | 611 / 608 | 1 499 / 1 495 |
| Du pair vers NovaOS | 319 | 642 |
| TX écartées | 7, 8, 25 | 7, 8, 30, 38 |
| Premier au dernier paquet du pair, ms | 142 373 | 157 243 |
| Reprise TCP IPv4 / IPv6, horloge du pair, ms | 2 436 / sans objet | 2 877 / 2 697 |
| Attente avant réemploi du tuple, ms | 124 005 | 124 012 |
| Remappages IRQ Ethernet | 1 121 | 2 358 |

Dans l'horloge de capture, TX 25 revient au rang 160 après 2 436 610 µs. Sous charge prolongée, TX 30 et 38 reviennent aux rangs 224 et 225 après 2 877 216 et 2 697 538 µs. Les deux autres pertes concernent le renouvellement DHCPv4/v6. Les durées comprennent des attentes imposées et excluent l'expiration finale après le dernier paquet. Ces mesures ne caractérisent pas le débit physique.

Dans chaque charge, le pilote, le service Ethernet, le client réseau et deux applications SDK ont cinq PID Ring 3 distincts et cinq sorties réussies. Les scénarios couvrent UDP, résolution, baux et expiration. La charge prolongée vérifie la reprise à T2 sur les serveurs autorisés, RA/SLAAC, la communication hors préfixe et le retrait de route. Elle termine 600 tours TCP (96 IPv4 puis 240, 72, 64 et 128 IPv6). Les quatre flux IPv6 renvoient respectivement 5 596, 1 668, 1 346 et 2 881 octets. Un autre flux progresse pendant la perte. Le troisième SYN au quota de deux reste sans admission, puis une tentative réussit après libération. Aucun doublon en transit n'a été observé dans cette exécution.

La [charge prolongée précédente](../v025-bar-vtd-natif/ethernet.zip) comptait 2 158 trames. Le décompte par flux explique les 17 trames d'écart. À séquence et acquittement identiques au segment TX précédent, 254 ACK IPv6 sans données augmentent la fenêtre, contre 271 auparavant. Les autres comptes restent identiques (506 segments de données TCPv6, 508 autres ACK purs, 10 contrôles, 221 autres TX et 642 RX). Les graines et contenus peuvent varier. Cette comparaison ne détermine pas la cause temporelle des mises à jour de fenêtre.

## Retraits et erreurs

| Cas | Observation vérifiée |
|---|---|
| suite, prolonge | Retour des crédits, fermeture, invalidations, contexte et route IRQ retirés, FSTS nul. Huit pages réallouées au CPU avec marques distinctes et reste nul sous contrôle QMP. |
| icmp, udp4, msix | Un échange et huit pages restituées par cas. |
| multi-icmp | Deux incarnations, domaines 1 puis 3, deux échanges et deux restitutions de huit pages. Le domaine bloc continue pendant le retrait Ethernet. |
| multi-faute, dmafaute | Faute du RID 0038, cause 6, aux IOVA 10000h et 5000h respectivement. Quarantaine sans réemploi. Le témoin bloc indépendant reste utilisable dans le premier cas. |
| irqinattendue, piloteperdu | Interruption sans notification hors session ou disparition du pilote après un échange. Masquage, invalidation et quarantaine sans réemploi. |
| sata, nvme, xhci | Refus sur activité héritée ou absence de remise. Aucun paquet et commandes PCI protégées inchangées. |

Au total, les 13 scénarios comptent 3 083 trames avant pertes. Le témoin interne conserve son empreinte et ses compteurs nuls de lecture, écriture et FLUSH sur les intervalles observés. Le disque de données jetable en lecture seule comptabilise 269 lectures pour multi-icmp et 4 pour multi-faute, sans écriture ni FLUSH supplémentaire. Les compteurs du disque de démarrage restent stables sur ces deux intervalles. Aucune extrapolation au firmware physique.

## Producteurs de preuves physiques

Deux lectures égales pouvaient encadrer un retrait suivi d'une restitution à l'identique. Le [producteur privé](../../../user/ethernet-pci/producteur.rs) exige désormais une séquence du gestionnaire sous bail exclusif. Elle couvre BAR, PHY, pages, domaine et route. Toute mutation la rend impaire puis la fait avancer, sans réemploi dans l'incarnation. Sans suivi, à épuisement ou en cours de mutation, le gestionnaire doit refuser la preuve. Le collecteur exige la même valeur paire non nulle avant et après les lectures, y compris pour réunir repos et transition MSI remappée. Une transition sans changement ne suffit pas. Par défaut, le producteur refuse de délivrer une preuve.

Les [tests permanents](../../../tests/ethernet_pci/validation.rs) exercent ces refus sur hôte. Les deux architectures Darwin passent chacune 86 tests réseau (57 service, 14 pilotes, 15 TCP). Les 19 tests Python passent. La [sonde Ring 3](acteurs.json) emploie le noyau historique du banc et les deux pilotes du candidat sur modèles (6 succès, 8 refus). La séquence constante de l'acteur exclusif modélisé ne prouve aucune surveillance du matériel. Pour ALX B0 et I219 TGP, il reste à acquérir les titres physiques, observer toutes les mutations, établir l'état PHY, le repos des anneaux, le remappage IRQ, les invalidations du domaine et la restitution. Aucun nouveau droit, aucun essai physique. A8 réseau reste fermé.
