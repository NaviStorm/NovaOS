# Ethernet Q35 et limites de la preuve physique

[English](ethernet.en.md) · [Rapport](README.md) · [Captures et contrôles](ethernet.zip) · [Mesures](mesures-reseau.json) · [Relecture](reproduire.md)

Les **13 scénarios sur 13** du [lot](../../../tests/vtd_natif/lot_ethernet.py) `--double` satisfont le [contrôle obligatoire](../../../tests/vtd_natif/verifier_bar.py) `--exiger-reseau`, refus attendus compris. Le banc Q35 émule le 82574L et communique avec un pair indépendant sur socket AF_UNIX privée, sous confinement macOS, sans TAP, pont ni accès extérieur. Il réutilise le même ELF actif que le lot VC, SHA-256 `3bad78d35034a2883042a65f02fcc1777567040ffd028d48bb8a931c41d9240f`. L'image USB reste passive. La pile réseau reste inchangée.

## Échanges observés

`ethernet.pcap` enregistre les deux sens avant injection des pertes. `livraison.pcap` contient les trames de NovaOS effectivement livrées au pair. La relecture rapproche les octets et les séquences. Les 930 trames de référence historiques ont fait l'objet d'une relecture séparée. La nouvelle charge courte compte elle aussi 930 trames, avec une empreinte de livraison différente.

| Mesure | suite | prolonge |
|---|---:|---:|
| Total avant pertes | 930 | 2 129 |
| Émises / livrées au pair | 611 / 608 | 1 487 / 1 483 |
| Vers NovaOS | 319 | 642 |
| Pertes sur émission, premier rang 1 | 7, 8, 25 | 7, 8, 30, 38 |
| Intervalle du pair en ms | 142 182 | 157 470 |
| Silence avant réemploi du tuple en ms | 124 020 | 124 023 |
| Remappages IRQ Ethernet | 1 151 | 2 321 |

En TCP IPv4, le pair reçoit la reprise du rang 25 au rang 162 après 2 440 854 µs et celle du rang 30 au rang 223 après 2 849 578 µs. En IPv6 il retrouve le rang 38 au rang 224 après 2 660 204 µs. Les charges couvrent les renouvellements DHCPv4/v6, RA/SLAAC, le retrait de route, UDP, les sessions TCP concurrentes, la saturation du quota de deux demi-ouvertures et la reprise. Les autres flux progressent pendant les pertes. Les doublons relèvent du [modèle](hotes-bar.json), aucun doublon en transit dans la charge prolongée. Par rapport au [lot VC](../v025-pcie-vc/ethernet.zip), cette charge comporte 14 annonces de fenêtre TCP6 et une émission hors TCP6 de moins. Le nombre de trames reçues reste identique. Les captures établissent cet écart sans en isoler la cause temporelle.

## Confinement et fin de bail

| Scénarios | Observations |
|---|---|
| suite, prolonge, icmp, udp4, msix | Après retrait DMA et IRQ, huit pages par cas reviennent au CPU. Les marques et le reste nul sont vérifiés indépendamment. MSI-X finit à 4004h, cinq entrées masquées et PBA nul après quatre remappages. Relecture du [défaut historique et des mutations](../v025-bar-inactives/retrait-msix.md). |
| multiicmp | Quatre trames, domaines 1 et 3, deux baux et deux restitutions. |
| multifaute, dmafaute | Faute DMA du RID 0038, raison 6. Quarantaine sans réemploi. |
| irqinattendue, piloteperdu | IRQ inattendue ou disparition du pilote. Masquage, invalidations et quarantaine sans réemploi. |
| sata, nvme, xhci | Refus avant émission lorsque l'activité ou la propriété l'interdit. Les commandes PCI protégées restent inchangées. |

Le témoin interne reste identique, sans lecture, écriture ni FLUSH dans les fenêtres actives instrumentées. Le volume de données jetable distinct progresse avec 272 lectures dans multiicmp et 4 dans multifaute, sans écriture ni FLUSH.

La [sonde des acteurs](acteurs.json) emploie le noyau de banc historique `48f4367c` et contrôle l'identité des ELF pilotes du candidat. Les modèles Ring 3 donnent six succès et huit refus attendus. Le suivi simulé ALX/TGP finit en quarantaine faute de preuve de révocation. Les 14 tests pilotes sur chaque ISA hôte incluent les échanges modélisés des trois profils. Ils ne confèrent aucun droit sur le matériel. Les titres BAR et PHY, la continuité de propriété, le repos des anneaux, la purge IRQ et le drainage DMA restent à démontrer sur ALX B0 et Intel TGP. **A8 réseau physique reste fermé.**
