# Pilotes Ethernet PCI par famille

Le [candidat commun SR-IOV](../validation/v025-sriov-vtd/README.md) reste passif. Les [essais actifs](../validation/v025-sriov-vtd/ethernet.fr.md) utilisent un noyau distinct sur Q35. Les deux validations physiques restent attendues. A8 réseau fermé.

Deux domaines VT-d ont fonctionné simultanément sur Q35. Le disque témoin a poursuivi ses lectures pendant le retrait et la réactivation du 82574L. Le candidat passif commun documente les ressources héritées sur les deux PC. [Qualification multi-domaines et état A8](../validation/vtd-multidomaines-physiques/README.md)

Le fournisseur VT-d natif a qualifié le 82574L en Ring 3 sur Q35. [État du backend, retraits et blocages physiques](../validation/vtd-backend-production/README.md)

Ancien candidat de développement testé sous les deux modes Secure Boot. [Procédures opérateur](admission-passive.md) · [Réseau actif](admission-reseau.md) · [Qualification](../validation/a8-developpement-physique/README.md)

L’image STANDARD x86_64 contient deux pilotes Rust en espace utilisateur et sélectionne leur profil à partir de la classe PCI, du fabricant, du produit et de la révision. Elle affiche le résultat sur la console EFI et garde les contrôleurs physiques inactifs. Le chemin de données Ethernet v1 a été exercé sur un Intel 82574L émulé et sur trois modèles de profil. **A8 reste fermé pour le réseau physique.** [English](README.en.md) · [Rapport et image](../validation/ethernet-physique/README.md) · [Dossier A8](a8.md) · [Sources et licences](sources.md)

## Périmètre de la sélection

| Famille | Identifiants dans la table PCI de référence | Couples produit/révision sélectionnables | Témoin de fonctionnement |
|---|---:|---|---|
| ALX, fabricant 1969 | 7 | E2200, E2400, E2500, révision 10 hexadécimale | Chemin B0 exercé sur un E2400 synthétique |
| Intel e1000e, fabricant 8086 | 113 | I219 LM/V 13, 14 et 15 du groupe TGP, révision 20 hexadécimale | Chemin TGP exercé sur un I219-V13 synthétique |
| Même pilote Intel e1000e | Inclus dans les 113 | 82574L, révision 00 | Modèle indépendant QEMU e1000e et pair Ethernet privé |

Les dix couples activent trois implémentations de profil dans le **banc**. Les identités apparentées couvertes par un même profil bénéficient d’un essai de sélection sur leurs manifestes signés. Un E2500 ou un I219-LM14 n’a donc pas fait l’objet d’un essai de silicium du seul fait de figurer dans cette table. Les 110 autres produits de référence, une révision inconnue d’un produit couvert, une classe Wi-Fi ou un fabricant inconnu ne reçoivent aucun plan activable. Le sous-système et le nom du portable ne constituent pas une clé de sélection. Une particularité de carte non résolue doit bloquer l’admission matérielle. [Table complète](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/perimetre.csv) · [Profils](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/profils.csv) · [Test du catalogue signé](../../boot/diagnostic-5w/tests/ethernet_pci.rs)

## Du catalogue aux trames

1. Le premier EFI lit la révision dans le mot PCI déjà utilisé pour la classe. Il vérifie les deux manifestes et les ELF empaquetés avec la politique de laboratoire, puis sélectionne le pilote. Un échec cryptographique arrête le diagnostic avec le code 6 avant d’annoncer la vérification.
2. Sur le banc invité, le lanceur remet au pilote quatre handles IPC dérivés pour les dialogues avec le service Ethernet et le courtier. Le client et le service utilisent le port Ethernet v1 existant. PUT/TAKE et DATA négocié transportent des copies en mémoire CPU. L’identité de la session comprend démarrage, port, titulaire, incarnation, canal et époque. [Contrat Ethernet v1](../architecture-ethernet/phase3.md)
3. Le courtier possède la route et les ressources matérielles. Il contrôle indépendamment le domaine, la fonction, la fenêtre BAR, l’état de BME, la propriété du PHY et l’opération proposée. La lecture de deux identités PHY doit concorder avec la valeur admise par le courtier. Les seuls modes d’interruption du profil sont une ligne INTx exclusive ou un MSI remappé. MSI-X exige un autre profil. Les contrôles de révocation et les événements de la ligne INTx émulée ont des preuves distinctes.
4. Le pilote initialise une file TX et une file RX de 256 entrées. Le profil de laboratoire emploie huit crédits Ethernet, des trames unicast d’au plus 1 514 octets et des tampons de 2 Kio. Le couple de MAC et l’EtherType sont vérifiés dans chaque sens. Les séquences de 64 bits, le descripteur attendu et son writeback règlent la restitution d’un crédit. Une IRQ seule ne libère rien. Les valeurs 256 et 8 décrivent ces profils et leur contrat.
5. Les domaines, les barrières DMA, la remise des descripteurs et les accès matériels appartiennent au courtier. Le contrôle utilisateur de la géométrie des IOVA ne prouve pas l’état de l’IOMMU. À la fermeture, le pilote refuse les nouvelles soumissions, propose le masquage et l’arrêt des files et signale les ressources encore exposées. Leur réemploi exige la preuve de drainage et d’invalidation. Les pages incertaines restent en quarantaine. [Pilote](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/lib.rs) · [Transport du pilote](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/mediateur.rs)

## Variantes, registres et limites

| Opération | ALX B0 | Intel TGP et 82574L |
|---|---|---|
| Adresse station et lien | BAR0 1488h/148Ch, BMSR lu deux fois, PSSR 11h | RAL/RAH 5400h/5404h, bit de validité de RAH, BMSR et STATUS |
| PHY | MDIO 1414h, Clause 22, horloge lente pour le démarrage | MDIC 20h, page standard HV à l’adresse 2 pour TGP et adresse 1 pour 82574L |
| Négociation | Le pilote conserve l’annonce et propose la relance BMCR. Il attend un événement borné si le lien est encore en négociation. | Même contrat. Le gigabit requiert le duplex intégral. Une attente du courtier expire après une seconde, chaque échange IPC a aussi son propre délai. |
| Descripteurs | TPD et RFD lus, RRD écrit. Bases et tailles à partir de 1540h, producteurs 15F2h/15E0h. Retrait du FCS inclus dans la longueur RRD. | Anneaux TX 3800h et RX 2800h. Descripteurs TX legacy et RX étendus avec retrait matériel du FCS. Deux pages de descripteurs dédiées autorisent lecture et writeback. |
| DMA | 259 pages, dont 128 TX en lecture et 128 RX en écriture. Les anneaux partagent les 32 bits hauts. Les tampons RX alignés à 2 Kio évitent le placement à l’offset FC0h. | 258 pages, dont 128 TX en lecture et 128 RX en écriture. La permission mixte est limitée aux deux pages de descripteurs, séparées des données. |
| Interruptions et arrêt | ISR/IMR 1600h/1604h, acquittement W1C des causes admises, particularité INTX_DISABLE des Killer B0. | ICR C0h lu pour acquitter, IMS D0h et IMC D8h. Sur 82574L, TXQE peut accompagner TXDW. Seul DD et la cohérence du writeback rendent le crédit. |
| Propriété et reset | Les quatre indicateurs d’activité MAC/file à 1410h conditionnent la préparation du reset. Les effets du reset MAC/DMA, du PHY et de la gestion hors bande restent à établir sur B0 physique. | TGP exige un propriétaire établi en plus du drapeau SWFLAG et de la vérification d’horloge FFLT_DBG. Le statut des anneaux du PCH intervient avant reset. Le reset MAC du 82574L est observé sous QEMU. Les chemins TGP et B0 refusent un reset physique. |

Les réglages analogiques, NVM, eFuse, ASPM, veille/réveil et partage avec le micrologiciel restent hors délégation. Un délai, une file vide, un reset local terminé ou BME effacé n’attestent pas l’achèvement des transactions PCIe. Les pilotes proposés ne modifient ni les 48 sélecteurs ABI ni les droits de stockage. Le témoin historique E2400 5A/5B conserve ses binaires et son protocole. [Courtier historique](../killer-e2400-5c/courtier.md) · [Contrôles des variantes](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/variante.rs)

## Passage à un réseau réel

| Dépendance | Comportement livré | Condition à satisfaire |
|---|---|---|
| Adresses, préfixes et routes | Configurations statiques ou baux dans une enveloppe fermée, routes et voisins du banc. | Déléguer par interface, préfixe et titulaire. Valider une passerelle par défaut et réexaminer les sockets ouvertes à chaque changement atomique. |
| ARP et NDP | Résolution du pair direct ou de la passerelle dans le banc isolé. | Résoudre des voisins nouveaux sous politique, traiter expiration, usurpation et conflits IPv4, puis DAD IPv6. |
| Annonces IPv6 | IA_NA et IA_PD dans le profil DHCPv6. | Qualifier Router Advertisement, sélection de routeur et SLAAC séparément de DHCPv6. |
| DHCP | Attribution, renouvellement, expiration, serveur et transaction contrôlés sur Q35 et ArmVirt. | Vérifier les diffusions/multicast admis et l’interopérabilité avec des serveurs standards indépendants, sous contrôle d’autorité. |
| DNS | A/AAAA sur UDP, cache et changement de serveur. Une réponse tronquée produit une erreur. | Qualifier le repli TCP et l’application des politiques lors d’un changement de serveur. |
| Raccord du pilote | Trames Ethernet v1 de test sur 82574L QEMU, MAC unicast et EtherType 88B5h. Pile IP exercée séparément sur VirtIO-net. | Raccorder le courtier natif au gestionnaire et démontrer le chemin IP complet de chaque famille avec les délégations correspondantes. |

[Configuration et routage](../architecture-ethernet/reseau-configurable.md) · [DHCP et DNS](../architecture-ethernet/dhcp-dns.md) · [Plan physique](a8.md)

[Qualification finale du candidat passif et des écritures xHCI](../validation/a8-diagnostic-final/README.md)
