# Réseau configurable et commande netctl

Dans le profil QEMU `net-config-lab`, une application découvre son service réseau au lancement. Le terminal natif `nsh` peut consulter les adresses, installer une route et en constater l’effet dans la même session. Les deux autres programmes qualifiés utilisent simultanément TCP et UDP sur le même service. [English](reseau-configurable.en.md) · [Qualification, reproduction et captures](../validation/reseau-configurable/README.md)

## Utiliser le terminal

| Commande | Résultat |
|---|---|
| `netctl show` | Affiche l’interface, les adresses IPv4 et IPv6 actives, les préfixes et la génération. |
| `netctl route show` | Affiche les préfixes directement connectés et les routes statiques avec leur passerelle. |
| `netctl address set 192.0.2.4/29` | Change l’adresse IPv4 et actualise la route connectée. |
| `netctl address set 2001:db8:1::4/125` | Change l’adresse et le préfixe IPv6. |
| `netctl route add 198.51.100.0/24 via 192.0.2.3` | Installe ou remplace la route de ce préfixe. |
| `netctl route add 2001:db8:2::/64 via 2001:db8:1::3` | Installe la route IPv6. |
| `netctl route del 198.51.100.0/24` | Supprime la route IPv4 privée de ce profil. |
| `man netctl`, `netctl --help`, `netctl --version` | Consulte le manuel et les informations de la commande dans la langue du shell. |

`net1` appartient au titulaire de la délégation. Les modifications résident dans le service jusqu’à sa fermeture. Le répertoire de preuves contient la transcription de nsh sous Q35 et ArmVirt. Le support des profils historiques et celui des commandes de fichiers de nsh ont leurs propres conditions de lancement. [Commande](../../../components/shell/netctl_command.rs) · [Lancement et commandes personnalisées](../validation/reseau-configurable/README.md)

## Service et capacités

Le lanceur remet au processus deux capacités IPC directionnelles. Le SDK découvre son descripteur NCFG v1 et interroge effectivement le service. Les canaux identifient le titulaire du côté serveur. Le service n’accepte aucun identifiant de titulaire fourni par une requête. Les appels de configuration, les datagrammes UDP v1 et les flux TCP v1 partagent ces deux canaux. Le pilote VirtIO-net, Ethernet v1, les crédits et les médiations DMA restent sous leurs autorités respectives. [Découverte Rust](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/src/network.rs) · [Contrat binaire](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/net_config.rs)

| Droit | Opérations admises |
|---|---|
| OBSERVE (1) | Consulter l’interface et paginer les routes de la génération demandée. |
| CONFIGURE (2) | Préparer des changements privés, les valider ensemble, les publier ou les abandonner. |
| LISTEN (4) | Demander la réception UDP ou l’écoute TCP sur un port admis. |
| TRANSMIT (8) | Demander l’émission UDP ou l’ouverture TCP active vers un pair admis. |

`DISCOVER` rend les droits de la session et la génération. `BOUND_PORT` indique le port de la socket TCP (6) ou UDP (17) du seul titulaire. `CLOSE` ferme la session, révoque ses sockets et abandonne son brouillon. La fermeture d’une seule socket relève de son API UDP ou TCP. Une autre application conserve ses propres canaux. Le profil du terminal attribue OBSERVE et CONFIGURE à nsh et seulement OBSERVE au témoin. Les deux profils de données font varier le droit d’observation de B pour exercer son refus. [Autorité](../../user/ethernet/config_service.rs) · [Multiplexage](../../user/ethernet/config_hub.rs)

## Configuration et routage

Chaque modification de netctl ouvre un brouillon sur la génération lue, applique son changement et demande un commit. Une application peut grouper plusieurs changements entre BEGIN et COMMIT. Le service valide les adresses, la famille, la forme canonique des préfixes, le prochain saut directement accessible, les droits et le budget de routes. Il compare la génération avant publication. Une socket ouverte ou un flux en cours de fermeture diffère le commit. Un changement accepté purge les voisins ARP/NDP et les requêtes de l’ancienne génération avant la prochaine utilisation. Le shell abandonne son brouillon en cas de refus. [Table et recherche du plus long préfixe](../../user/ethernet/routing.rs)

| Ressource du banc | IPv4 | IPv6 |
|---|---|---|
| Adresse locale initiale et alternative | 192.0.2.1 ou 192.0.2.4, /29 | 2001:db8:1::1 ou ::4, /125 |
| Pair direct et passerelle | 192.0.2.2 et 192.0.2.3 | 2001:db8:1::2 et 2001:db8:1::3 |
| Pair routé autorisé | 198.51.100.2 | 2001:db8:2::2 |
| Préfixe statique délégué | 198.51.100.0/24 | 2001:db8:2::/64 |

Une route admissible ne délègue pas tous les hôtes du préfixe. Le service vérifie le pair final et la MAC du prochain saut. Les deux liens du routeur de qualification utilisent des sockets Unix privées. Le pair routé s’exécute dans un processus distinct. Le profil autorise les ports distants 43000/UDP et 43100/TCP, ainsi que les ports fixes 42001/42002 (UDP) et 42101/42102 (TCP) pour leurs titulaires respectifs.

Un bind sur le port zéro réserve un port éphémère par adresse locale et transport. Le gestionnaire reçoit ses bornes à la construction. **49152–49167 est la délégation de ce banc.** Les tests hôtes exercent aussi une plage à partir de 30000 et le passage par 65535. Les ports inférieurs à 1024 exigent un droit explicite, absent du profil. Le retrait d’un tuple exposé impose ici un délai de garde de 120 secondes. Un port TCP réservé puis libéré avant exposition peut être réattribué immédiatement. [Allocateur et propriété](../../user/ethernet/port_pool.rs)

## SDK et erreurs

En Rust, sélectionner la fonctionnalité Cargo `network-v1` de `nova-system`. Appeler `network::Session::from_launch()`, puis `request(Frame::new(Op::Interface4))`. `channels()` rend les capacités qu’emploient `udp::Session::new` et `tcp::Session::new`. Pour la liaison C, activer aussi `udp-v1-ffi` et `tcp-v1-ffi` si ces transports sont utilisés. En C11, ouvrir avec `nova_net_v1_discover`, construire une requête avec `nova_net_v1_message`, puis appeler `nova_net_v1_request`. En C++, `nova::network::session` fournit `discover`, `request` et `channels`. [Client Rust en lecture seule](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/user/ethernet/config_observer.rs) · [Client de sockets Rust](../../user/ethernet/config_app.rs) · [Exemple C11](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/tests/ethernet_v1/config_client.c) · [Exemple C++](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/tests/ethernet_v1/config_client.hpp) · [En-tête C11](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_net_v1.h) · [En-tête C++](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_net_v1.hpp)

NCFG utilise une trame de 64 octets. Les mots multioctets de contrôle sont little-endian. Les adresses IP gardent l’ordre réseau. Les octets réservés valent zéro. La table des douze opérations et les numéros des appels noyau se trouvent dans le registre généré. Un appel en vol possède le canal jusqu’à sa réponse ou son délai. Le SDK partage ses numéros de corrélation entre les trois protocoles dans le processus et écarte les réponses anciennes. [Registre ABI](../registre-abi.md) · [Registre des API publiques](../api-publiques/registre.csv)

Les méthodes Rust de `Frame` encodent, décodent et valident les messages localement. Les fonctions C `nova_net_v1_message`, `nova_net_v1_generation` et `nova_net_v1_value` construisent une trame et lisent ses champs. En C++, `native_handle()` prête le descripteur C pour la durée de vie de sa session. Ces opérations locales conservent les droits du titulaire.

| Statut | Interprétation |
|---|---|
| BAD_ARGUMENT (3) | Trame, opération, adresse ou préfixe invalide. |
| DENIED (5) | Autorité, interface, route, port ou pair insuffisamment délégué. |
| LIMIT (6) | Budget de ports, de routes, de sockets ou de numéros de corrélation épuisé. |
| WOULD_BLOCK (7) | Socket vivante lors du commit, opération en vol ou progression du transport en attente. |
| TIMED_OUT (8) | Délai IPC ou attente du transport expiré. Une application relit la génération si la réponse de commit a été perdue. |
| REVOKED (10) | Capacité, handle ou génération périmés. Relire l’état via une délégation valide avant une nouvelle préparation. |
| REFUSED (12) | État incompatible, ressource occupée ou opération sans brouillon. |

Le profil qualifie un NIC, deux titulaires et, par titulaire, une socket UDP et une voie TCP avec écoute et connexion acceptée. Le banc provisionne huit routes statiques et 32 réservations de tuples. Ces budgets et ces limites d’implémentation sont distincts du nombre de ports du protocole. Le passage à davantage de titulaires et de connexions demandera des tables dimensionnées d’après les ressources déléguées. La qualification couvre le laboratoire QEMU en configuration statique. Les conditions du profil matériel A8 restent fermées.

### Observation du port matériel Q35

Sur le service 82574L qualifié, `netctl port` interroge le port de la session. Le SDK Rust expose `Session::port_status(generation)`. L'appel requiert les canaux délégués et le droit OBSERVE. La commande découvre la génération avant lecture. La vitesse et le duplex proviennent de l'ouverture du lien. RX compte les trames reçues par le port et TX les émissions terminées dans cette incarnation. Une lecture successive garde ces compteurs. Une génération périmée renvoie REVOKED, une configuration par l'observateur renvoie DENIED. Une autre implémentation du service peut refuser l'opération.

NCFG v1 conserve son en-tête de 64 octets. L'opération 13 réussie ajoute 24 octets en ordre little-endian. La vitesse en Mbit/s occupe les octets 0–1, le duplex l'octet 2 (0 ou 1), les octets 3–7 valent zéro, RX et TX occupent respectivement les octets 8–15 et 16–23. Le service gère les capacités, le SDK valide longueur et génération. Le gestionnaire d'erreur utilise l'en-tête habituel. La qualification porte sur Rust, la commande bilingue et son utilisation dans nsh. [Preuves et limites](../validation/vtd-mmio-physique/README.md)
