# DHCP configuration and DNS resolver qualification

The NovaOS shell and a second application resolved names on Q35 x86_64 and ArmVirt AArch64. The independent peer assigned two successive addresses per family on each architecture. Lease and DNS server changes took effect within the same boot. [Français](README.md) · [Commands and SDK contract](../../architecture-ethernet/dhcp-dns.en.md)

## Tests and evidence

The qualified base is `2fa57e6163e54c33b7d4ce8cd44f68442841ae60`. The archive identifies the modified sources relative to that base, the exact booted ELFs and their embedded components by hash. The userspace service uses Ethernet v1 and VirtIO-net. The independent Python peer owns one end of a private Unix socket. The bench uses no host network interface, TAP, NAT or Internet connection.

| Check | Observation |
|---|---|
| DHCPv4 | Rejected an out-of-policy offer, selected the admitted offer and matched its ACK to the transaction. Published the /29, the route to 198.51.100.0/24 via 192.0.2.3, and DNS. Exercised release, assignment of a different address, unicast renewal, broadcast rebinding, then expiration after server silence. |
| DHCPv6 | Rejected an advertisement with an unrelated transaction ID. Verified IA_NA, client and server DUIDs, IAIDs and IA_PD. Exercised two addresses, the delegated 2001:db8:100::/56 prefix, renewal, rebinding, a reply to RELEASE, and expiration. IPv6 routing remains independently administered. |
| DNS and cache | A over IPv4, A and AAAA over IPv6, and AAAA with IPv4-to-IPv6 server failover. Mismatched response IDs were discarded. Captures distinguish a cache hit, a fresh query after TTL expiry and a fresh query after a server change. Compressed alias with limited TTL, NXDOMAIN, truncation and timeout with unresponsive servers. |
| Applications | The Rust shell uses `netctl` and `resolve`. A separate C++ process queries AAAA and runs a C11 lookup for a 253-byte name. Application B owns a separate IPC channel and its configuration request is denied. The C11 client checks rejection of a double trailing dot. |
| Configuration and revocation | An unauthorized DNS address leaves the entire previous server list intact. Revocation clears the holder’s fragments, cache and outstanding lookup. Host tests separately check continued service for another holder and retirement of a UDP binding when its address changes. |
| Compatibility | Four additional boots per architecture exercise the static terminal, TCP over IPv4, dual-stack UDP, and ARP, NDP, ICMPv4 and ICMPv6. The existing profile verifiers replay their own captures and traces. The registry retains 48 kernel selectors. |
| Languages and SDK | English and French shell dialogue, lease inspection, errors and manual. A standalone Rust/C11/C++ source kit was compiled and linked for both targets. |

The 49 host tests per architecture comprise 11 DHCP/DNS, 8 configuration/routing, 9 UDP, 14 TCP and 7 IP tests. They exercise the guest modules with a controlled clock and IPC for failure cases. Both native Darwin ARM64 and Darwin x86_64 under Rosetta executed the suite. An independent offline decoder and `tcpdump` read both DHCP/DNS captures. The decoder correlates transactions and responses, verifies checksums and compares the data with the shell results.

## Automatic profile measurements

| Measurement per run | Q35 x86_64 | ArmVirt AArch64 |
|---|---:|---:|
| Shell commands | 47 | 47 |
| Frames guest → peer / peer → guest | 41 / 28 | 41 / 28 |
| Application IPC requests processed | 98 | 98 |
| Transport and service state, bytes | 18680 | 18680 |
| Available Ethernet credits on close | 8 | 8 |
| Storage witness reads / writes | 0 / 0 | 513 / 0 |
| DMA slots retained in quarantine | 0 | 8 |
| DNS at the peer, min / median / max (µs) | 26 / 44.5 / 102 | 20 / 40 / 69 |

The size covers the transport session, configuration hub and DHCP/DNS service structures. IPC counts cover the complete two-application dialogue. The DNS times are measured across twelve pairs of frames recorded at the server and include its local processing. End-to-end application latency and production throughput remain unmeasured. [Per-actor counters, results and raw samples](resultats.json)

The Q35 SATA witness remained byte-identical with zero reads and zero writes. The trace shows bus mastering off and an empty VT-d root. The ArmVirt witness was read back identically. Its block counters include boot and the entire scenario. RX pages lacking complete return receipts remain quarantined under the existing contract. The archive includes the tables and corresponding receipts.

## Consistency checks

The SDK and the decoder each accepted an optional trailing dot. Together they could accept two. The SDK now rejects this input before transmission, and the second application checks it through C11. The NCFG interface read returns the address origin with the address and its generation. This avoids inferring the origin from the reader’s DNS rights or from a second lease read. DHCPv6 RELEASE confirmation also distinguishes global success from a reply carrying an association error. Local withdrawal still occurs as soon as the release has been sent.

The API history query used the list of general revisions to order all NovaOS editions. Network editions now have an explicit order. A DNS symbol lookup returns its laboratory edition and its qualification status on both targets.

## Reproduction and limits

From the repository root, replay the evidence without starting QEMU:

```sh
(cd novaOS/docs/validation/dhcp-dns && shasum -a 256 -c SHA256SUMS)
env PYTHONDONTWRITEBYTECODE=1 python3 novaOS/tests/ethernet_v1/preuves_auto.py --sources --tcpdump
env PYTHONDONTWRITEBYTECODE=1 make -C novaOS abi-check
env PYTHONDONTWRITEBYTECODE=1 python3 novaOS/scripts/inventaire_externe/auto_natif.py verify
```

A fresh run uses the qualified Ethernet bench, its Q35 and ArmVirt fixtures, Rust/Clang toolchains and a new directory in OS-build. The launcher holds the shared qualification lock for each guest. Store the new evidence in the same private directory before comparing it with the release.

```sh
campaign=$(mktemp -d ../OS-build/dhcp-dns.XXXXXXXX)
env PYTHONDONTWRITEBYTECODE=1 python3 novaOS/tests/ethernet_v1/reproduire_auto.py "$campaign/run"
env PYTHONDONTWRITEBYTECODE=1 python3 novaOS/tests/ethernet_v1/preuves_auto.py --campagne "$campaign/run" --preuves "$campaign/evidence" --sources --tcpdump
```

Random transaction IDs, timestamps and scheduler counters vary between runs. Retain the necessary evidence, verify it by replay, then remove the campaign directory in accordance with repository instructions. [Capture and trace archive](preuves.tar.gz) · [SDK source kit](sdk-source.tar.gz) · [SHA-256 digests](SHA256SUMS)

The qualified profile includes one interface, two applications and explicitly admitted servers. Lab delegations constrain addresses, prefixes and routes. The delegated prefix is available for inspection. Downstream routing, DHCP relays, persistent leases across reboot, selection among competing DHCP servers and real-LAN interoperability remain unqualified. The resolver returns the first address of the requested type. DNS is in cleartext and reports a specific error for a truncated response. Production operation, TCP fallback for DNS, DNSSEC and encrypted DNS remain open. A8 remains closed.
