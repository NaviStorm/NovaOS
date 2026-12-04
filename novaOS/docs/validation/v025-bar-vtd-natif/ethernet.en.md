# Active Ethernet on Q35 · 4 December 2026

[Français](ethernet.fr.md) · [Passive candidate](README.en.md) · [Replay](reproduire.md) · [Captures and logs](ethernet.zip) · [Digests](SHA256SUMS)

**All 13 boots met their scenario criteria.** The bench recorded 3,100 frames across both directions, including 3,088 in the two stream cases. Seven boots ended with kernel success, including the fault contained within one domain. Six ended with the required refusal. Mandatory replay with `--exiger-reseau` passed. The same check on the passive evidence alone failed with “Qualification Ethernet active du candidat manquante” (missing active Ethernet qualification).

The [earlier report](https://github.com/NaviStorm/NovaOS/blob/9db7a566ff6e68559ab3e8327963f3ee16e10a9e/novaOS/docs/validation/v025-bar-vtd-natif/README.en.md) records two automatic review denials. The MOE then explicitly authorized the emulated 82574L. Review allowed this confined run. No additional physical rights were granted. Physical network gate A8 remains closed.

## Scope and identity

The bench ran `lot_ethernet.py --double` from `9db7a566ff6e68559ab3e8327963f3ee16e10a9e` using the guest code from `a4a9094a6086d0369de7c32775207c762195e954`. QEMU 11.1.4, Q35 TCG x86_64, one vCPU, 384 MiB, VT-d and interrupt remapping, Rust 1.99.1, Limine 10.8.5. This supplement changes replay checks, evidence and documentation.

| Object | SHA-256 |
|---|---|
| Lab ELF with observer symbols | `9561731ba708e99e69c98c87f3a266890beb938107594f62667f9c5a2a3acd91` |
| Loaded ELF, identical across all 13 boots | `61a2abc5084314b05b7949c562f75255dcb0852bf847b173ff22d7dc6629f26f` |
| Virtual boot medium shared by both stream scenarios | `5b9f347391a8cbb1ba6e7f03138ad4d6952f2f6cf56f61da2edaa8f1a5ac77fc` |
| Preserved passive USB image, fully read back, 4,005,560,320 bytes | `dce5dc0ee6d942842de2b1609fdb1db7822fd22ac038eff879d1191deba56c17` |

The active profile is a separate laboratory binary. The only change to the passive manifest records the attached network evidence. Passive Q35, ArmVirt and display results were checked from archives. No new physical boot took place.

## Stream measurements

In each stream directory, `ethernet.pcap` observes both directions before loss. `livraison.pcap` contains only frames from NovaOS actually delivered to the peer after filtering. Other cases have no scheduled drops and compare the QEMU capture with the separate peer log in `controle.json`. TX indices start at 1. Replay checks order, bytes, digest of lengths and contents, descriptor completions and independently recomputed responses. It never subtracts timestamps across clock domains.

| Measure | [Archived reference](../v025-geometrie-ecam/ethernet.zip) | Fresh `suite` | Fresh `prolonge` |
|---|---:|---:|---:|
| Both directions | 930 | 930 | 2,158 |
| NovaOS sent / delivered | 611 / 608 | 611 / 608 | 1,516 / 1,512 |
| To NovaOS | 319 | 319 | 642 |
| Dropped TX indices | 7, 8, 25 | 7, 8, 25 | 7, 8, 30, 38 |
| First to last frame, peer monotonic clock (ms) | 142,270 | 142,338 | 157,461 |
| Peer TCP retry delay, IPv4 / IPv6 (ms) | 2,439 / n.a. | 2,444 / n.a. | 2,860 / 2,657 |
| Delay before tuple reuse (ms) | 124,031 | 124,009 | 124,005 |

Historical bytes were replayed separately. The fresh run reproduced the exchanges with its own identifiers. On the QEMU clock, the exact retry of TX 25 reached the peer at TX 161 after 2,443,963 µs. In the extended run, TX 30 and 38 reappeared at TX 241 and 242 after 2,860,164 and 2,658,384 µs respectively. The other two drops in each run were DHCPv4 and DHCPv6 renewals.

* The driver, Ethernet service, network client and two SDK applications had five distinct Ring 3 PIDs and five successful exits in each scenario. The guest exercised UDP, local name resolution, renewal, T2 rebinding and denial after expiry. The extended run checked rebinding to the authorized alternate servers `192.0.2.5` and `fe80::5`, the SLAAC probe, a consistent second advertisement, off-prefix traffic and route withdrawal.
* The extended run completed 96 IPv4 and 504 IPv6 TCP rounds. The four inbound IPv6 streams returned 5,266, 1,592, 1,475 and 2,993 bytes of variable payload. The journal contains the test seed. Two connections progressed with independent deadlines. While both slots were occupied, the third SYN created no connection. A retry succeeded after release. The old tuple remained unavailable to the early probe. No duplicate pending a queued response occurred in this run. The host model exercises that case.
* The intervals cover two instrumented runs with deliberate drops and waits. They exclude the final wait for lease expiry after the last packet. Peak throughput and long-term availability remain unmeasured.

## Revocation and containment

| Cases | Observed evidence |
|---|---|
| `suite`, `prolonge` | 1,135 and 2,378 remaps of the Ethernet route respectively. TX/RX credits returned, port closed, invalidations completed, context and IRQ route removed, FSTS clear. QMP verified eight pages reassigned to the CPU with distinct markers and zeroed remainders |
| `icmp`, `udp4`, `msix` | One round trip and eight pages reused after withdrawal in each case |
| `multi-icmp` | Two incarnations, domains 1 then 3, two ICMP exchanges and two returns of eight pages. The block domain kept its route and continued reading during independent revocation |
| `multi-faute` | DMA fault from RID 0038 at IOVA 0x10000, reason 6. NIC domain quarantined, no reuse. The block witness continued. Terminal success here confirms containment |
| `dmafaute` | Corroborated VT-d fault at IOVA 0x5000 with the same RID and reason. No traffic, route withdrawn, no reuse |
| `irqinattendue`, `piloteperdu` | Out-of-session interrupt with no notification, or driver loss after one exchange. Masking, interrupt invalidation, quarantine and no release |
| `sata`, `nvme`, `xhci` | Refused active inherited AHCI or missing ownership transfer. No packet or change to the checked PCI commands and protected state |

Across all 13 measured intervals the internal witness remained identical with zero observed reads, writes or flushes. In the two multi-domain cases the disposable read-only data disk recorded 271 and 4 reads respectively, zero writes and no additional flushes. Boot medium counters stayed stable in those cases. Physical firmware I/O remains unmeasured.

The bench held the shared lock. Each launch enforced macOS restrictions on IP sockets and physical disk devices. QEMU inherited a private AF_UNIX Ethernet link. No TAP, bridge or Internet access. One inactive 5M copy served all 13 boots. `ovmf.json` links the successive digests, PK, KEK, db and dbx checks before and after every boot, the two allowed initializations (`certdb=04000000`, `VendorKeysNv=01`), final removal and lock release. The originals remain intact.

## Replay and limits

The [additional checks](../../../tests/vtd_natif/verifier_double.py) cover every profile. All 319 individual response mutations in the fresh short run and one coordinated substitution across both witnesses were rejected. All 19 Python tests passed, including delivery, confinement and separate holder checks. On native Darwin ARM64 and x86_64 under Rosetta, 57 service, 14 driver and 15 TCP tests passed per architecture. Replaying the 930 frames in both filter directions and the three in-memory seeds matched the [host results](hotes-bar.json). The 48 ABI selectors remain unchanged. The internal banner still identifies the v0.20.0 source version. The v0.25.0 work item leaves official versions unchanged.

A single peer plays several roles on the closed segment. Real router authentication and general duplicate address detection on a LAN remain outside this evidence. ALX B0 and Intel TGP still have host model coverage only. Physical BAR attribution, VT-d admission and resource handoff need separate evidence. Keep this branch out of `main` pending MOE approval and passive validation on both PCs.
