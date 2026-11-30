# Sockets de flux TCP natives v1

Deux processus NovaOS peuvent ouvrir et accepter des connexions IPv4 ou IPv6 sur le lien privé QEMU. Ils utilisent le même service IP utilisateur, le cache ARP/NDP, le port Ethernet v1 et VirtIO-net. Le profil `tcp-lab` sélectionne le service de flux au lancement. Le profil UDP reste disponible séparément. [English](tcp-natif.en.md) · [Qualification et captures](../validation/tcp-natif/README.md)

## Utilisation des SDK

Le lanceur remet à chaque application deux capacités IPC directionnelles. Créer une seule session SDK pour cette paire et sérialiser les appels. Chaque handle appartient à la session qui l’a créé. Les ports et les pairs utilisables figurent dans sa délégation. Le profil limite le nombre de connexions pour réserver les tampons à l’admission.

| Opération | Contrat |
|---|---|
| `Session::new`, `init` en C/C++ | Emprunte les deux extrémités IPC pour la durée de la session. |
| `socket`, `bind` | Crée un handle avec RX, TX ou les deux et lie une adresse et un port locaux exacts. Une seconde socket racine reçoit `LIMIT` dans le profil mesuré. |
| `listen`, `accept` | L’écoute exige RX. Après le handshake, `accept` retourne un handle enfant distinct et l’adresse et le port distants. Avant cela il renvoie `WOULD_BLOCK`. |
| `connect` | Démarre l’ouverture active avec TX. Attendre `WRITABLE` ou `TERMINAL` et vérifier l’état. L’admission locale précède l’établissement sur le réseau. |
| `send`, `recv` | Transfèrent un préfixe de 1 à 88 octets par requête. Avancer du nombre effectivement copié. La réception renvoie zéro après livraison de tous les octets précédant FIN. Une file vide ouverte produit `WOULD_BLOCK`. |
| `wait` | Observe la lisibilité, la possibilité d’écrire ou d’accepter, ou un état terminal. Zéro tick interroge immédiatement. L’attente est bornée à 15 000 ticks à 250 Hz. Une expiration conserve les octets et les connexions en attente. |
| `shutdown` | Termine l’émission. Le service transmet les octets en file puis FIN. La lecture reste disponible. |
| `close` | Invalide le handle. Un flux établi fermé avec des octets reçus encore en tampon émet un RST. Un enfant déjà accepté conserve son identité après fermeture du listener. |
| `status` | Renvoie état, droits, dernière erreur de requête enregistrée, temporisation de retransmission (secondes) et nombre de retransmissions. Les états lié et en écoute valent 256 et 257. |
| `revoke` | Invalide les handles et détruit l’état de la délégation. Le superviseur peut aussi retirer ses deux racines IPC. Les autres sessions continuent. |

Les appels Rust retournent `Result<T, u64>`. C11 et C++ retournent zéro en cas de succès et déposent le résultat dans les paramètres de sortie. Une écriture réussie confirme la prise en charge locale du préfixe. La confirmation par TCP et le traitement par le pair sont deux événements ultérieurs. Si la réponse IPC d’un envoi est perdue, une répétition aveugle peut dupliquer des octets applicatifs. Les délais s’appliquent aux attentes IPC, avec un coût supplémentaire pour l’envoi, l’ordonnancement et l’élimination d’anciennes réponses. [SDK Rust](../../libs/nova-system/src/tcp.rs) · [En-tête C11](../../libs/nova-system/include/nova_tcp_v1.h) · [SDK C++](../../libs/nova-system/include/nova_tcp_v1.hpp)

Les erreurs courantes sont `BAD_ARGUMENT=3`, `DENIED=5`, `LIMIT=6`, `WOULD_BLOCK=7`, `TIMED_OUT=8`, `REVOKED=10` et `REFUSED=12`. Un retrait de capacité peut également produire `DENIED` dans l’IPC du noyau. La lecture de l’état distingue notamment RST, expiration réseau, demi-fermeture et TIME-WAIT. Le programme C11 illustre le suivi du préfixe écrit même lors d’une expiration ultérieure. [Client Rust](../../user/ethernet/tcp_app.rs) · [Écriture C11](../../tests/ethernet_v1/tcp_client_c.c) · [Serveur C++](../../tests/ethernet_v1/tcp_app_b.cpp)

## Transport et confinement

Le moteur maintient ses séquences modulo 2³², les acquittements cumulatifs, les octets hors ordre, la fenêtre annoncée et les fermetures dans chaque sens. Il respecte le MSS du pair et conserve au plus un segment de données en vol par connexion. Les échantillons de RTT sans retransmission alimentent un temporisateur à la seconde, avec recul exponentiel, plafonné à 60 secondes. Six retransmissions sans progrès terminent la connexion. Une fenêtre nulle déclenche une sonde. FIN-WAIT-2 et TIME-WAIT ont une échéance de 120 secondes. L’autorité réserve également une période de silence de 120 secondes au réemploi d’une route libérée dans la même famille. [Moteur](../../user/ethernet/tcp_stream.rs) · [TCP](https://www.rfc-editor.org/rfc/rfc9293) · [Temporisation](https://www.rfc-editor.org/rfc/rfc6298)

Une connexion dont le voisin reste absent ou hors délégation pendant 30 secondes expire, même avant le premier SYN. Les autres connexions conservent leurs propres temporisateurs.

Le protocole IP 6 est admis à l’émission uniquement sous `tcp-lab`. Le quadruplet, les MAC, les longueurs et les sommes IP/TCP applicables sont contrôlés avant transmission. Le service lie la réception au voisin ARP/NDP et au titulaire du port. Les applications empruntent uniquement leurs canaux. Les baux DMA, les interruptions, le port Ethernet et les 48 sélecteurs conservent leurs autorités existantes. Le lien qualifié est une paire de sockets Unix privée. [Garde TX](../../kernel/src/hardware/block/net_trames/v1.rs) · [Autorité de session](../../user/ethernet/tcp_session.rs)

Les routes du banc sont 192.0.2.1 ↔ 192.0.2.2 et 2001:db8:1::1 ↔ 2001:db8:1::2. Les ports locaux 42101 et 42102 appartiennent à des titulaires différents. Le port distant délégué est 43100. Chaque délégation du banc dispose d’une connexion ou d’un enfant en cours d’acceptation, de 768 octets par sens et d’un suivi des octets hors ordre. Un SYN dupliqué conserve l’état existant. L’ISN est produit à chaque ouverture active ou passive à partir de deux lectures réussies de l’aléa du profil. Sur x86 le service vérifie RDRAND par CPUID. Sur Arm le banc admet explicitement FEAT_RNG pour le CPU QEMU max. Une construction Arm sans cette admission refuse l’ouverture. Une source indisponible ou deux échantillons identiques entraînent un refus. L’hôte et sa source d’aléa appartiennent au périmètre de confiance du laboratoire.

Le format IPC v1 emprunte l’enveloppe bornée existante, porte le discriminant `TC` et possède douze opérations. Les tags augmentent à chaque requête sur le canal du titulaire. Le service contrôle le format, les droits, le handle et l’état avant d’agir. Une nouvelle requête désarme l’attente précédente. [Contrat IPC](../../abi/tcp.rs) · [Registre](../registre-abi.md)

Les fenêtres étendues, SACK et timestamps ne sont pas négociés. Le décodeur valide ces offres sur SYN et accepte le MSS. Le profil exclut URG, ECN, fragmentation, extensions IPv6, ouverture simultanée et ports éphémères. La temporisation utilise l’horloge UTC du laboratoire et refuse un recul observé. Le contrôle de congestion à un segment en vol limite le débit. La campagne porte sur des sockets expérimentales en lien privé. La qualification Internet, la résistance sous forte charge, le redémarrage avec réemploi de quadruplets, l’authentification cryptographique du pair et le matériel physique restent ouverts.
