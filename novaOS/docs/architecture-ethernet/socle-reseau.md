# Socle réseau utilisateur IPv4 et IPv6 · v0.25.0

Sur Q35 x86_64 et ArmVirt AArch64, NovaOS résout deux voisins IPv4 par ARP et deux voisins IPv6 par NDP, puis échange des Echo dans les deux sens. Le pair utilise deux MAC et change leur affectation entre architectures. Le service apprend les associations sur le fil. Une seconde requête vers chaque adresse utilise le cache. [English](socle-reseau.en.md) · [PCAP, traces et reproduction](../validation/socle-reseau/README.md)

## Interface et autorité

Le profil de laboratoire `net-stack-lab` configure `192.0.2.1/29` et `2001:db8:1::1/125` sur le port `52:54:00:12:34:56`. Les MAC distantes admises sont `02:4e:56:00:00:01` et `02:4e:56:00:00:02`. Les destinations du banc se terminent par 2 et 3. La configuration de l’interface accepte une adresse et un préfixe par famille et une liste de MAC unicast. La politique compilée du port et du médiateur borne l’autorité du profil. Le pair indépendant utilise un socket UNIX hérité avec `-nic none`. [Configuration et formats](../../user/ethernet/net_wire.rs) · [Pair](../../tests/ethernet_v1/pair_socle.py)

La pile et le cache s’exécutent dans l’acteur utilisateur. Ethernet v1 conserve les droits TX/RX et les huit crédits. Le pilote VirtIO-net conserve son bail. Le port accepte la diffusion Ethernet pour ARP et l’abonnement RX au seul groupe sollicité IPv6 de l’interface. La médiation vérifie à nouveau les trames TX sur la copie destinée au périphérique. Les profils ICMP statique et historique conservent leurs filtres propres. [Port](../../user/ethernet/service.rs) · [Admission TX](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/hardware/block/net_trames/v1.rs)

## Contrat utilisable dans l’acteur

| Opération | Résultat et durée de vie |
|---|---|
| `Stack::open(interface, voisins, requetes)` | Valide la configuration, initialise les deux tranches prêtées par le titulaire et ouvre une session. Une tranche vide entraîne un refus. |
| `resolve(adresse, maintenant, sortie)` | Renvoie une MAC et son échéance si elle est connue. Sinon produit une sonde ARP ou NS. Une résolution en cours donne `Waiting`, une table sans place donne `Full`. Après expiration, un nouvel appel peut réémettre une sonde. |
| `request(adresse, id, seq, données, maintenant, sortie)` | Résout le voisin au besoin. Après `Resolved`, renouveler l’appel pour émettre l’Echo. Le corps est emprunté. Plusieurs requêtes peuvent coexister. Un doublon en vol attend. |
| `receive(trame, maintenant, sortie)` | Vérifie la trame avant de changer le cache. Renvoie un voisin résolu, une réponse à transmettre, la corrélation adresse/ID/séquence, ou le motif de rejet. La correspondance vérifie également MAC et corps complet. |
| `close()` | Efface résolutions et corrélations, puis refuse RX et TX. La fermeture Ethernet et les reçus de retrait suivent leurs contrats existants. |

Une résolution en attente expire après 5 s, une association confirmée après 60 s et une requête Echo au bout de 5 s au plus. Le banc emploie l’horloge UTC existante, à la seconde. Un recul observé purge les deux tables. La qualité de l’expiration dépend de la progression de l’horloge. L’appelant peut réessayer après expiration. Le profil qualifie les états vide, en attente et confirmé. La détection complète d’inaccessibilité NUD reste hors de cette qualification. Une annonce doit répondre à une demande en attente. Une annonce spontanée, une contradiction et une réponse rejouée sont écartées. Une requête entrante admissible peut recevoir une réponse directe sans créer d’entrée dans le cache. ARP et NDP reposent ici sur le confinement du lien et les deux MAC autorisées. Ils ne fournissent pas d’authentification cryptographique du voisin. [État de session](../../user/ethernet/net_stack.rs)

Le datagramme IPv4 unicast est validé avant distribution par numéro de protocole. Le profil livre ICMP Echo avec en-tête IPv4 fixe, TTL non nul, longueur cohérente, sommes IPv4 et ICMP vérifiées et fragmentation interdite. En IPv6, le profil exige un en-tête fixe, une charge de longueur exacte et la somme ICMPv6 avec pseudo-en-tête. Pour NS/NA, le Hop Limit vaut 255. Le code, la cible, les adresses de destination L2/L3, l’option d’adresse de liaison et les drapeaux sont vérifiés. Les extensions IPv6, DAD, les annonces de routeur et les protocoles de transport sortent du profil. Les deux versions utilisent une MTU IP de 1 500 octets. [IPv4](https://www.rfc-editor.org/rfc/rfc791.html) · [ARP](https://www.rfc-editor.org/rfc/rfc826.html) · [IPv6](https://www.rfc-editor.org/rfc/rfc8200.html) · [ICMPv6](https://www.rfc-editor.org/rfc/rfc4443.html) · [NDP](https://www.rfc-editor.org/rfc/rfc4861.html)

## Mesures et confinement

| Invité | Transport | Octets par défi | Aller-retour mesuré au pair, 4 échantillons | Appels IP / Ethernet / pilote | Pages de 4 Kio à l’ouverture / publication |
|---|---|---:|---:|---:|---:|
| Q35 | PUT/TAKE groupé | 47 | 0,957–1,349 ms | 297 / 503 / 324 | 303 / 303 |
| ArmVirt | PUT/TAKE groupé | 47 | 1,727–1,929 ms | 297 / 503 / 320 | 304 / 304 |
| Q35 | DATA | 1 452 | 4,751–4,935 ms | 406 / 890 / 594 | 301 / 301 |
| ArmVirt | DATA | 1 452 | 7,560–7,722 ms | 409 / 890 / 598 | 301 / 302 |

Les compteurs couvrent tout le parcours, refus et fermeture compris. Les quatre temps par ligne mesurent l’injection du défi par le pair jusqu’à la réception de sa réponse. Le corps et le transport diffèrent entre les deux séries. Le cache occupe 1 024 octets pour 32 entrées, les neuf corrélations 504 octets et l’état de session 96 octets. Les capacités proviennent des tranches remises à l’ouverture. Les corps empruntés, la pile d’exécution et les tampons de trames sont comptés séparément de ces 1 624 octets. Les segments ELF de l’acteur totalisent 24 357 octets sur Q35 et 28 472 sur ArmVirt, soit 7 et 8 pages mappées. Les colonnes de pages mesurent l’ensemble du chemin depuis la base du banc. [Mesures détaillées et empreintes](../validation/socle-reseau/resultats.json)

- **Parcours nominal.** Pour chaque transport et architecture, 20 trames émises par NovaOS et 32 injectées. Deux entrées sont filtrées en L2, six paquets reçus sont malformés et quatre annonces sont spontanées ou contradictoires. Huit réponses correspondent aux requêtes, quatre défis du pair reçoivent une réponse. Les 30 descripteurs RX remis au client sont rendus et les huit crédits sont libres à la fermeture.
- **Révocation.** Le laboratoire retire le bail lors de la publication du premier Echo, après la résolution ARP. Le pair voit la sonde et l’Echo. Les nouvelles opérations TX/RX sont refusées. Q35 rend 27 cadres après la complétion VT-d de cookie 3 et conserve les 3 pages permanentes du contrôleur. ArmVirt rend 8 cadres NIC et en conserve 14 en quarantaine, soit 23 avec les pages du contrôleur. Le volume P9 reste lisible.
- **Stockage.** Le SATA témoin Q35 simple conserve son empreinte avec zéro lecture et zéro écriture. Sur ArmVirt, la région P9 relue correspond au témoin. Dans le profil Q35 double, les baux se chevauchent et les 32 commandes NVMe aboutissent, dont 25 après le retrait du NIC. Le lecteur P9 indépendant confirme la génération 4 après F2 sur le volume de travail jetable.
- **Non-régression.** Les trois profils ICMP statiques et le filtre historique réussissent sur les deux architectures. Ce dernier reçoit notamment des trames ARP, IPv4 et IPv6 valides, écarte les 16 entrées hors filtre et remet les 16 trames témoins `0x88b5`. Les sept tests du socle et les quatre tests ICMP historiques passent sur Darwin ARM64 et sous Rosetta x86_64.

**Limites.** Le programme du banc pilote une séquence finie. Le moteur de session accepte d’autres adresses autorisées et les tests hôtes exercent les hôtes 4, 5 et 6. Le contrat reste interne à l’acteur utilisateur. Les sockets applicatives, le routage et la configuration dynamique relèvent de la feuille de route. A8 reste fermé. [Registre natif](../api-publiques/registre.csv)

La qualification ultérieure des sockets datagrammes IPv4/IPv6 figure dans le [contrat UDP v1](udp-natif.md).
