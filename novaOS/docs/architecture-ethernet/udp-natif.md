# Sockets datagrammes natives v1

Deux applications NovaOS peuvent échanger des datagrammes IPv4 et IPv6 avec le pair du lien privé. La qualification couvre deux exécutables distincts, Rust et C++ avec contrôle C11, sous Q35 x86_64 et ArmVirt AArch64. Les octets applicatifs sont libres, y compris pour un datagramme vide. Le transport et la table des sockets résident dans le service IP utilisateur. Le pilote VirtIO-net, Ethernet v1, ARP et NDP sont ceux du socle existant. [English](udp-natif.en.md) · [Résultats et reproduction](../validation/udp-natif/README.md)

## Utiliser le SDK

Le lanceur remet deux capacités directionnelles propres à l’application. Une seule instance de `nova_system::udp::Session` emprunte cette paire neuve pendant toute sa durée de vie. Sérialiser les appels sur cette instance. Une seconde application reçoit une autre paire. Un numéro de socket seul ne confère aucun droit. Le contrat du laboratoire autorise un port local par titulaire et par famille, un seul pair unicast et une socket ouverte à la fois par session.

| Opération Rust | Entrée et résultat |
|---|---|
| `Session::new(requests, replies)` | Emprunte les capacités d’envoi des requêtes et de réception des réponses. Construction locale. |
| `create(rights)` | Retourne un handle opaque. Demander `RX`, `TX` ou les deux, dans la délégation du titulaire. |
| `bind(socket, local)` | Lie une adresse exacte et un port autorisé de la même interface. Le port de l’autre titulaire et l’adresse générique sont refusés. |
| `send_to(socket, dest, bytes)` | Envoie une unité indivisible, au plus 1 472 octets en IPv4 et 1 452 en IPv6 pour la MTU de 1 500. Le succès constate la publication locale. |
| `recv_from(socket, out, ticks)` | Retourne l’adresse et le port source, puis le nombre d’octets copiés. Zéro octet est un datagramme valide. Une capacité insuffisante conserve la tête de file. |
| `capabilities(socket)` | Renvoie les droits, la taille maximale, la capacité et l’occupation de la FIFO, les pertes par saturation et la dernière erreur de service enregistrée. |
| `close(socket)` | Efface la file et le tampon d’émission privés et invalide le handle. Une famille déjà liée reste réservée sur cette délégation pour écarter les livraisons tardives. |
| `revoke(socket)` | Abandonne définitivement la délégation applicative courante. L’autorité peut aussi retirer directement les deux racines IPC au titulaire. |

`ticks = 0` interroge la file sans attendre un paquet. De 1 à 15 000 ticks, l’attente de disponibilité utilise le délai du noyau à 250 Hz. Le transfert des fragments IPC et la synchronisation après expiration prennent du temps supplémentaire. Un délai dépassé désarme la lecture. Le service possède également un garde-temps à la seconde et abandonne une attente si son horloge recule.

Les résultats Rust sont des `Result<T, u64>`. Les principaux statuts sont `BAD_ARGUMENT=3` (message, adresse ou délai incorrect), `DENIED=5` (droit, port ou pair refusé), `LIMIT=6` (taille, tampon ou quota), `WOULD_BLOCK=7` (FIFO vide ou résolution du voisin en cours), `TIMED_OUT=8` et `REVOKED=10`. La révocation d’une racine peut aussi produire `DENIED` au niveau IPC. Une saturation RX abandonne le datagramme entrant et incrémente le compteur propre au titulaire. Le service conserve la tête de FIFO jusqu’à la consommation explicite. Si la réponse à la consommation ou à l’émission finale se perd, son résultat est incertain. Vérifier le succès avant d’utiliser les octets du tampon de lecture et laisser à l’application sa politique de répétition.

L’interface C utilise les huit fonctions `nova_udp_v1_*`. Activer la fonctionnalité SDK `udp-v1-ffi` pour les symboles liés. Les ports sont des entiers en ordre hôte, les adresses des octets en ordre réseau. Mettre les champs réservés et la fin d’une adresse IPv4 à zéro. La session occupe 24 octets, l’adresse 20 et les informations 24 sur les deux architectures. Les pointeurs désignent de la mémoire locale valide, alignée et non chevauchante. Un pointeur de données nul est admis pour un tampon vide. Le wrapper C++ possède le handle, autorise son déplacement par construction et tente sa fermeture à la destruction. Vérifier explicitement le résultat de `close` quand il importe. [SDK Rust](../../libs/nova-system/src/udp.rs) · [C11](../../libs/nova-system/include/nova_udp_v1.h) · [C++](../../libs/nova-system/include/nova_udp_v1.hpp) · [Application Rust](../../user/ethernet/udp_app.rs) · [Application C++](../../tests/ethernet_v1/udp_app_b.cpp) · [Exemple C](../../tests/ethernet_v1/udp_app_c.c)

## Transport et autorité

Le banc attribue 42001 et 42002 aux deux applications, 43000 au pair. Les adresses locales sont 192.0.2.1 et 2001:db8:1::1, les adresses distantes 192.0.2.2 et 2001:db8:1::2. Le lien est une paire de sockets Unix privée du banc. Le service recoupe les adresses IP, les MAC, le voisin résolu, le port et les droits à chaque livraison. Les sommes UDP couvrent le pseudo-en-tête et la charge utile. En IPv4, une somme nulle signifie que l’émetteur l’a omise. En IPv6, le service la refuse. Une somme calculée nulle est émise sous la forme 0xffff. Les fragments et les extensions IPv6 restent hors profil. UDP ne fournit ni identité cryptographique du pair, ni garantie de livraison ou d’ordre. [RFC 768](https://www.rfc-editor.org/rfc/rfc768) · [RFC 8200, §8.1](https://www.rfc-editor.org/rfc/rfc8200#section-8.1)

Une lecture autorisée sur une socket liée peut déclencher ARP ou NDP dès le premier appel, y compris avec le seul droit RX. L’application peut attendre le premier datagramme sans émettre de données. Les trames arrivées avant confirmation du voisin peuvent être perdues. Le service sonde la réception Ethernet à la demande des lecteurs et pendant la résolution. Entre ces sondages, la capacité de réception dépend également de la file du NIC.

Le budget du profil réserve deux datagrammes RX et un tampon TX par titulaire. Le pilote conserve son propre crédit Ethernet. Les applications reçoivent uniquement les deux capacités IPC. Le service partage les transports Ethernet PUT/TAKE et DATA existants. La révocation élimine l’état privé, les anciens numéros de séquence et les handles périmés. La prévention du réemploi d’un tuple vaut pour la durée de la délégation. L’isolation entre démarrages repose sur le nouveau lien privé du banc.

## Contrat IPC v1

Un message occupe 40 à 128 octets. Les octets 0–1 portent `UD`, l’octet 2 la version, 3 l’opération, 4 le statut et 5 la famille (0, 4 ou 6). Aux offsets 6, 8, 16, 32 et 34 figurent le port (u16), le handle (u64), l’adresse (16 octets), la valeur (u16) et le déplacement (u16). Les entiers sont little-endian. Les octets 36–39 sont réservés à zéro. Le reste transporte jusqu’à 88 octets. Le tag IPC augmente strictement sur chaque canal. Le récepteur valide la version, la forme propre à l’opération et le handle. Les morceaux TX doivent être contigus et complets avant publication. [Douze opérations IPC](../../abi/udp.rs) · [Registre des interfaces](../registre-abi.md)

Le profil requiert le lancement explicite du service et la délégation de deux canaux. Il ne fournit pas encore de découverte publique de service, d’allocation de port éphémère ni de transport vers une interface physique. Les 48 sélecteurs ABI et les droits des pilotes restent ceux du socle qualifié.
