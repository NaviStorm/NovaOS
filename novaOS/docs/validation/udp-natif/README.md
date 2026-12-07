# Qualification des sockets datagrammes v1 · Datagram socket qualification

[Contrat applicatif FR](../../architecture-ethernet/udp-natif.md) · [Application contract EN](../../architecture-ethernet/udp-natif.en.md) · [Mesures et SHA des exécutables / Measurements and executable hashes](resultats.json) · [Captures et traces / Captures and traces](preuves.tar.gz) · [SHA-256](SHA256SUMS)

## Résultats

Le 30 novembre 2026, les quatre démarrages UDP ont abouti. Dans chaque invité, deux processus distincts, compilés à partir de clients Rust et C++, utilisent les canaux du SDK. Le pair externe, sur une paire de sockets Unix privée, lance quatre défis aléatoires à la taille maximale de chaque famille. Chaque application reçoit l’adresse source, rend les octets intacts puis reçoit un datagramme vide. Sur les deux familles, le premier datagramme valide vient du pair avant toute émission UDP invitée. A le reçoit sur sa socket liée. Le banc permet ensuite à B d’utiliser la même famille. Après la révocation externe des deux racines de B, le PCAP montre un nouvel échange IPv6 de A. Les cinq processus invités terminent normalement.

| Invité | Transport Ethernet | Appels IPC A / B | Pages de 4 Kio, ouverture / publication | Défi du pair → retour, min–max |
|---|---|---:|---:|---:|
| Q35 x86_64 | PUT/TAKE | 217 / 225 | 497 / 497 | 9,69–13,15 ms |
| ArmVirt AArch64 | PUT/TAKE | 217 / 225 | 498 / 498 | 7,11–27,97 ms |
| Q35 x86_64 | DATA | 217 / 225 | 495 / 495 | 15,90–18,37 ms |
| ArmVirt AArch64 | DATA | 217 / 225 | 496 / 496 | 14,75–37,16 ms |

Le nombre de pages est l’écart à la base du banc pour tout le parcours. Les états des deux sessions du service occupent ensemble **9 312 octets**, FIFO et tampons TX compris. Le cache de voisins prend 1 024 octets supplémentaires. Les piles, tampons de trames, exécutables et le pilote sont hors de ces deux mesures de structures. Le JSON donne les segments ELF et les six compteurs IPC de chaque acteur (send, receive, put, take, features, autres). Les nombres A/B couvrent la totalité du scénario, y compris refus et fermeture. Les quatre durées par profil incluent l’ordonnancement, la lecture applicative et la réémission. Ce petit échantillon en émulation ne fixe pas d’objectif de performance.

| Contrôle | Observation et portée |
|---|---|
| Données et filtrage | 9 trames invité → pair et 16 pair → invité dans chaque PCAP UDP. Le lecteur indépendant reconstitue ARP, NDP, quatre tuples et leurs charges. Il identifie deux longueurs incorrectes, deux sommes IPv6 nulles et une somme IPv4 non nulle incorrecte. Le service compte les cinq rejets. Une somme IPv4 omise est acceptée. |
| Séparation et révocation | Refus de lier le port de l’autre application, d’émettre hors pair/port, d’utiliser un ancien handle et d’utiliser la délégation révoquée en TX/RX. Contrôle de la FIFO vide, du délai, des droits et de la dernière erreur. La FIFO de deux entrées, la saturation, la lecture courte et la préservation des données lors d’une annulation sont également testées sur hôte. |
| DMA et supports témoins | Les quatre parcours rendent 8 crédits, les 16 réceptions et les 9 transmissions complétées. Sur Q35, le témoin SATA a zéro lecture et zéro écriture mesurées et conserve son SHA-256. La racine VT-d est vide et BME désactivé à la fin. Sur ArmVirt, le lecteur de contrôle retrouve la région P9 attendue, la trace SMMU se termine sans domaine ni emplacement retenu. La campagne ArmVirt établit l’intégrité du témoin relu. |
| Non-régression | Sur chaque architecture, trois démarrages supplémentaires rejouent le socle ARP/NDP/ICMPv4/ICMPv6, le profil IPv4/ICMP précédent et le filtre Ethernet 0x88b5. Les dix PCAP de la livraison sont relus hors ligne. Sur Darwin arm64 natif et sur x86_64 sous Rosetta, les neuf tests UDP, sept tests du socle, quatre tests IPv4 et trois tests du SDK passent sur chaque architecture. |

Sur cache vide, la première version attendait un envoi applicatif pour résoudre le voisin. La lecture déclenche maintenant la sonde avec le droit RX seul. L’essai hôte vérifie que ce droit permet la résolution et interdit l’émission UDP. La disparition d’un client renvoyait `DENIED` et pouvait terminer le service commun. Le service ferme désormais la seule session concernée. Dans un essai ArmVirt, la republication de descripteurs RX en fin de parcours avait laissé 14 pages en quarantaine. Le service sollicite maintenant RX en présence d’une demande admise ou d’une résolution en cours. La politique de quarantaine reste applicable si le pilote ne prouve pas le drainage. Les résultats ci-dessus portent sur les exécutions finales. Le profil double Q35 avec stockage NVMe actif conserve son périmètre de qualification antérieur. [Preuve historique](../socle-reseau/README.md)

## Results

On 30 November 2026, all four UDP guest runs passed. In each guest, two separate Rust and C++ application processes use the SDK. A host peer on a private Unix socket pair sends four random challenges at the maximum payload size for each address family. Each application receives the source endpoint, returns the bytes intact and receives an empty datagram. On both address families the first valid datagram comes from the peer before any guest UDP send. A receives it on a bound socket, then the bench lets B use the same family. After the authority withdraws both of B’s IPC roots, the capture shows a further successful IPv6 exchange by A. All five guest processes exit successfully.

The table above reports IPC calls for each application, whole-path 4 KiB pages at opening and publication, and the minimum and maximum of four peer-observed challenge round trips per profile. The two service sessions occupy **9,312 bytes** including their RX queues and TX staging buffers. The neighbour cache occupies another 1,024 bytes. Stacks, frame buffers, mapped executables and driver storage are outside these structure sizes. The JSON lists executable segments and the six IPC counters per actor. Counts include negative tests and teardown. The latency sample includes scheduling, reading and retransmitting the payload.

* **Transport and checksums.** Each UDP capture contains 9 guest-to-peer and 16 peer-to-guest frames. An independent reader reconstructs ARP, NDP and all four UDP flows. It finds two bad lengths, two forbidden zero IPv6 checksums and one bad nonzero IPv4 checksum. The service records five rejections. A legal omitted IPv4 checksum is exercised.
* **Isolation and lifetime.** Both applications exercise port isolation, a forbidden destination, nonblocking reads, timeouts, rights and service errors. Stale handles and I/O on the revoked grant are denied. Host tests also cover FIFO capacity, overflow, short buffers and cancellation without consuming unread data.
* **DMA and storage.** Each run restores eight credits, releases sixteen RX entries and completes nine TX entries. On Q35 the SATA witness records zero reads and writes and retains its hash. The VT-d root is empty at teardown and BME is off. On ArmVirt the P9 witness region matches on readback. The SMMU trace ends with no retained slot or domain.
* **Regressions.** Three additional boots per architecture exercise the ARP/NDP/ICMPv4/ICMPv6 stack, the earlier IPv4/ICMP profile and Ethernet 0x88b5. All ten captures are verified offline. Nine UDP tests, seven network stack tests, four IPv4 tests and three SDK tests pass on each of native Darwin arm64 and x86_64 under Rosetta.

An empty neighbour cache initially required an application send for resolution. A read now starts the probe, including for an RX-only grant. A host test checks both resolution and denial of UDP sends for that grant. During development, client exit could return `DENIED` and terminate the shared service. Only the affected session now closes. An ArmVirt run also retained fourteen quarantined pages after RX descriptors had been republished during shutdown. The service now requests RX for an admitted read or pending neighbour resolution. The driver’s quarantine rule still applies if drainage cannot be proved. The figures above cover the final runs. Concurrent active NVMe on Q35 retains its earlier, separate qualification. [Earlier evidence](../socle-reseau/README.md)

### Contre-exemples de développement · Development counterexamples

| Invité / Guest | SHA-256 du noyau / Kernel SHA-256 | Extrait du témoin série / Serial excerpt |
|---|---|---|
| Q35, disparition du client / client exit | `61a8e0967ae3754e1c2192893d4b1473c9fe1d1823a31e302fee115c5ab0d589` | `materiel=Err(10) retrait=Ok(0) acteurs=[Exit(11), Exit(5), Exit(5)]` |
| ArmVirt, RX republiée / RX reposted | `6446092f606bc00344f05eb4487cce40df71dbb6ad7ca200b8e9e36b453a2273` | `E3C VirtIO-IOMMU generation=4 rendus=8 quarantaine=14 detache=false` |

## SDK source autonome · Standalone source SDK

Le [SDK expérimental](sdk-source.tar.gz) se construit hors du dépôt. L’extraction vérifiée a produit une bibliothèque Rust exportant les symboles C v1 et deux exécutables ELF64 statiques pour chacune des deux architectures. Les quatre nouvelles éditions de liens vérifient l’autonomie de la distribution source. Les exécutables démarrés sous QEMU sont ceux identifiés dans les rapports de construction de chaque invité. Le SHA-256 de l’archive SDK figure dans [les résultats](resultats.json).

The [experimental SDK](sdk-source.tar.gz) builds outside the repository. From a verified extraction, both architectures produced a Rust library exporting the C v1 symbols and two statically linked ELF64 applications. These four links verify the stand-alone source distribution. The binaries booted under QEMU are identified separately in each guest build report. The [results](resultats.json) record the SDK archive digest.

## Relecture et reproduction · Verification and reproduction

La relecture vérifie les SHA-256 des deux livrables et des 93 membres, puis redécode les dix PCAP. Les journaux hôtes, sorties série, rapports QMP, traces VT-d/SMMU et empreintes ELF sont conservés par profil. Les binaires contiennent des informations de débogage dépendantes du chemin de construction. Le champ `commit_sources` du banc identifie le parent testé avec les modifications de travail. Le rapport de construction donne le SHA des octets ELF effectivement utilisés.

Offline replay verifies both delivery digests and all 93 member hashes, then decodes all ten captures. The archive includes the host test logs, guest serial output, per-profile QMP reports, VT-d/SMMU traces and ELF digests. Executables contain path-dependent debug data. The bench records the source parent with working-tree changes. Build reports identify the actual executable bytes.

```sh
python3 -B novaOS/tests/ethernet_v1/preuves_udp.py
python3 -B novaOS/tests/ethernet_v1/sdk_udp.py --check novaOS/docs/validation/udp-natif/sdk-source.tar.gz
python3 -B novaOS/scripts/inventaire_externe/udp_natif.py verify
python3 -B novaOS/scripts/controle_api_publiques.py
make -C novaOS abi-check
```

Pour rejouer les invités sur le banc du projet, utiliser un sous-répertoire neuf de `OS-build`, les prérequis Ethernet historiques et au moins 30 Gio libres. Le lanceur acquiert le verrou QEMU partagé. Les deux exécutables applicatifs sont construits par Cargo avec le SDK, clang et un éditeur de liens compatible avec les cibles nues. Le pair n’ouvre aucune interface du réseau de l’hôte.

To reproduce the guest runs, use a fresh directory under `OS-build`, the existing Ethernet lab prerequisites and at least 30 GiB free. The launcher acquires the shared QEMU lock. Cargo builds both application executables using the SDK, clang and the bare-metal target linker. The peer uses only its private socket pair.

```sh
out=$(mktemp -d ../OS-build/udp-natif.XXXXXXXX) || exit 1
compiler=$(rustup which --toolchain stable rustc) || exit 1
bench=novaOS/tests/ethernet_v1
sdk=novaOS/docs/validation/udp-natif/sdk-source.tar.gz
mkdir "$out/sdk-extrait" && tar -xzf "$sdk" -C "$out/sdk-extrait" || exit 1
(cd "$out/sdk-extrait" && shasum -a 256 -c --quiet SHA256SUMS) || exit 1
for isa in aarch64 x86_64; do
  case "$isa" in aarch64) host=arm64 ;; x86_64) host=x86_64 ;; esac
  python3 -B "$out/sdk-extrait/sdk.py" --arch "$isa" --out "$out/sdk-$isa" > "$out/sdk-$isa-autonome.log" || exit 1
  "$compiler" --edition=2024 --test --target "$isa-apple-darwin" --cfg 'feature="udp-v1-ffi"' \
    "$out/sdk-extrait/libs/nova-system/src/lib.rs" -o "$out/sdk-test-$isa" || exit 1
  /usr/bin/arch "-$host" "$out/sdk-test-$isa" > "$out/sdk_tests-$isa.log" || exit 1
  for suite in udp_tests socle ipv4; do
    "$compiler" --edition=2024 --test --target "$isa-apple-darwin" "$bench/$suite.rs" -o "$out/$suite-$isa" || exit 1
    /usr/bin/arch "-$host" "$out/$suite-$isa" > "$out/$suite-$isa.log" || exit 1
  done
done
for isa in q35 arm; do
  for profile in udp udp-data reseau ipv4 historique-88b5; do
    python3 -B "$bench/qualifier_ipv4.py" "$out" --arch "$isa" --cas "$profile" || exit 1
  done
done
python3 -B "$bench/preuves_udp.py" --campagne "$out" --preuves "$out/preuves"
```

A8 reste fermé. Le banc autorise deux ports locaux et un pair synthétique. La résistance à l’usurpation sur un réseau partagé et le matériel physique restent hors qualification. A8 remains closed. The lab grants two local ports and one synthetic peer. Physical hardware and spoofing on a shared network remain outside qualification.
