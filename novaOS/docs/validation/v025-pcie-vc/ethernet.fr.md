# Ethernet · 13 scénarios Q35 et modèles ALX B0 / Intel TGP

[English](ethernet.en.md) · [Rapport](README.md) · [Captures et contrôles](ethernet.zip) · [Mesures](mesures-reseau.json) · [Relecture](reproduire.md)

Le [lot actif](../../../tests/vtd_natif/lot_ethernet.py) a été exécuté avec `--double`. Le [vérificateur](../../../tests/vtd_natif/verifier_bar.py) a donné **Qualification Ethernet active Q35 vérifiée** avec `--exiger-reseau`. Cela couvre les refus attendus. Le profil actif emploie un autre ELF de SHA-256 `3bad78d35034a2883042a65f02fcc1777567040ffd028d48bb8a931c41d9240f`. Le 82574L est émulé. Le seul pair est une socket AF_UNIX privée sous confinement macOS, sans TAP, pont ni réseau extérieur. Aucune activation sur l'image passive.

## Ce qui a circulé

Dans chaque charge, `ethernet.pcap` contient les deux sens avant pertes. `livraison.pcap` contient les émissions effectivement livrées au pair. Le lecteur rapproche les octets, les pertes par rang TX (base 1), les séquences et les reprises. Il relit aussi les **930 trames historiques** séparément. Elles ne sont pas additionnées aux 3 093 trames des 13 nouveaux scénarios.

| Mesure | suite | prolonge |
|---|---:|---:|
| Trames avant pertes | 937 | 2 144 |
| NovaOS émises / livrées | 618 / 615 | 1 502 / 1 498 |
| Vers NovaOS | 319 | 642 |
| Rangs écartés | 7, 8, 25 | 7, 8, 30, 38 |
| Intervalle du pair en ms | 142 258 | 157 379 |
| Attente avant réemploi du tuple en ms | 124 001 | 124 014 |
| Remappages IRQ Ethernet | 1 141 | 2 305 |

Les reprises TCP sont observées sur PCAP. En IPv4, 25 → 163 en 2 425 487 µs et 30 → 224 en 2 866 690 µs. En IPv6, 38 → 223 en 2 668 686 µs. Les pertes initiales concernent les renouvellements DHCP. Poursuite des autres flux, RA/SLAAC, retrait de route, UDP, TCP, limite de deux demi-ouvertures et récupération sont vérifiés dans les profils concernés. Les cinq processus Ring 3 des charges, dont deux applications SDK, terminent correctement. Aucune mesure de débit physique. Les doublons du [modèle en mémoire](hotes-bar.json) sont distincts de la charge prolongée, qui n'en observe aucun en transit.

Le comptage varie avec l'échange. Par rapport au [parent](../v025-bar-inactives/ethernet.zip), les sept trames supplémentaires de suite correspondent à deux annonces de fenêtre TCP4 et cinq TCP6 à couple séquence/ACK inchangé. Dans prolonge, les annonces TCP6 passent de 253 à 255. Le classement est reproductible sur les captures. La cause temporelle de cette variation reste indéterminée.

## Retraits et refus

| Cas | Contrôle |
|---|---|
| suite, prolonge | Fermeture des sessions et crédits, retrait des traductions et de la route, FSTS nul. Huit pages par cas réattribuées au CPU avec contrôle indépendant des marques et du reste nul. |
| icmp, udp4, msix | Deux trames et huit pages restituées par cas. Pour MSI-X, quatre remappages, contrôle final 4004h, cinq entrées masquées, PBA nul. Le [correctif historique](../v025-bar-inactives/retrait-msix.md) et les mutations de son oracle sont rejoués. |
| multi-icmp | Quatre trames, deux incarnations, domaines 1 et 3, deux restitutions. Le témoin bloc indépendant reste utilisable. |
| multi-faute, dmafaute | Faute DMA du RID 0038, raison 6, IOVA 10000h et 5000h. Quarantaine sans réemploi. Le témoin bloc indépendant progresse dans le premier cas. |
| irqinattendue, piloteperdu | IRQ inattendue ou disparition après un échange. Masquage, invalidations et quarantaine sans réemploi. |
| sata, nvme, xhci | Activité AHCI héritée ou propriété non remise. Refus avant envoi. Commandes PCI protégées inchangées. |

Le témoin interne conserve ses octets et des compteurs nuls de lecture, écriture et FLUSH sur les intervalles instrumentés. Le disque de données jetable distinct enregistre 272 lectures pour multi-icmp et 5 pour multi-faute, sans écriture ni FLUSH. Les compteurs de démarrage restent stables sur ces deux intervalles. Ces résultats ne couvrent aucun disque physique.

## Continuité du bail et limites

Auparavant la seconde moitié d'une réponse pouvait être servie depuis une copie après simple comparaison du bail. Une perte de preuve entre les messages pouvait ainsi échapper au contrôle. Le [producteur privé](../../../user/ethernet-pci/producteur.rs) utilise désormais un suivi consommé à chaque étape. Le [courtier du modèle](../../../tests/ethernet_pci/courtier_invite.rs) rééchantillonne les preuves de remise et de route avec la même séquence paire non nulle, dans l'ordre, avant chaque réponse et avant engagement. Au retrait il exige une séquence strictement ultérieure, un repos cohérent sur les deux messages puis une dernière validation. Solde inconnu ou positif, révocation manquante, veto ou perte de garde imposent la quarantaine. Même un retrait corroboré laisse la décision de réemploi au gestionnaire.

La [sonde Q35](acteurs.json) associe le noyau historique `48f4367c` du banc aux ELF des pilotes vérifiés contre le candidat. Six succès et huit refus attendus sur modèles Ring 3. Les séquences 2 et 4 y représentent deux intervalles exclusifs simulés. Le modèle invité exige la quarantaine à la fin du suivi ALX/TGP, faute de révocation prouvée. Le chemin favorable complet du suivi est testé sur hôte. Sur chaque architecture Darwin, 57 tests services, 14 pilotes et 15 TCP passent. Les 24 oracles Python passent. Aucun changement de contrat public.

Restent à établir sur matériel, avant toute demande d'ouverture, l'autorité exclusive continue sans réemploi de génération, les titres BAR et PHY, la surveillance de chaque mutation, les anneaux au repos, la purge IRQ, les invalidations DMA et le solde de prêts. Les preuves du 82574L ne se transfèrent à aucun des deux PC. A8 réseau physique fermé.
