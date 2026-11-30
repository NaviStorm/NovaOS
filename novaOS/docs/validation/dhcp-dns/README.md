# Qualification de la configuration DHCP et de la résolution DNS

Le terminal NovaOS et une seconde application ont résolu des noms sur Q35 x86_64 et ArmVirt AArch64. Le pair indépendant a attribué successivement deux adresses par famille sur chaque architecture. Les changements de bail et de serveur DNS ont pris effet dans le même démarrage. [English](README.en.md) · [Commandes et contrat du SDK](../../architecture-ethernet/dhcp-dns.md)

## Essais et témoins

La base qualifiée est `2fa57e6163e54c33b7d4ce8cd44f68442841ae60`. L’archive contient les empreintes des sources modifiées sur cette base, des ELF réellement lancés et de leurs composants. Le service utilisateur emploie Ethernet v1 et VirtIO-net. Le pair Python dispose d’une extrémité de socket Unix privée. Le banc fonctionne sans interface réseau de l’hôte, TAP, NAT ni accès à Internet.

| Contrôle | Observation |
|---|---|
| DHCPv4 | Offre hors périmètre rejetée, offre autorisée sélectionnée, ACK associé au XID. Publication du /29, de la route 198.51.100.0/24 via 192.0.2.3 et du DNS. RELEASE, nouvelle attribution, renouvellement unicast, réattribution par diffusion puis expiration après silence du serveur. |
| DHCPv6 | Annonce de XID étranger rejetée. IA_NA, DUID client et serveur, IAID et IA_PD vérifiés. Deux adresses successives, préfixe 2001:db8:100::/56, renouvellement, réattribution, réponse au RELEASE et expiration. La route IPv6 reste administrée indépendamment. |
| DNS et cache | A sur IPv4, A et AAAA sur IPv6, AAAA après basculement IPv4 → IPv6. Réponses à identifiant étranger écartées. Les captures distinguent une réponse en cache, la nouvelle requête après expiration et la requête après modification du serveur. Alias compressé avec TTL borné, NXDOMAIN, troncature et délai sans serveur répondant. |
| Applications | Le terminal Rust utilise `netctl` et `resolve`. Un second processus C++ demande un AAAA et exécute un appel C11 pour un nom de 253 octets. L’application B dispose de son propre canal et reçoit un refus de configuration. Vérification du nom à double point terminal dans l’appel C11. |
| Configuration et révocation | Une adresse DNS interdite conserve toute la liste précédente. La révocation du titulaire efface ses fragments, son cache et sa demande en cours. Les contrôles hôtes vérifient indépendamment la poursuite de l’autre session et le retrait d’une liaison UDP dont l’adresse change. |
| Compatibilité | Quatre démarrages supplémentaires par architecture exercent le terminal statique, TCP sur IPv4, UDP double pile et les voisins/échos ARP, NDP, ICMPv4 et ICMPv6. Les oracles des profils précédents relisent leurs propres captures et traces. Le registre conserve 48 sélecteurs noyau. |
| Langues et SDK | Dialogue nsh en anglais et en français, consultation des baux, motifs d’erreur et manuel. Construction et édition de liens du kit Rust/C11/C++ pour les deux cibles depuis une extraction autonome. |

Les 49 tests hôtes par architecture comprennent 11 tests DHCP/DNS, 8 de configuration/routage, 9 UDP, 14 TCP et 7 IP. Ils exécutent les modules utilisés par les invités, avec une horloge et des échanges IPC pilotés pour reproduire les erreurs. Darwin ARM64 et Darwin x86_64 sous Rosetta ont exécuté les mêmes tests. Les deux captures DHCP/DNS ont été relues hors ligne par un décodeur indépendant et par `tcpdump`. Le premier rapproche transactions et réponses, valide les checksums et compare les données au verdict du terminal.

## Mesures du profil automatique

| Mesure par démarrage | Q35 x86_64 | ArmVirt AArch64 |
|---|---:|---:|
| Commandes du terminal | 47 | 47 |
| Trames invité → pair / pair → invité | 41 / 28 | 41 / 28 |
| Requêtes IPC applicatives traitées | 98 | 98 |
| État des sessions et services, octets | 18680 | 18680 |
| Crédits Ethernet disponibles à la fermeture | 8 | 8 |
| Lectures / écritures du témoin de stockage | 0 / 0 | 513 / 0 |
| Entrées DMA retenues en quarantaine | 0 | 8 |
| DNS au pair, min / médiane / max (µs) | 26 / 44,5 / 102 | 20 / 40 / 69 |

Les tailles correspondent aux structures des sessions de transport, du gestionnaire de configuration et du service DHCP/DNS. Les compteurs IPC portent sur tout le dialogue des deux applications. Les délais DNS proviennent de douze paires de trames horodatées du côté du serveur et comprennent son traitement local. La latence de bout en bout ressentie par une application et le débit de production restent à mesurer. [Compteurs par acteur, résultats et mesures brutes](resultats.json)

Sur Q35, le témoin SATA est identique avant et après. Les compteurs indiquent zéro lecture et zéro écriture. La trace confirme l’arrêt du bus mastering et la racine VT-d vide. Sur ArmVirt, le témoin a été relu à l’identique. Le compteur bloc couvre le démarrage et le scénario entier. Les pages RX dont la restitution est incomplète restent en quarantaine selon le contrat existant. Les tables et reçus correspondants figurent dans les preuves.

## Contrôles de cohérence

Le SDK et le décodeur acceptaient chacun un point terminal facultatif. Leur combinaison pouvait accepter deux points. Le SDK rejette désormais ce cas avant émission. Le test C11 l’exerce depuis la seconde application. La lecture NCFG de l’interface fournit l’origine dans la même réponse que l’adresse et sa génération. Cela évite de déduire le mode d’attribution des droits DNS du lecteur ou d’une deuxième lecture du bail. La confirmation d’un RELEASE DHCPv6 distingue également le succès global d’une réponse comportant une erreur par association. Le retrait local reste immédiat après émission.

La recherche d’historique des API classait toutes les éditions NovaOS dans la seule liste des révisions générales. Les éditions réseau possèdent désormais leur ordre explicite. La recherche d’un symbole DNS restitue l’édition de laboratoire et l’état de qualification sur les deux cibles.

## Reproduction et limites

Depuis la racine du dépôt, contrôler les preuves sans démarrer QEMU :

```sh
(cd novaOS/docs/validation/dhcp-dns && shasum -a 256 -c SHA256SUMS)
env PYTHONDONTWRITEBYTECODE=1 python3 novaOS/tests/ethernet_v1/preuves_auto.py --sources --tcpdump
env PYTHONDONTWRITEBYTECODE=1 make -C novaOS abi-check
env PYTHONDONTWRITEBYTECODE=1 python3 novaOS/scripts/inventaire_externe/auto_natif.py verify
```

Pour une nouvelle campagne, utiliser le banc Ethernet qualifié, ses fixtures Q35 et ArmVirt, les chaînes Rust/Clang et un répertoire neuf sous OS-build. Le lanceur prend le verrou partagé pour chaque invité. Les preuves peuvent être conservées dans le même répertoire privé avant comparaison avec la livraison.

```sh
campagne=$(mktemp -d ../OS-build/dhcp-dns.XXXXXXXX)
env PYTHONDONTWRITEBYTECODE=1 python3 novaOS/tests/ethernet_v1/reproduire_auto.py "$campagne/campagne"
env PYTHONDONTWRITEBYTECODE=1 python3 novaOS/tests/ethernet_v1/preuves_auto.py --campagne "$campagne/campagne" --preuves "$campagne/preuves" --sources --tcpdump
```

Les identifiants tirés de l’entropie, les horaires et les compteurs d’ordonnancement varient à chaque démarrage. Préserver les nouvelles preuves utiles, vérifier leur relecture, puis retirer le répertoire de campagne selon les consignes du dépôt. [Archive des captures et traces](preuves.tar.gz) · [Kit source](sdk-source.tar.gz) · [Empreintes SHA-256](SHA256SUMS)

Le profil qualifié comporte une interface, deux applications et des serveurs explicitement admis. Adresses, préfixes et routes sont soumis à la délégation du laboratoire. Le préfixe délégué peut être consulté. Le routage aval, les relais DHCP, la conservation de baux après redémarrage, la sélection entre plusieurs serveurs DHCP concurrents et l’interopérabilité sur un LAN réel restent hors qualification. Le résolveur renvoie la première adresse du type demandé. Le DNS est en clair, avec une erreur explicite sur réponse tronquée. Le profil de production, le repli DNS sur TCP, DNSSEC et le DNS chiffré restent ouverts. A8 reste fermé.
