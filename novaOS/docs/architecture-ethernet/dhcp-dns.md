# Configuration automatique et résolution DNS

Le profil privé `net-auto-lab` configure l’interface 1 du service IP sur Q35 et ArmVirt. Le terminal `nsh` et une seconde application disposent de canaux indépendants. Les applications reçoivent une adresse réseau et son TTL. Une opération DNS ne leur attribue aucun droit d’émission vers l’adresse obtenue. [English](dhcp-dns.en.md) · [Qualification et captures](../validation/dhcp-dns/README.md)

## Utilisation

| Commande | Résultat |
|---|---|
| `netctl show`, `netctl route show` | Adresses, préfixes, origine statique ou DHCP, génération et routes utilisées. |
| `netctl lease 4`, `netctl lease 6` | Phase, adresse, temps utilisable restant et échéances T1/T2 en secondes. |
| `netctl renew 4`, `netctl release 6` | Démarre l’opération. Consulter ensuite le bail pour connaître son résultat. Les deux opérations acceptent 4 et 6. |
| `netctl prefix 6` | Préfixe IA_PD disponible et durée restante de la configuration commune. |
| `netctl dns show` | Liste ordonnée et origine des serveurs, ou indication de liste vide. |
| `netctl dns set 192.0.2.2 2001:db8:1::2` | Valide et remplace toute la liste. Une adresse refusée conserve la liste précédente. |
| `netctl dns auto` | Reprend les serveurs des baux en cours. |
| `resolve node.test A`, `netctl resolve node.test AAAA` | Première adresse du type demandé et TTL restant. Le type demandé est indépendant de la famille de transport. |

`man netctl`, `man resolve`, `--help` et `--version` utilisent la langue du terminal. Après une libération locale, la configuration statique antérieure de cette famille reprend effet. Pour modifier manuellement les adresses ou les routes dans ce profil, libérer les deux familles.

## Baux et politique du lien

Le service IP traite les paquets via le port Ethernet v1 et le codec UDP existants. Le pilote VirtIO-net conserve la maîtrise du matériel. La garde de transmission du noyau et le service Ethernet vérifient la même enveloppe avant publication. Le profil de lancement attribue OBSERVE, CONFIGURE et RESOLVE au terminal, et OBSERVE et RESOLVE à la seconde application. Les deux applications disposent uniquement de leurs canaux IPC. Les sélecteurs noyau restent au nombre de 48. Les réponses NCFG v1 aux opérations INTERFACE4 et INTERFACE6 associent l’adresse, son origine et la génération dans un seul message. Le champ `value` vaut 0 pour une adresse statique et 1 pour un bail actif. OBSERVE suffit pour cette lecture.

- **IPv4.** DISCOVER, OFFER, REQUEST, ACK, renouvellement unicast à T1, réattribution par diffusion à T2, traitement du NAK identifié, expiration et RELEASE. Le serveur, la transaction, la MAC, le cookie, les longueurs et les doublons sont vérifiés. Le masque admis est /29. Les deux adresses candidates du banc sont .1 et .4 sur 192.0.2.0/29. L’option 121 prime sur l’option 3. La seule destination routée admise est 198.51.100.0/24 via 192.0.2.3. Une passerelle annoncée en option 3 ouvre uniquement cette route autorisée. [DHCPv4](https://www.rfc-editor.org/rfc/rfc2131.html) · [Routes de classe arbitraire](https://www.rfc-editor.org/rfc/rfc3442.html)
- **IPv6.** SOLICIT, ADVERTISE, REQUEST, REPLY, RENEW, REBIND et RELEASE utilisent le lien privé, `ff02::1:2` et les ports 546/547. Le service vérifie l’adresse du serveur sur le lien, le DUID client, le DUID serveur sélectionné, le XID et les IAID. IA_NA attribue ::1 ou ::4 sur le réseau de laboratoire 2001:db8:1::. Le préfixe sur le lien /125 reste configuré indépendamment. IA_PD peut déléguer 2001:db8:100::/56. Ce préfixe est consultable sans activer de routage aval. Aucune passerelle IPv6 ne provient de DHCPv6. RA et SLAAC restent distincts. Les serveurs sont fournis par l’option 23. [DHCPv6](https://www.rfc-editor.org/rfc/rfc9915.html) · [Option DNS](https://www.rfc-editor.org/rfc/rfc3646.html)
- **Publication.** L’offre prépare la sélection. Seule une réponse finale validée après émission de la requête peut publier l’adresse, la route et les DNS dans le tour du service qui possède la table. Une réponse invalide ne prolonge ni ne remplace le bail. Un renouvellement incomplet conserve le bail utilisable jusqu’à son échéance. Le profil retire ensemble adresse et éventuel préfixe à la première échéance préférable ou valide pour éviter l’utilisation d’une ressource dépréciée. Une nouvelle demande tente ensuite la découverte. Les temporisations utilisent l’horloge de l’invité et le service refuse son recul. Les modifications de configuration statique en conflit avec la gestion dynamique sont refusées.
- **Libération et ressources.** Un RELEASE IPv4 est envoyé au serveur admis. En IPv6, la remise locale retire l’adresse et le préfixe, indépendamment de la réception de la réponse serveur. Une tentative de confirmation peut être répétée pendant huit secondes. Les changements de configuration invalident les requêtes obsolètes et le cache. Une liaison applicative dont l’adresse ou le prochain saut perd sa validité est retirée.

## Résolveur et SDK

La liste de ce profil contient au plus quatre serveurs admis, deux voisins par famille. Les MAC des serveurs sont attribuées par le banc isolé. Le service émet par UDP vers le port 53. Il vérifie l’interface, le serveur, la MAC, le port source de la requête, l’identifiant aléatoire, la question canonique, la classe et le type. Le port local de résolution est choisi entre 49168 et 65535 dans une enveloppe distincte des sockets applicatives du banc. En cas de silence, le résolveur essaie le serveur suivant après deux secondes. Un échec serveur peut également entraîner ce changement. [DNS sur le fil](https://www.rfc-editor.org/rfc/rfc1035.html) · [Association des réponses aux requêtes](https://www.rfc-editor.org/rfc/rfc5452.html)

Les noms ASCII acceptent des labels de 1 à 63 octets et jusqu’à 253 octets en notation pointée, avec un point terminal facultatif. Le décodeur vérifie les bornes, les longueurs et les références de compression avant lecture. Une chaîne CNAME peut déclencher jusqu’à huit nouvelles questions. Le TTL retenu est borné par celui des alias traversés. Chaque titulaire dispose de deux entrées de cache et d’une requête en cours. Un TTL nul empêche la mise en cache. Les échecs ne sont pas mis en cache. Le résolveur restitue la première adresse A ou AAAA utilisable. Une réponse tronquée produit une erreur explicite. Ce profil utilise le DNS classique en clair et n’atteste pas l’authenticité des réponses.

| Interface | Appel |
|---|---|
| Rust | `Session::from_launch()?.0.resolve("node.test", false)` renvoie `Result<(IpAddr,u32),u64>`. |
| C11 | `nova_dns_v1_resolve(&session, name, length, 1, address, &ttl)` après `nova_net_v1_discover`. |
| C++ | `session.resolve("node.test", 9, true, address, ttl)` après `discover`. |

En C et C++, utiliser un tampon de 17 octets. L’octet 0 porte 4 ou 6. L’adresse suit en ordre réseau et le TTL est exprimé en secondes. Les sorties sont écrites en cas de succès. Le SDK sérialise les appels par canal, y compris les fragments nécessaires aux noms longs. Le service associe les fragments à leur titulaire, au type demandé et aux tags successifs. Les codes principaux sont 3 pour des arguments invalides, 5 pour un refus, 6 pour un quota, 7 pour une requête en cours, 8 pour un délai, 10 pour une révocation ou une génération remplacée, 41 pour une absence de réponse de type A/AAAA ou un nom inexistant, 42 pour un échec du serveur ou de la chaîne d’alias, 43 pour une troncature et 44 pour une liste de serveurs vide. [Contrat filaire NAUT v1](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/net_auto.rs) · [SDK Rust](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/src/network.rs) · [En-tête C11](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_net_v1.h) · [Interface C++](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_net_v1.hpp)

Le profil couvre un segment QEMU à serveurs et ressources délégués. Les baux et le cache restent en RAM. Les contrôles de MAC, DUID et transaction limitent les réponses admises sur le lien isolé. Ils ne constituent pas une authentification cryptographique du serveur DHCP. La production, les relais DHCP, la recherche par suffixe, IDNA, le repli DNS sur TCP, DNSSEC et le DNS chiffré restent hors qualification. A8 reste fermé.
