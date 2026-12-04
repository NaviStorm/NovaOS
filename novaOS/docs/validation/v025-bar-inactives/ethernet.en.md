# Active Q35 Ethernet and ALX / Intel handoff

[Français](ethernet.fr.md) · [Report](README.en.md) · [Replay](reproduire.md) · [Captures and checks](ethernet.zip) · [Mesures / Measurements](mesures-reseau.json)

## Decision

All 13 scenarios of `lot_ethernet.py --double` passed on the emulated 82574L. The positive `--exiger-reseau` check requires both current loads and independently replays the 930 [reference frames](../v025-geometrie-ecam/ethernet.zip). A refusal scenario passes only with the expected containment. The passive USB image never enables this test profile.

The loaded kernel digest for all 13 runs was `3bad78d35034a2883042a65f02fcc1777567040ffd028d48bb8a931c41d9240f`. Both traffic loads used virtual media with digest `d13c66f50c43c2666a366920d06e0bd7f02da2e6211c9a1315cd8e2fec8ea48d`. Each `controle.json` identifies the image, both storage observations, table checks and peer. The lab retained macOS confinement and private AF_UNIX transport without TAP, bridging or external IP access. A single inactive 5M copy served all 13 boots under the shared lock. The chain in `ovmf.json` covers PK, KEK, db, dbx and approved OVMF exceptions. The lab removed the copy, checked the originals again and released the lock.

The [MSI-X failure and correction](retrait-msix.md) are preserved separately. This table covers only the final campaign.

## Fresh capture measurements

`ethernet.pcap` records both directions before deliberate losses. Both loads include `livraison.pcap` for outgoing frames actually delivered to the peer. TX indices start at 1. The [reader](../../../tests/vtd_natif/verifier_bar.py) cross-checks bytes, order and logs. The [negative check](../../../tests/vtd_natif/verifier_attribution.py) rejected all 319 individually altered responses and a substitution across both witnesses.

| Measure | suite | prolonge |
|---|---:|---:|
| Both directions before drops | 930 | 2,142 |
| NovaOS sent / delivered | 611 / 608 | 1,500 / 1,496 |
| Peer to NovaOS | 319 | 642 |
| Dropped TX | 7, 8, 25 | 7, 8, 30, 38 |
| First to last peer frame, ms | 142,232 | 157,297 |
| TCP recovery IPv4 / IPv6, peer clock, ms | 2,449 / — | 2,879 / 2,685 |
| Delay before tuple reuse, ms | 124,024 | 124,022 |
| Ethernet IRQ remaps | 1,111 | 2,355 |

PCAP TCP retries, dropped → delivered rank and delay. 25 → 162 (2,448,756 µs), 30 → 227 (2,879,359 µs), 38 → 228 (2,685,214 µs). Other drops exercise DHCP renewal. Durations include imposed waits and exclude expiry after the last packet. No physical throughput measurement.

In each load the driver, Ethernet service, network client and two SDK applications had five distinct Ring 3 PIDs and five successful exits. Coverage includes UDP, resolution, leases and expiry. Extended load checked T2 recovery on authorised servers, RA/SLAAC, off-prefix traffic and route withdrawal. It completed 600 TCP rounds (96 IPv4 followed by 240, 72, 64 and 128 IPv6). The four IPv6 streams returned 5,543, 1,865, 1,256 and 2,818 bytes respectively. Another stream progressed during loss. The quota of two denied the third SYN, then admitted a new attempt after release. No in-flight duplicate was observed in this execution.

Comparison with the [previous load](../v025-vsec-vtd/ethernet.zip), before → after. rx 642 → 642, tx_hors_tcp6 221 → 223, tx_tcp6_ack 508 → 508, tx_tcp6_controle 10 → 10, tx_tcp6_donnees 506 → 506, tx_tcp6_fenetre 241 → 253. Window increases are counted on pure ACKs with matching sequence and acknowledgement. Their timing cause is unknown.

## Withdrawal and faults

| Case | Verified observation |
|---|---|
| suite, prolonge | Credit return, close, invalidations, context and IRQ route removed, zero FSTS. QMP checked eight pages reassigned to the CPU with distinct marks and the remainder zero. |
| icmp, udp4, msix | One exchange and eight pages returned in each case. |
| multi-icmp | Two incarnations, domains 1 then 3, two exchanges and two returns of eight pages. The block domain continued through Ethernet withdrawal. |
| multi-faute, dmafaute | RID 0038 fault, reason 6, at IOVA 10000h and 5000h respectively. Quarantine without reuse. Independent block witness still usable in the first case. |
| irqinattendue, piloteperdu | Out-of-session interrupt without notification or driver loss after an exchange. Masking, invalidation and quarantine without reuse. |
| sata, nvme, xhci | Refusal on inherited activity or missing handoff. No frames or changes to protected PCI commands. |

The 13 cases total 3,084 frames before drops. The internal witness retained its digest and zero read, write and flush counts in the observed intervals. The separate disposable read-only data disk saw 273 reads in multi-icmp and 5 in multi-faute, without writes or additional flushes. Boot drive counts stayed constant across both intervals. No inference about physical firmware.

## Physical evidence producers

Two equal reads could straddle withdrawal followed by restoration of the same values. The [private producer](../../../user/ethernet-pci/producteur.rs) requires a manager sequence under an exclusive lease covering BAR title, PHY, pages, domain and route. Every mutation marks it odd then advances it without reuse within the incarnation. Missing tracking, exhaustion or an ongoing mutation must deny evidence. The collector requires the same nonzero even value before and after observations, including across the combined idle and remapped MSI transition checks. A transition that changes nothing is insufficient. The default implementation denies evidence.

[Permanent host tests](../../../tests/ethernet_pci/validation.rs) exercise refusals. Both Darwin architectures passed 86 network tests each (57 service, 14 driver, 15 TCP). The original 19 Python tests and five further teardown checks passed in final replay. The [Ring 3 probe](acteurs.json) uses the historical probe kernel and both current drivers on models (6 successes, 8 refusals). A fixed sequence in the exclusive actor model provides no physical monitoring. ALX B0 and I219 TGP still need physical resource ownership, tracking of all mutations and evidence of PHY state, idle rings, IRQ remapping, domain invalidation and return of resources. No additional rights or physical tests. Physical network A8 remains closed.
