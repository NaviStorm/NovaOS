# Userspace IPv4 and IPv6 network stack · v0.25.0

On Q35 x86_64 and ArmVirt AArch64, NovaOS resolves two IPv4 neighbours with ARP and two IPv6 neighbours with NDP, then exchanges Echo traffic in both directions. The independent peer uses two MAC addresses and changes their assignment between architectures. The guest learns each binding on the wire. A second request to each destination uses the cache. [Français](socle-reseau.md) · [Captures and reproduction](../validation/socle-reseau/README.md)

## Interface and authority

The `net-stack-lab` profile configures `192.0.2.1/29` and `2001:db8:1::1/125` on port `52:54:00:12:34:56`. The two permitted remote MAC addresses are `02:4e:56:00:00:01` and `02:4e:56:00:00:02`. The test destinations end in 2 and 3. Each interface configuration takes a local address and prefix per family and a unicast MAC allowlist. The compiled port and mediator policy bounds the lab authority. The independent peer uses an inherited UNIX socket with `-nic none`. [Configuration and wire formats](../../user/ethernet/net_wire.rs) · [Peer](../../tests/ethernet_v1/pair_socle.py)

The stack and neighbour cache run in the user actor. Ethernet v1 retains its TX/RX rights and eight credits. The VirtIO-net driver retains its lease. The port accepts Ethernet broadcast for ARP and an RX subscription to the local IPv6 solicited-node group. The mediator checks the outgoing frames again on the copy destined for the device. The static ICMP and historical Ethernet profiles retain their own filters. [Ethernet port](../../user/ethernet/service.rs) · [TX admission](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/hardware/block/net_trames/v1.rs)

## Actor contract

| Operation | Results and lifetime |
|---|---|
| `Stack::open(interface, neighbours, requests)` | Checks the interface, initializes two caller-owned slices and opens a session. Empty slices are rejected. |
| `resolve(address, now, output)` | Returns a cached MAC and its expiry or emits an ARP/NS probe. A pending resolution returns `Waiting`. Exhaustion returns `Full`. Calling again after expiry can emit a new probe. |
| `request(address, id, seq, data, now, output)` | Resolves the neighbour if necessary. Call again after `Resolved` to emit Echo. The payload is borrowed. Several requests may be outstanding. An in-flight duplicate waits. |
| `receive(frame, now, output)` | Validates the frame before updating the cache. Returns a resolved address, a response to send, a matching address/ID/sequence, or a rejection. Matching also checks the MAC and the entire payload. |
| `close()` | Clears neighbour and correlation state and rejects further RX/TX. Ethernet closure and lease withdrawal follow their existing contracts. |

Pending resolutions expire after 5 seconds, confirmed bindings after 60 seconds and Echo requests within 5 seconds. The guest uses the existing UTC clock at one-second resolution. An observed backward jump clears both tables. Expiry depends on clock progress. Callers can retry after expiry. The qualified cache states are empty, pending and confirmed. Full neighbour unreachability detection (NUD) remains outside this qualification. Advertisements must answer pending queries. The stack rejects unsolicited or contradictory advertisements and replayed replies. An admitted inbound request can get a direct reply without populating the cache. The profile relies on link confinement and its MAC allowlist. ARP and NDP do not cryptographically authenticate neighbours. [Session state](../../user/ethernet/net_stack.rs)

The unicast IPv4 header is checked before protocol dispatch. The profile delivers ICMP Echo with a fixed IPv4 header, nonzero TTL, consistent lengths, valid IPv4/ICMP checksums and no fragments. IPv6 requires the fixed header, exact payload length and ICMPv6 pseudo-header checksum. NS and NA require Hop Limit 255. The code, target, L2/L3 destinations, link-layer address option and flags are checked. IPv6 extensions, DAD, router advertisements and transport protocols fall outside this profile. Both families use a 1,500-byte IP MTU. [IPv4](https://www.rfc-editor.org/rfc/rfc791.html) · [ARP](https://www.rfc-editor.org/rfc/rfc826.html) · [IPv6](https://www.rfc-editor.org/rfc/rfc8200.html) · [ICMPv6](https://www.rfc-editor.org/rfc/rfc4443.html) · [NDP](https://www.rfc-editor.org/rfc/rfc4861.html)

## Measurements and containment

| Guest | Transport | Bytes per challenge | Peer round trip, 4 samples | IP / Ethernet / driver calls | 4 KiB pages at open / publication |
|---|---|---:|---:|---:|---:|
| Q35 | Grouped PUT/TAKE | 47 | 0.957–1.349 ms | 297 / 503 / 324 | 303 / 303 |
| ArmVirt | Grouped PUT/TAKE | 47 | 1.727–1.929 ms | 297 / 503 / 320 | 304 / 304 |
| Q35 | DATA | 1,452 | 4.751–4.935 ms | 406 / 890 / 594 | 301 / 301 |
| ArmVirt | DATA | 1,452 | 7.560–7.722 ms | 409 / 890 / 598 | 301 / 302 |

The counts include rejections and closure. Each row contains four measurements from the peer injecting a challenge until it receives the reply. The two transports used different payload sizes. Cache storage occupies 1,024 bytes for 32 entries, nine correlation entries occupy 504 bytes and the session state occupies 96 bytes. Table capacities follow from the slices supplied at open. Borrowed payloads, execution stacks and frame buffers are additional to these 1,624 bytes. The user actor’s ELF segments total 24,357 bytes on Q35 and 28,472 on ArmVirt, mapping seven and eight pages respectively. The page columns measure the whole path relative to the pre-open baseline. [Detailed measurements and hashes](../validation/socle-reseau/resultats.json)

- **Nominal operation.** For each architecture and transport the guest emits 20 frames and receives 32 from the peer. Two are filtered at L2, six malformed packets are rejected and four unsolicited or conflicting advertisements are discarded. Eight Echo replies match guest requests and four peer challenges receive replies. All 30 RX descriptors delivered to the client are returned and all eight credits are available at close.
- **Revocation.** The lab revokes the lease when the first Echo is published, after ARP resolution. The peer observes the probe and the Echo. Further RX/TX operations are denied. Q35 returns 27 frames following VT-d completion with cookie 3. Three permanent controller pages remain. ArmVirt returns eight NIC frames and quarantines 14, retaining 23 including controller pages. The P9 volume remains readable.
- **Storage.** The simple Q35 SATA witness retains its digest with zero reads and zero writes. On ArmVirt the P9 region read back matches the reference. In the dual-domain Q35 run the leases overlap and all 32 NVMe commands complete, including 25 after NIC removal. An independent P9 reader confirms generation 4 after F2 on the disposable working volume.
- **Regression.** Both architectures pass all three historical IPv4 profiles and the historical Ethernet filter. The latter receives valid ARP, IPv4 and IPv6 traffic among 16 rejected frames and delivers its 16 approved `0x88b5` frames. Seven stack tests and four historical ICMP tests pass on native Darwin ARM64 and x86_64 under Rosetta.

**Limits.** The guest harness drives a finite sequence. The session engine accepts other admitted addresses and host tests exercise hosts 4, 5 and 6. The contract is internal to the user actor. Application sockets, routing and dynamic configuration remain on the roadmap. Physical gate A8 remains closed. [Native register](../api-publiques/registre.csv)

The subsequent IPv4/IPv6 datagram socket qualification is documented in the [UDP v1 contract](udp-natif.en.md).
