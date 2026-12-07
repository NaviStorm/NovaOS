# Q35 Ethernet and limits of the hardware evidence

[Français](ethernet.fr.md) · [Report](README.en.md) · [Captures and checks](ethernet.zip) · [Measurements](mesures-reseau.json) · [Replay](reproduire.md)

**All 13 scenarios** in the [campaign](../../../tests/vtd_natif/lot_ethernet.py) with `--double` passed the [mandatory verifier](../../../tests/vtd_natif/verifier_bar.py) with `--exiger-reseau`, including expected denials. Q35 emulates the 82574L. An independent peer connects over a private AF_UNIX socket under macOS confinement, without TAP, bridge or external network access. The active ELF matches the VC run, SHA-256 `3bad78d35034a2883042a65f02fcc1777567040ffd028d48bb8a931c41d9240f`. The USB image remains passive. The network stack is unchanged.

## Traffic

`ethernet.pcap` records both directions before loss injection. `livraison.pcap` records frames actually delivered from NovaOS to the peer. Replay checks bytes and sequences. The 930 historical reference frames were verified separately. The new short run also contains 930 frames, with a different delivery digest.

| Measurement | suite | prolonge |
|---|---:|---:|
| Total before drops | 930 | 2,129 |
| Sent / delivered to peer | 611 / 608 | 1,487 / 1,483 |
| Towards NovaOS | 319 | 642 |
| Dropped TX positions, one-based | 7, 8, 25 | 7, 8, 30, 38 |
| Peer interval in ms | 142,182 | 157,470 |
| Silence before tuple reuse in ms | 124,020 | 124,023 |
| Ethernet IRQ remaps | 1,151 | 2,321 |

For TCP over IPv4, frame 25 was recovered at 162 after 2,440,854 µs and frame 30 at 223 after 2,849,578 µs. For IPv6, frame 38 was recovered at 224 after 2,660,204 µs. Workloads cover DHCPv4/v6 renewal, RA/SLAAC, route withdrawal, UDP, concurrent TCP sessions, saturation of the two half-open connection quota and recovery. Other flows progress during loss. The [model](hotes-bar.json) covers duplicates. None occurred in transit during the extended run. Compared with the [VC archive](../v025-pcie-vc/ethernet.zip), the extended load produced 14 fewer TCP6 window updates and one fewer non-TCP6 transmission. RX counts match. The captures quantify this difference without establishing a timing cause.

## Isolation and teardown

| Scenarios | Observations |
|---|---|
| suite, prolonge, icmp, udp4, msix | After DMA and IRQ teardown, eight pages per case return to the CPU. An independent check verifies markers and zeroes elsewhere. MSI-X ends at 4004h with five masked entries and zero PBA after four remaps. Replay covers the [earlier defect and mutations](../v025-bar-inactives/retrait-msix.md). |
| multiicmp | Four frames, domains 1 and 3, two leases and two returns. |
| multifaute, dmafaute | DMA fault from RID 0038, reason 6. Quarantine without reuse. |
| irqinattendue, piloteperdu | Unexpected interrupt or driver loss. Masking, invalidations and quarantine without reuse. |
| sata, nvme, xhci | Activity or missing ownership blocks transmission. Protected PCI commands remain unchanged. |

The internal witness remained identical with no reads, writes or FLUSH in the instrumented active intervals. The separate disposable data volume made progress with 272 reads in multiicmp and 4 in multifaute, without writes or FLUSH.

The [actor probe](acteurs.json) uses historical bench kernel `48f4367c` and checks driver ELF identity against the candidate. Ring 3 models produced six successes and eight expected denials. The simulated ALX/TGP path ends in quarantine because revocation is unproven. The 14 driver tests on each host ISA include modeled traffic for all three profiles. They grant no hardware rights. BAR and PHY ownership, continuous custody, idle rings, IRQ purge and DMA drain still require evidence on ALX B0 and Intel TGP. **Physical network gate A8 remains closed.**
