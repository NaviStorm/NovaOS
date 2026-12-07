# Ethernet · 13 Q35 scenarios and ALX B0 / Intel TGP models

[Français](ethernet.fr.md) · [Report](README.en.md) · [Captures and checks](ethernet.zip) · [Measurements](mesures-reseau.json) · [Replay](reproduire.md)

The [active campaign](../../../tests/vtd_natif/lot_ethernet.py) ran with `--double`. The [verifier](../../../tests/vtd_natif/verifier_bar.py) returned **Qualification Ethernet active Q35 vérifiée** with `--exiger-reseau`, including expected denials. The separate active ELF has SHA-256 `3bad78d35034a2883042a65f02fcc1777567040ffd028d48bb8a931c41d9240f`. The 82574L is emulated. The only peer uses a private AF_UNIX socket under macOS confinement with no TAP, bridge or external network. The passive image activates no driver.

## Traffic

For each load, `ethernet.pcap` records both directions before drops. `livraison.pcap` records guest transmissions actually delivered to the peer. Replay checks bytes, dropped TX ranks (one-based), sequences and retransmissions. The **930 historical frames** are verified separately and excluded from the 3,093 frames in the 13 new scenarios.

| Measurement | suite | prolonge |
|---|---:|---:|
| Frames before drops | 937 | 2,144 |
| Sent by guest / delivered | 618 / 615 | 1,502 / 1,498 |
| Towards guest | 319 | 642 |
| Dropped ranks | 7, 8, 25 | 7, 8, 30, 38 |
| Peer interval in ms | 142,258 | 157,379 |
| Wait before tuple reuse in ms | 124,001 | 124,014 |
| Ethernet IRQ remaps | 1,141 | 2,305 |

PCAP shows TCP recovery in IPv4 at 25 → 163 in 2,425,487 µs and 30 → 224 in 2,866,690 µs. IPv6 recovers at 38 → 223 in 2,668,686 µs. The initial drops concern DHCP renewals. The relevant profiles check progress of concurrent flows, RA/SLAAC, route withdrawal, UDP, TCP, a two-entry half-open quota and recovery. The five Ring 3 processes in each load, including two SDK applications, exit successfully. These timings describe the lab only. Duplicates in the [in-memory model](hotes-bar.json) are separate from the extended live load, which observed none in transit.

Relative to the [parent](../v025-bar-inactives/ethernet.zip), the seven extra frames in suite are two TCP4 and five TCP6 window increases at unchanged sequence/ACK pairs. In prolonge, TCP6 window increases went from 253 to 255. The classification is reproducible from PCAP. The timing cause remains unknown.

## Teardown and refusals

| Case | Check |
|---|---|
| suite, prolonge | Sessions and credits closed, translations and route removed, FSTS zero. Eight pages per case returned to CPU use with independent checks of markers and zero remainder. |
| icmp, udp4, msix | Two frames and eight pages returned per case. MSI-X had four remaps, final control 4004h, all five entries masked and empty PBA. The [previous fix](../v025-bar-inactives/retrait-msix.md) and mutations of its oracle were exercised again. |
| multi-icmp | Four frames, two incarnations, domains 1 and 3, two returns. Independent block witness remains usable. |
| multi-faute, dmafaute | RID 0038 DMA fault, reason 6, IOVAs 10000h and 5000h. Quarantine without reuse. Independent block progress in the first case. |
| irqinattendue, piloteperdu | Unexpected IRQ or driver loss after one exchange. Masking, invalidation and quarantine without reuse. |
| sata, nvme, xhci | Inherited active AHCI or missing handoff. Refusal before TX. Protected PCI commands unchanged. |

The internal witness retained its bytes and zero read, write and FLUSH counters during instrumented intervals. A separate disposable data disk saw 272 reads in multi-icmp and 5 in multi-faute, with no writes or flushes. Boot counters stayed constant during both intervals. No physical disk is covered by these observations.

## Lease continuity and limits

Previously the second half of a reply could be returned from a copy after comparing only the lease. Lost evidence between messages could go undetected. The [private producer](../../../user/ethernet-pci/producteur.rs) now consumes its tracking state on each step. The [model broker](../../../tests/ethernet_pci/courtier_invite.rs) samples handoff and route evidence again under the same nonzero even sequence, in order, before each reply and before engagement. Withdrawal requires a strictly later sequence, consistent quiescence across both replies and final validation. Unknown or positive outstanding loans, missing revocation, veto or lost guard imply quarantine. Even corroborated withdrawal leaves reuse decisions to the manager.

The [Q35 probe](acteurs.json) combines historical lab kernel base `48f4367c` with driver ELFs matched against the candidate. Six successes and eight expected denials exercised Ring 3 models. Sequences 2 and 4 represent two simulated exclusive intervals. The guest model requires quarantine at the end of ALX/TGP tracking because it lacks proven revocation. Hosts test the complete favourable tracking path. Each Darwin architecture passed 57 service, 14 driver and 15 TCP tests. All 24 Python oracle tests passed. No public contract changed.

Before seeking physical admission the project still needs continuous exclusive ownership without generation reuse, BAR and PHY titles, observation of every mutation, quiescent rings, IRQ drain, DMA invalidations and loan accounting. The 82574L evidence cannot qualify either PC. Physical network A8 remains closed.
