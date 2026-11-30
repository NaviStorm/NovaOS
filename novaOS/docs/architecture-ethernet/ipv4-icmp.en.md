# Native IPv4/ICMP over Ethernet v1 · v0.25.0

**Q35 x86_64 and ArmVirt AArch64 each completed two Echo exchanges.** NovaOS sends a request, answers an independent peer challenge while waiting, then matches the returning reply to its own request. Both grouped PUT/TAKE and negotiated DATA work. The nine recorded boots also cover revocation, the historical filter and a NovaFS transaction on NVMe. [French report](ipv4-icmp.md) · [Measurements](../validation/ipv4-icmp/resultats.json) · [Captures and traces](../validation/ipv4-icmp/preuves.tar.gz)

## Profile contract

| | NovaOS | Peer |
|---|---|---|
| IPv4 | `192.0.2.1` | `192.0.2.2` |
| Ethernet | `52:54:00:12:34:56` | `02:4e:56:00:00:01` |

The `ipv4-icmp-lab` Cargo feature selects EtherType `0x0800` and the unicast peer above. The harness connects the NIC to an inherited UNIX socket. The historical Ethernet profile retains `0x88b5`. The existing user-space VirtIO-net driver and Ethernet v1 service handle hardware access and credits. The IP actor receives only Ethernet client IPC capabilities. The TX mediator revalidates the profile on the copy destined for the device. [Codec](../../user/ethernet/ipv4.rs) · [Echo session](../../user/ethernet/echo_state.rs) · [User-space actor](../../user/ethernet/echo.rs)

The codec checks both MAC and IP addresses, version 4, IHL 5, total length, positive TTL, protocol 1 and both checksums. Outgoing packets use TTL 64. It admits only Echo Request and Echo Reply with code 0. Options, the reserved fragmentation bit, MF and nonzero fragment offsets cause rejection. DF is optional. The IP MTU is 1,500 bytes. Short frames use only the zero padding needed to reach 60 Ethernet bytes excluding FCS.

The profile tracks one local request at a time and can answer the peer while waiting. The identifier, sequence and entire payload must match. The actor acknowledges completed TX tickets, returns each RX descriptor and closes the session. Following hardware revocation it preserves the uncertain TX outcome and checks both RX and TX refusals. Static identities describe the private lab link. They provide no cryptographic authentication. The `network.icmp-echo` operation is experimental. Public sockets, neighbour discovery, IPv6, UDP and TCP remain outside this delivery. [Native register](../api-publiques/registre.csv)

## Results on 30 November 2026

| Guest | Transport | Peer challenge payload | Observed peer round trip | IP / Ethernet / driver calls | Pages at open / publication |
|---|---|---:|---:|---:|---:|
| Q35 x86_64 | PUT/TAKE | 47 bytes | 5.361 ms | 85 / 118 / 55 | 300 / 300 |
| ArmVirt AArch64 | PUT/TAKE | 47 bytes | 13.379 ms | 84 / 113 / 55 | 300 / 300 |
| Q35 x86_64 | DATA | 1,472 bytes | 11.143 ms | 117 / 226 / 136 | 298 / 298 |
| ArmVirt AArch64 | DATA | 1,472 bytes | 22.339 ms | 116 / 226 / 136 | 298 / 298 |

Each latency is one observation from injection of the challenge to capture of its reply. The payload sizes differ. Calls cover the entire scenario, including refusals. The breakdown lists SEND, RECEIVE, PUT, TAKE, feature discovery and other calls. The 4 KiB page counts measure the whole path against its pre-open frame baseline. The IP actor's loadable segments use 16,045 bytes on x86_64 and 16,288 on AArch64, mapping five pages each, excluding stack and IPC. [Per-actor measurements and ELF hashes](../validation/ipv4-icmp/resultats.json)

- **Wire and parser.** The peer compares outgoing frames byte for byte. A separate reader replays the PCAPs and recalculates checksums. Each nominal trace contains 2 guest-to-peer frames and 16 in the other direction. The driver filters 2 frames, the actor rejects 10 malformed or unauthorized datagrams and discards 2 unmatched replies. It answers 1 challenge and recognizes 1 reply. All 7 out-of-profile TX submissions are refused before the first transmission. Before closing, the Ethernet service records 8 free credits, 2 completed TX and 14 of 14 RX returned.
- **Revocation.** On both ISAs the harness revokes the lease immediately after the first publication. The peer sees a single transmission. Its outcome remains uncertain to the holder. Subsequent RX and TX fail. On single-NIC Q35, VT-d completion with cookie 3, an empty root and cleared BME allow 27 frames to be returned. Three controller pages remain resident. ARM returns 8 NIC frames and quarantines 14. Including 9 controller pages, 23 frames remain held. Storage stays readable.
- **Storage.** The separate Q35 witness disk records 0 reads and 0 writes and retains its SHA-256. On ArmVirt the P9 region read back from the virtual disk matches the witness. On dual-domain Q35, the authorized transaction on the disposable volume reaches generation 4. The leases overlap, all 32 NVMe operations complete, including 29 after NIC retirement, and an independent P9 reader verifies the content after F2. The historical dual-domain build incorporates the current accounting for resident ELF header pages. The harness patch affects memory accounting alone.
- **Regression.** Each historical guest filters 16 frames including 4 valid IPv4 Echo requests, and delivers all 16 expected `0x88b5` frames. All four host tests pass on native Darwin ARM64 and on x86_64 under Rosetta. They cover an independent wire vector, MTU boundaries, invalid fields with valid checksums, short output buffers, replay and closure.

Measurements apply to the qualified Ethernet harness's QEMU models. The archive identifies their versions and SHA-256 hashes. Single-NIC Q35 revocation during traffic and dual-domain NVMe continuity have separate traces. A8 remains closed. [Reproduction and verification](../validation/ipv4-icmp/README.md)
