# Après T6 · état livré et ordre de réalisation de v0.30.0

**Résultat du mandat IPv4/ICMP du 30 novembre 2026.** Le profil de laboratoire autorisé échange désormais des Echo dans les deux sens sous Q35 et ArmVirt. Le rapport précise les adresses admises, la révocation et les preuves de coexistence avec le stockage. [Qualification IPv4/ICMP](../architecture-ethernet/ipv4-icmp.md)

## Ce que le socle fournit aujourd’hui

| Domaine | Résultat utilisable | Limite de la preuve |
|---|---|---|
| Réseau | Sous QEMU, Ethernet v1 transporte les Echo IPv4 après ARP et ICMPv6 après NDP. Q35 et ArmVirt vérifient le cache, les filtres et la révocation. [Qualification](../architecture-ethernet/socle-reseau.md) | Lien privé, adresses statiques, voisins sur le même lien. Les transports, le routage et les sockets applicatives restent à réaliser. |
| Console et données | Le clavier USB HID commande `nsh` en espace utilisateur. Les essais 6F sur ArmVirt et 6F.1 sur Q35 relient le clavier, le shell et le volume NovaFS autorisé. [6F](../nsh-novafs-6f.md) · [6F.1](../validation/nsh-novafs-6f1/rapport.md) | Les baux, l’isolation DMA et les preuves portent sur les topologies exercées. L’installation du serveur sur disque physique reste ouverte. |
| NovaFS P9 | T1–T6 est intégré dans `main` au commit `b9ed8b2a646170c4ba0fe87ce963ebf12e2d37b4`. T6 qualifie le moteur et le service de T5 sur les deux architectures, en secteurs de 512 et 4 096 octets. Les 16 démarrages couvrent le lot CoW multifichier, la récupération après saturation et la relecture. [Clôture T6](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/t6/README.md) | La sauvegarde durable de référence de 4 Mio a pris de 404,688 à 456,000 ms côté hôte, avec 64 allers-retours, dons acquittés compris, et deux FLUSH. La fraîcheur après restauration, la panne électrique physique et les performances générales du stockage sortent de cette mesure. |
| Contrats et outils | Le SDK Rust croisé 0.2.0 est livré. Les clients transactionnels Rust, C et C++ exercent l’extension T3. Le registre courant rattache les 48 sélecteurs aux opérations natives. La référence hors ligne FR/EN rassemble 1 521 083 identifiants et 4 737 688 observations d’API. [SDK](../cloture-rust-v0.20.0.md) · [T3](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/transactions-natives/t3/README.md) · [Référence locale](../api-publiques/reference-locale.md) | Une observation documente un symbole dans un contexte donné. Le registre indique séparément implémentation et qualification. La compilation native des trois langages, le débogage et l’auto-compilation du système restent à livrer. |
| Matériel physique | La MOA a relevé le verdict SMP de 6B.1 sur MSI et Dynabook. Le registre détaille le profil STANDARD, les résultats par machine et les réserves. [Registre physique](../validation/qualifications-demarrage.md) | Ces démarrages ne qualifient ni l’installation quotidienne, ni la pile réseau, ni l’isolation DMA physique. Tout nouvel essai physique exige une autorisation A8. |

## Ordre des travaux restants

| Ordre et jalon | Travaux restant à réaliser | Dépendance déterminante |
|---|---|---|
| 1 · Socle réseau v0.25.0 | Double pile, ARP/NDP, [UDP](../architecture-ethernet/udp-natif.md) et [TCP](../architecture-ethernet/tcp-natif.md) intégrés dans `main`. Le candidat [réseau configurable](../architecture-ethernet/reseau-configurable.md) qualifie les routes statiques, les ports éphémères et la commande `netctl` sur Q35 et ArmVirt. | Intégration de la configuration soumise à la MOE. Les garanties du banc couvrent son interface et ses pairs délégués. |
| 2 · v0.26.x | Configurer la double pile, les voisins, DHCP/DHCPv6, DNS, NTP et le pare-feu. Enchaîner TLS 1.3, SSH, SFTP/SCP, puis VLAN, agrégation de liens et découverte de services. | Pour les protocoles sécurisés, qualifier l’entropie, le temps, les clés, les identités et le retrait des droits. |
| 3 · v0.27.x | LDAP/LDAPS et Kerberos, puis HTTP/1.1, HTTP/2 et WebDAV. Qualifier QUIC avant HTTP/3, puis les usages 802.1X et VPN. Avancer en parallèle les SDK et le cycle de vie des applications. | Rapprocher les identités des capacités natives. Réutiliser NovaFS et le superviseur pour les usages fichiers et applicatifs. |
| 4 · v0.28.x | NFSv4.1/v4.2 et SMB 3.1.1 en client et serveur, iSCSI, puis supervision, journaux, messagerie et MQTT. Livrer installation, restauration, distribution signée et mise à jour avec secours. | Identités, ACL et reprise vérifiées sur cible distincte. Disposer du secours avant l’activation des mises à jour A/B. |
| 5 · v0.29.x puis v0.30.0 | Intégrer le candidat et exercer S01–S16, les rôles réseau, le développement et l’exploitation quotidienne sur les deux architectures. Qualifier l’installation physique sur autorisation distincte. | Sur le candidat, compiler, lier, déboguer et exécuter les applications natives, puis reconstruire NovaOS depuis NovaOS. Livrer SDK, manuels FR/EN et corpus de compatibilité binaire. |

Les autres travaux du chemin critique gardent leurs dépendances. Qualifier la **sauvegarde et la restauration natives avant les compilateurs**, les API requises et le POSIX du serveur et des outils avant les logiciels qui les utilisent. NovaKeyStore, la gestion des droits, les travaux CPU hétérogènes et le minimum de qualification de 1 024 CPU restent exigibles. Les 18 lots ARC-027 et les suspensions existantes conservent leurs décisions propres. La compatibilité binaire ascendante commence à v0.30.0. La première stable sera décidée ultérieurement. [Jalons et dépendances](proposition.md#jalons-réseau-validés) · [Recette serveur](acceptation-serveur.md) · [CPU](cpu-prestable.md) · [Critères, risques et dette](jalon-prestable.md)

## Mandat IPv4/ICMP d’origine

**Objet à valider.** Réaliser un aller-retour IPv4/ICMP Echo en espace utilisateur sur un lien QEMU privé, avec adresses IP et MAC unicast explicites. Cette première étape permet de vérifier la remise d’un paquet aux deux extrémités avant d’introduire la découverte de voisins, les transports et la configuration dynamique.

1. **Autorité.** Faire statuer la MOE sur un profil de laboratoire autorisant l’EtherType IPv4 `0x0800` pour le pair désigné. Le profil historique conserve ses filtres. Si l’autorité manque, consigner le refus. Maintenir les 48 sélecteurs, les crédits, le contrôle des MAC, les droits DMA et la garde de coexistence réseau/stockage.
2. **Réalisation.** Réutiliser le contrat Ethernet v1 et le transport PUT/TAKE avec repli DATA négocié. Placer l’interprétation IPv4/ICMP dans un service utilisateur générique, commun aux deux architectures. Documenter en français et en anglais le sous-ensemble traité, ses refus et son rattachement aux API natives.
3. **Acceptation proposée.** Sur Q35 et ArmVirt, obtenir une requête et sa réponse dans chaque sens avec un pair indépendant. Rapprocher la capture du pair, les octets reçus et les compteurs du service. Exercer trame hors filtre, longueurs et sommes de contrôle invalides, révocation et tentative après fermeture. Contrôler les compteurs et l’intégrité du stockage témoin. Distinguer le résultat par architecture.
4. **Livraison.** Rapporter les trames échangées ou refusées, les échanges IPC, la mémoire utilisée, la latence observée et les limites du profil. La proposition porte uniquement sur les invités de laboratoire. La double pile complète et les services réseau suivent la séquence déjà validée. [Contrat Ethernet v1](../architecture-ethernet/contrat-v1-phase2.md) · [Mesures et transports](../architecture-ethernet/phase3b.md)

## Bases de la réconciliation

| Source | Révision |
|---|---|
| Socle GitHub et méthode de développement | [main · 6a911058](https://github.com/NaviStorm/NovaOS/commit/6a91105806d0fc0a1cd8dad3ba339c5ea6113513) |
| Feuille de route réseau approuvée | [39b4fd1a](https://github.com/NaviStorm/NovaOS/commit/39b4fd1a99b8591b317ac09a5633cd63ba524c6b) |
| Catalogue intégral, générateur et preuves | [e64ab128](https://github.com/NaviStorm/NovaOS/commit/e64ab1282ad2d4ba2f9cc7bc56794dd290f93ae1) |
| Clôture transactionnelle | [T6 · bc7afe36](https://github.com/NaviStorm/NovaOS/commit/bc7afe362ea629653492ac761b36243d0a91b3f5) |
