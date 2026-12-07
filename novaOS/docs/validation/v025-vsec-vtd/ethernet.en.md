# Active Q35 Ethernet and ALX / Intel handoff

[Français](ethernet.fr.md) · [Report](README.en.md) · [Replay](reproduire.md) · [Captures and checks](ethernet.zip) · [Mesures / Measurements](mesures-reseau.json)

## Decision

All 13 scenarios of `lot_ethernet.py --double` passed on the emulated 82574L. The positive `--exiger-reseau` check requires both current loads and independently replays the 930 [reference frames](../v025-geometrie-ecam/ethernet.zip). A refusal scenario passes only with the expected containment. The passive USB image never enables this test profile.

The loaded kernel digest for all 13 runs was `25e7aed62e3ee4c428cbc2455b345f81f113714e563ed4abe63f954140d00597`. Both traffic loads used virtual media with digest `937e70e1ca54fe5d1d145f50b50b2c5746522909f0c508a3e5d825494dab5568`. Each `controle.json` identifies the image, both storage observations, table checks and peer. The lab retained macOS confinement and private AF_UNIX transport without TAP, bridging or external IP access. A single inactive 5M copy served all 13 boots under the shared lock. The chain in `ovmf.json` covers PK, KEK, db, dbx and approved OVMF exceptions. The lab removed the copy, checked the originals again and released the lock.

## Fresh capture measurements

`ethernet.pcap` records both directions before deliberate losses. Both loads include `livraison.pcap` for outgoing frames actually delivered to the peer. TX indices start at 1. The [reader](../../../tests/vtd_natif/verifier_bar.py) cross-checks bytes, order and logs. The [negative check](../../../tests/vtd_natif/verifier_attribution.py) rejected all 319 individually altered responses and a substitution across both witnesses.

| Measure | suite | prolonge |
|---|---:|---:|
| Both directions before drops | 930 | 2,128 |
| NovaOS sent / delivered | 611 / 608 | 1,486 / 1,482 |
| Peer to NovaOS | 319 | 642 |
| Dropped TX | 7, 8, 25 | 7, 8, 30, 38 |
| First to last peer frame, ms | 142,317 | 157,535 |
| TCP recovery IPv4 / IPv6, peer clock, ms | 2,425 / inapplicable | 2,851 / 2,658 |
| Delay before tuple reuse, ms | 124,000 | 124,015 |
| Ethernet IRQ remaps | 1,153 | 2,339 |

On the capture clock TX 25 reappeared at position 160 after 2,425,321 µs. Under extended load TX 30 and 38 returned at positions 219 and 220 after 2,852,131 and 2,659,169 µs. The other two losses exercised DHCPv4/v6 renewal. The durations include deliberate waits and exclude final expiry after the last packet. Physical throughput remains unmeasured.

In each load the driver, Ethernet service, network client and two SDK applications had five distinct Ring 3 PIDs and five successful exits. Coverage includes UDP, resolution, leases and expiry. Extended load checked T2 recovery on authorised servers, RA/SLAAC, off-prefix traffic and route withdrawal. It completed 600 TCP rounds (96 IPv4 followed by 240, 72, 64 and 128 IPv6). The four IPv6 streams returned 5,543, 1,754, 1,425 and 3,442 bytes respectively. Another stream progressed during loss. The quota of two denied the third SYN, then admitted a new attempt after release. No in-flight duplicate was observed in this execution.

The [previous extended capture](../v025-sriov-vtd/ethernet.zip) held 2,141 frames. All 13 fewer frames are accounted for by 241 empty TCPv6 ACKs increasing the advertised window at the same sequence and acknowledgement, down from 254. Other counts match (506 TCPv6 data, 508 other pure ACKs, 10 controls, 221 other TX, 642 RX). Seeds and payloads can vary. These counts cannot determine the timing cause.

## Withdrawal and faults

| Case | Verified observation |
|---|---|
| suite, prolonge | Credit return, close, invalidations, context and IRQ route removed, zero FSTS. QMP checked eight pages reassigned to the CPU with distinct marks and the remainder zero. |
| icmp, udp4, msix | One exchange and eight pages returned in each case. |
| multi-icmp | Two incarnations, domains 1 then 3, two exchanges and two returns of eight pages. The block domain continued through Ethernet withdrawal. |
| multi-faute, dmafaute | RID 0038 fault, reason 6, at IOVA 10000h and 5000h respectively. Quarantine without reuse. Independent block witness still usable in the first case. |
| irqinattendue, piloteperdu | Out-of-session interrupt without notification or driver loss after an exchange. Masking, invalidation and quarantine without reuse. |
| sata, nvme, xhci | Refusal on inherited activity or missing handoff. No frames or changes to protected PCI commands. |

Across the 13 cases there were 3,070 frames before drops. The internal witness retained its digest and zero read, write and FLUSH counters during the observed intervals. The disposable read-only data disk recorded 270 reads in multi-icmp and 4 in multi-faute, no writes and no extra FLUSH. Boot disk counters stayed unchanged across both intervals. Physical firmware behaviour remains outside these observations.

## Physical evidence producers

Two equal reads could straddle withdrawal followed by restoration of the same values. The [private producer](../../../user/ethernet-pci/producteur.rs) requires a manager sequence under an exclusive lease covering BAR title, PHY, pages, domain and route. Every mutation marks it odd then advances it without reuse within the incarnation. Missing tracking, exhaustion or an ongoing mutation must deny evidence. The collector requires the same nonzero even value before and after observations, including across the combined idle and remapped MSI transition checks. A transition that changes nothing is insufficient. The default implementation denies evidence.

[Permanent host tests](../../../tests/ethernet_pci/validation.rs) exercise refusals. Both Darwin architectures passed 86 network tests each (57 service, 14 driver, 15 TCP). All 19 Python tests passed. The [Ring 3 probe](acteurs.json) uses the historical probe kernel and both current drivers on models (6 successes, 8 refusals). A fixed sequence in the exclusive actor model provides no physical monitoring. ALX B0 and I219 TGP still need physical resource ownership, tracking of all mutations and evidence of PHY state, idle rings, IRQ remapping, domain invalidation and return of resources. No additional rights or physical tests. Physical network A8 remains closed.
