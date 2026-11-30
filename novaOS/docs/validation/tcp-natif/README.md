# Qualification TCP IPv4/IPv6 sous QEMU · TCP qualification under QEMU

Le 30 novembre 2026, deux applications ont échangé des flux simultanés dans chacun des quatre démarrages. Le client Rust ouvre une connexion sortante. Le serveur C++ accepte la connexion entrante du pair et utilise les fonctions C du SDK. Les rôles IP sont inversés dans le deuxième démarrage de chaque architecture. Le témoin lit les trames hors de l’invité sur un lien Unix point à point. [Contrat FR](../../architecture-ethernet/tcp-natif.md) · [English contract](../../architecture-ethernet/tcp-natif.en.md) · [Résultats machine](resultats.json)

## Résultats mesurés / Measured results

A désigne l’ouverture active de NovaOS et B son serveur. Les temps de handshake vont du premier SYN au troisième segment observé, en millisecondes. La retransmission est le délai réel mesuré par le pair entre le segment qu’il abandonne et sa nouvelle réception. Les compteurs IP, Ethernet et pilote incluent les opérations SEND, RECEIVE, PUT, TAKE, FEATURES et autres, y compris les sondages. Plusieurs acteurs comptabilisent la même interaction. Les 128 requêtes logiques en sont une mesure distincte.

A is the NovaOS active opener and B its listening server. Handshake times measure the first SYN to the third observed segment in milliseconds. The peer measures elapsed wall time from discarding the first data segment to receiving its retransmission. IP, Ethernet and driver counts include SEND, RECEIVE, PUT, TAKE, FEATURES, other operations and polling. Totals across actors double-count interactions. The 128 logical application requests measure a different boundary.

| Invité / Guest | A / B | Handshake A / B (ms) | Retransmission A (ms) | Requêtes / Requests | Opérations IP / Ethernet / pilote |
|---|---|---:|---:|---:|---:|
| Q35 x86_64 | IPv4 / IPv6 | 2,53 / 5,83 | 2 061 | 128 | 6 556 / 8 502 / 5 239 |
| Q35 x86_64 | IPv6 / IPv4 | 2,43 / 6,79 | 2 053 | 128 | 6 371 / 8 272 / 5 101 |
| ArmVirt AArch64 | IPv4 / IPv6 | 3,46 / 18,72 | 2 904 | 128 | 5 663 / 7 387 / 4 567 |
| ArmVirt AArch64 | IPv6 / IPv4 | 3,45 / 14,87 | 2 057 | 128 | 4 891 / 6 422 / 3 988 |

| Élément mesuré / Measured object | Q35 | ArmVirt |
|---|---:|---:|
| État des deux sessions / Both session objects | 5 392 octets | 5 392 octets |
| Mémoire des segments ELF de l’acteur IP / IP actor loadable segment bytes | 41 316 | 49 032 |
| Pages des segments ELF / Loadable segment pages (4 Kio) | 11 | 13 |
| Pages IPC à l’ouverture du port / Port IPC pages on open | 13 | 13 |
| Crédits Ethernet rendus / Ethernet credits returned | 8 | 8 |
| Lectures / écritures du disque témoin / Witness reads / writes | 0 / 0 | 524 / 0 |
| Pages DMA du NIC retenues / NIC DMA pages quarantined | 0 | 11 |

La mesure des sessions inclut les tampons et le réassemblage. Le bloc TCP seul occupe 2 496 octets pour 768 octets par sens sur l’hôte ARM64. Les segments ELF, les pages IPC partagées et la pile du service relèvent de comptabilités différentes. Le pic de RAM global reste non mesuré. La précision temporelle et la charge du banc excluent toute généralisation à une liaison physique.

The session measurement includes buffers and reassembly. The TCP control block alone takes 2,496 bytes with 768-byte directional buffers on the ARM64 host. Loadable ELF segments, shared IPC pages and the service stack have different accounting scopes. System-wide peak RAM was not measured. The harness timing resolution and load limit performance comparisons with physical networks.

## Périmètre vérifié

- À chaque démarrage, A envoie 2 053 octets puis une empreinte applicative de 8 octets calculée sur le défi de 1 847 octets du pair. B reçoit 1 691 octets choisis par le pair et les renvoie transformés. Le lecteur PCAP reconstruit chaque sens par numéro de séquence, vérifie les sommes des pseudo-en-têtes et compare tous les octets. La relecture par tcpdump trouve dans chaque capture 181 segments TCP à somme correcte et le segment à somme volontairement incorrecte.
- Les défis du pair arrivent en désordre avec un doublon. Le pair perd un segment de A, annonce ensuite une fenêtre nulle, observe une sonde d’un octet et rouvre la fenêtre. Le PCAP confirme l’acquittement des deux FIN sur A et le RST distant sur B. Le lecteur retrouve également un SYN dupliqué, un RST à somme erronée et un segment destiné au port non délégué. Deux refus sont comptés en invité.
- L’application vérifie le refus d’écoute sur une socket TX seule, la fermeture d’un handle, le refus d’un ancien handle, la saturation du quota, le refus du port de l’autre application et l’expiration d’une attente sans perte des futures données. B ferme son enfant après le reset et vérifie l’état du listener. Le retrait externe ferme ses deux racines. A vérifie ce retrait avant sa dernière écriture. Les deux applications, le service IP, Ethernet et le pilote terminent avec un code zéro.
- Chaque invité rend les 87 trames RX et constate 99 émissions terminées. Sur Q35, les tables VT-d relues sont vides au retrait, la file d’invalidation est acquittée, BME vaut zéro et le SHA-256 du disque témoin est identique. Sur ArmVirt, les 524 lectures comprennent le démarrage et le témoin de stockage du banc. Le volume P9 relu est identique, avec zéro écriture observée. Le masque de retour RX 0x007F laisse 11 pages DMA sur 22 en quarantaine. La relecture des traductions QEMU retrouve exactement les 11 emplacements attendus. Le pilote refuse un nouveau rattachement. Le bilan noyau conserve 20 cadres au total, structures de médiation comprises. Cette quarantaine interdit d’annoncer une restitution complète sur ArmVirt.
- Quatorze tests du moteur et de l’autorité passent sur Darwin ARM64 et quatorze sous Rosetta x86_64. Ils couvrent le bouclage des séquences, les ACK partiels, la fermeture locale brutale, l’expiration du SYN, les fenêtres pleines, le filtrage du quadruplet, les options, le manque d’aléa, l’expiration du voisin avant SYN, le quota passif et l’isolation des réponses IPC. Les quatre parcours hôtes multiprocessus utilisent le SDK et une IPC de substitution privée. Un banc distinct fait traiter un flux IPv4 par libslirp 4.9.7 en mode restreint, avec 4 099 octets par sens et une retransmission. Les délais simulés de ce banc ne figurent pas dans les mesures QEMU.
- Quatre démarrages de non-régression couvrent UDP et le socle IP sur Q35 et ArmVirt, avec Echo IPv4/IPv6, ARP et NDP. Les deux noyaux TCP conservent 48 sélecteurs. Le filtre historique et les mécanismes matériels de retrait sont ceux du socle UDP. La campagne ne mesure pas de charge disque NovaFS concurrente avec TCP.
- Le SDK source est extrait dans un répertoire neuf. Les bibliothèques pour x86_64 et AArch64 et les ELF applicatifs y sont recompilés et liés. L’exemple C11 est compilé pour les deux cibles. Les processus invités du scénario sont Rust et C++ avec appels aux symboles C.

## Verified scope

- In every run A sends 2,053 bytes and an eight-byte application digest of a 1,847-byte peer challenge. B receives 1,691 independently chosen bytes and returns a transformation. The offline PCAP reader reconstructs both directions by sequence number, checks the transport pseudo-headers and compares all bytes. A second decode with tcpdump identifies 181 valid TCP checksums and the deliberately incorrect segment in each capture.
- The peer reorders and duplicates challenge data, drops one A segment, closes its receive window, observes a one-byte probe and reopens the window. Captures show both FIN acknowledgements on A and a peer reset on B. A duplicate SYN, a corrupt-checksum RST and a segment sent to an ungranted port appear in the traces. The guest counts the two invalid segments.
- Applications exercise denial of listening on a TX-only socket, handle closure, stale handle rejection, the per-principal quota, cross-principal bind denial and a readiness timeout before later data arrives. B closes its reset child and verifies that its listener remains available. A confirms external withdrawal of both B roots before its final write. Both applications, IP, Ethernet and the driver exit with status zero.
- Each guest returns all 87 RX frames and observes 99 completed transmissions. On Q35 the final VT-d tables are empty, the invalidation queue is acknowledged, BME is clear and the storage witness digest is unchanged. ArmVirt records 524 reads including boot and the storage check. The P9 volume reads back identically with zero writes. RX return mask 0x007F leaves 11 of 22 NIC DMA pages quarantined. Offline analysis of QEMU translations identifies exactly those 11 slots. Reattachment is refused. Kernel accounting retains 20 frames overall including mediation structures. Full ArmVirt reclamation remains unqualified.
- Fourteen engine and authority tests pass on native Darwin ARM64 and fourteen under x86_64 Rosetta. They exercise sequence wrap, partial ACKs, local abortive close, SYN expiry, full windows, tuple filtering, options, missing entropy, neighbour expiry before SYN, passive quota and IPC reply isolation. Four host multiprocess runs use the SDK with a private IPC substitute. In a separate test the portable engine exchanges 4,099 bytes in each direction with restricted libslirp 4.9.7 over IPv4, with one retransmission. Simulated timing from this fixture is excluded from guest measurements.
- Four additional boots cover UDP and the shared IP service on Q35 and ArmVirt, including IPv4/IPv6 Echo, ARP and NDP. Both TCP kernels retain 48 selectors. The historical filter and hardware withdrawal mechanisms derive from the UDP baseline. Concurrent NovaFS disk load with TCP was not measured.
- The source SDK is extracted to a fresh directory and used to compile and link both bare-metal libraries and application ELFs. The C11 example compiles for both targets. The guest application processes in this qualification use Rust and C++ linked to the C symbols.

## Preuves et reproduction / Evidence and reproduction

[Archive des captures, séquences et traces / Capture and trace archive](preuves.tar.gz) · [SDK source](sdk-source.tar.gz) · [Empreintes / Checksums](SHA256SUMS)

Les entrées `ancienne-garde` proviennent des exécutables de développement antérieurs à l’autorisation du filtre. La médiation retournait `Err(3)` et le pair ne voyait aucun segment TCP émis par NovaOS. Elles conservent le contre-exemple et ses identités ELF. La dernière campagne associe chaque noyau exécuté à sa propre empreinte. Le fichier `sources-sur-base.json` identifie les sources et outils modifiés depuis la base UDP qualifiée. Les ELF de débogage peuvent embarquer des chemins de construction. Les temps, les ISN et les défis du pair varient entre essais.

The `ancienne-garde` records precede the lab filter approval. Mediation returned `Err(3)` and the peer observed no outbound NovaOS TCP segment. Those records preserve the counterexample and its ELF identities. Each final run records the hash of its loaded kernel. The archive’s `sources-sur-base.json` identifies changed sources and tools relative to the accepted UDP base. Debug ELFs can contain build paths. Timing, ISNs and peer challenges vary between runs.

Avant nettoyage, les quatre noyaux TCP ont été recompilés dans les mêmes chemins avec la même chaîne Rust. Le SHA-256 de chaque ELF correspond à celui du noyau exécuté, consigné dans `construction.json` pour ce profil.

Before cleanup, all four TCP kernels were rebuilt at the same paths with the same Rust toolchain. Each ELF matched the SHA-256 recorded for the running kernel in the corresponding profile’s `construction.json`.

Depuis la racine du dépôt / From the repository root:

```sh
python3 -B novaOS/tests/ethernet_v1/preuves_tcp.py --sources
python3 -B novaOS/tests/ethernet_v1/sdk_udp.py --check novaOS/docs/validation/tcp-natif/sdk-source.tar.gz
python3 -B novaOS/scripts/inventaire_externe/tcp_natif.py verify
python3 -B novaOS/scripts/controle_api_publiques.py
python3 -B novaOS/scripts/generate_abi.py --check
```

La reproduction des invités utilise les prérequis du banc Ethernet historique, deux cibles Rust nues, clang, OVMF et Limine. Le script prend le verrou partagé et conserve une marge au-dessus des 30 Gio requis. Les tests hôtes exigent le Mac ARM64, Rosetta, libslirp 4.9 et pkg-config. Le SDK installé sur NovaOS ne dépend pas de libslirp. La procédure ci-dessous assemble une nouvelle campagne. Les anciens contre-exemples restent dans l’archive publiée.

Guest reproduction requires the historical Ethernet bench inputs, both bare-metal Rust targets, clang, OVMF and Limine. The runner takes the shared lock and enforces headroom above the 30 GiB reserve. Host fixtures require an ARM64 Mac, Rosetta, libslirp 4.9 and pkg-config. The NovaOS SDK has no libslirp dependency. This procedure produces a fresh campaign. Earlier counterexamples remain in the published evidence.

```sh
set -e
bench=novaOS/tests/ethernet_v1
out=$(mktemp -d ../OS-build/tcp-natif.XXXXXXXX)
python3 -B "$bench/qualifier_tcp_hote.py" "$out/hotes"
for isa in q35 arm; do
  for profile in tcp4 tcp6 udp reseau; do
    python3 -B "$bench/qualifier_ipv4.py" "$out/final" --arch "$isa" --cas "$profile"
  done
done
python3 -B "$bench/preuves_tcp.py" --campagne "$out" --preuves "$out/preuves"
```

Le profil qualifie un lien QEMU privé, deux titulaires et une route déléguée par famille et titulaire. La conformité intégrale à TCP, le comportement Internet et le matériel physique restent ouverts. A8 demeure fermé. / Qualification covers a private QEMU link, two principals and one delegated route per family and principal. Full TCP compliance, Internet operation and physical hardware remain open. A8 remains closed.
