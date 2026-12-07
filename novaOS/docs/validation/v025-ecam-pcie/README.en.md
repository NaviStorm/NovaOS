# NovaOS v0.25.0 · ECAM, PCIe and PCI networking

[Français](README.md) · [Replay and build commands](reproduire.md) · [Technical sources](sources.md) · [Checksums](SHA256SUMS)

**Recommendation to engineering** — Submit the common image for four passive validations. Keep the branch separate and keep physical networking A8 closed. The code can read individually corroborated remapping units. No new VT-d register values have been measured on either PC.

## Common image and history

Source `60af5dbc240e71d27a2d8e49dcfebde817f85c98` follows the accepted fast-forward to `590cf1f995b1af25fe8664a7c5055890a8f94371`. Two builds of the loader and components produced byte-identical whole images. [qualification.json](qualification.json) identifies the PE, kernel and menu.

- Private project archive alongside OS, `OS-archives/v025-ecam-pcie/novaos-passif-4005560320-f84e5830.img`.
- Exactly 4,005,560,320 bytes. SHA-256 `f84e58302cce82ca904c395e2759bca4f9875d179020735b2a21cfd9a388d127`.
- The [physical register](../qualifications-demarrage.md) records STANDARD and QR on both machines for **aca72410**, with no R02, accepted Spleen rendering, zero active drivers and 0/2 MSI and 0/4 Dynabook units admitted. The new image awaits separate measurements.

## Why the machines stopped at different stages

**MSI.** The EFI Runtime check passed. In the accepted revision the only “chaine PCIe ambigue” return was in [lire_une](../../../boot/preparation-a8/ressources_natives.rs), former lines 401–403. Discovery maps the configuration page and follows Next[31:20] from +100h. Since `c2516cc627ba27321fd425f25b2cfc1d3397be32` it rejected any nonzero unaligned target or any target at or below the current offset. ReBAR sizing also assumed that the successor bounded the body. The constructed 100h → 280h → 180h → end case demonstrates a false refusal. The physical record cannot distinguish that case from a cycle or malformed link.

The walker now marks visited words within the architectural 4 KiB function space. It permits aligned, non-overlapping backward links, compares two passes, reserves known bodies, checks ReBAR against resource bounds and rejects cycles, overflow, contradictions, unbounded decoders and unstable reads. It skips serial number contents. Some opaque extensions remain uninterpreted. On failure record the BDF, last available chain word and offset. The last word locates the read but may precede the cause.

Bridges can forward or collapse requester identities. ACS state, DMA aliases, translation and effective interrupt sources constrain initiator rights. A CPU read of attributed configuration space programs neither a requester nor an MSI route. Missing or discrepant isolation hints now have a separate count. Bridge windows, CPU address aliases, conflicting decoders and resource discrepancies still veto access. Declared Ethernet DMAR coverage determines presentation priority while other units remain in scope.

**Dynabook.** The image-only PI fact failed the owner check introduced in `7b4e938c5bd325c8d770945629871ad1dca3f80a`. The observed half-open interval [C0000000,D0000000) fits enabled PCIEXBAR with a 256 MiB extent. PI type 3, attributes 8000000000000001 and capabilities C300000000026001 are consistent with a UC MMIO reservation. They cannot distinguish a competing user from a platform allocation. PI identifies an allocating caller and permits an absent device handle.

1. Before ExitBootServices, [nova_route_ecam](../../../boot/preparation-a8/ressources_mmio.h) requires one segment-zero root. Two RootBridgeIO.Pci.Read passes compare identity, class/revision, PCIEXBAR, MCHBAR, EP, DMI and CAP against EFI bridge facts. TOLUD must be stable and consistent. Private fact 17 retains unknown identity and adds route corroboration. A known Runtime image, unexpected protocol error or competing device blocks this path.
2. The [kernel](../../../kernel/src/memory/mmio_passif.rs) requires enabled geometry, one exact MCFG bus range, complete PI inventory and the same UC MMIO range in the final EFI map without a declared virtual alias. Exclusions cover the **entire 256 MiB**, including the last page, PCI and fixed resources, SPI/DMI, ACPI, HPET/APIC, RMRR and DRHD. SPI and BIOS mirrors remain protected. Unsupported translations veto access.
3. Only an admitted page receives a temporary BSP RO/NX/UC mapping. The kernel reads the live bridge again and requires separate evidence for MCHBAR, active decoders and each DRHD. It checks neighbours, DMAR scope and stability around VER, CAP, ECAP, GSTS, FSTS and applicable state reads. It follows no inherited DMA pointers. Uncertain withdrawal blocks further reads and terminal success.

Both EFI protocols may share an implementation. Corroboration combines hardware decoding, maps and exclusions under the STANDARD assumption of an accurate, stable handoff. Allocator identity and absence of SMM activity remain unverified. Fact 17 applies exclusively to ECAM. Neither the prior photographs nor DMAR encode the two live reads, the complete final map or current MCH and DRHD state.

## Admission and qualification

The [permanent rule](../../../AGENTS.md#niveaux-dadmission-des-pilotes) separates discovery, CPU attribution, passive reads, DMA isolation, IRQ attribution, exclusive handoff and delegated activation. Each needs its own evidence. This medium stops at level three. Active tests use a separate kernel.

| Replayed check | Result and scope |
|---|---|
| EFI and native path on Darwin ARM64 and x86_64 under Rosetta | C root route tests, backward links, collisions, boundaries and instability. [Synthetic traversal](../../../boot/preparation-a8/parcours_natif_tests.rs) reaches registers on two and four units. Owner alone, short MCFG, conflicting final map and collision at the end of the range fail. Positive maps and register values are injected. DMAR collection replay still denies activation for aliases. |
| Passive Q35 | 9/9 terminal successes, 1/2/4/6/8 CPUs, xAPIC and eight-way x2APIC, sparse IDs, fragmented and high memory, STANDARD and QR. Nine functions, one incomplete or inconsistent isolation hint, 780 verified withdrawals per boot, none uncertain. Expected DRHD refusal because the model lacks an independent decoder. |
| R02 | Historical fragmented control reproduces Occupied. Both corrected entries pass that split. The [Missing comparison](comparaison.json) forces high placement with instrumented Limine. After splitting, the old loader copies 180 of 181 entries and omits the range starting at 4 GiB. Both fixed variants copy 181/181. Ordinary high-memory runs also verify translation at 4 GiB. |
| Display and storage | [Screen](standard.png), [QR](qr.png), [traces](traces.zip). Zero mismatched pixels on nine final pages. Three optical reconstructions of 13 pages each. Host pagination tests. USB/SATA/NVMe counters unchanged from kernel entry to halt, zero bytes written, internal digests stable, passive network captures empty. Firmware reads precede entry. |
| ArmVirt and contracts | GICv2 preflight and complete 1/2/4/8 CPU rendezvous. ABI checked, 48 selectors. No new public contract. Host driver, service and SDK checks plus 14 Python oracle tests. No AArch64 physical Ethernet qualification. |
| Virtual firmware | Shared lock, preserved inactive originals, one copy per campaign and profile, PK/KEK/db/dbx checks around boots, copies removed. OEM Secure Boot admission remains untested. |

## Laboratory PCI port

[Twelve active profiles and captures](ethernet.zip). The 82574L suite records 89 exchanges, 178 frames and 196 remappings in a single driver incarnation. The Python peer replay is independent of Rust codecs and rejects each of 89 individually altered responses. Eight CPU reuse checks leave uncertain pages quarantined. MSI-X, multiple domains, driver loss, DMA fault, unexpected IRQ and SATA/NVMe/xHCI dependency cases exercise admission, refusal and quarantine.

- The service installs in-memory DHCPv4 and DHCPv6 grants on the delegated link. They gate interface, address, DNS and traffic. T1/T2/lifetime change from 2/9/12 to 5/8/10 seconds on renewal with fresh transaction IDs. Expiry must deny resolution and interface access before success. Observed clock rollback invalidates grants. The single-peer fixed-policy profile leaves persistence, T2 rebinding and delegated-prefix routing unqualified. DHCP supplies no IPv6 gateway.
- ARP, NDP, IPv6 Echo, application UDP, DNS A/AAAA and both TCP client families run again. Two Ring 3 processes running the same program use distinct SDK channels to connect over IPv4 and listen/accept over IPv6 on port 42102. Both connections overlap. Each carries 32 blocks of 48 bytes in each direction and closes with FIN. The peer discards the first IPv4 payload before delivery and repeats its cumulative ACK. The capture confirms timeout retransmission. The bench schedules exchanges and simulates loss at peer delivery. A complete wire drop, arbitrary loads and a persistent general server remain untested.
- PCAP intervals from grant to renewal request were 1,512,877 and 1,510,797 µs respectively. Retransmission took 2,901,073 µs. First to last frame took 4,656,957 µs excluding the final expiry wait. Guest time uses whole seconds. These are observations of this run.
- The [initial trial](preliminaires.json) failed during TCP recovery. The SDK IPC submission timeout elapsed during the retransmission wait. The service now receives both WAIT calls first and responds on actual readiness. Both processes exit zero. Kernel success requires both.
- [Private producer](../../../user/ethernet-pci/producteur.rs) and [actors](acteurs.json). Rest and MSI transition replies require a stable lease, matching reads, expected PHY and separate evidence of domain, mask, drain, purge and pages or invalidations. Six Ring 3 runs of 288 frames and eight injected failures exercised the model. ALX B0 and TGP use synthetic sources. Silicon still needs an authority observing MAC/PHY handoff, completion of inherited work, invalidations and IRQ purge for this incarnation. An idle register alone cannot establish them. Neither physical driver is activated.

## Physical validation for approval

After authorization, verify the source digest, identify the dedicated medium and record completed and omitted checks. Without firmware changes, select STANDARD and QR separately on each machine. Photograph mode, verdict, links or PI facts, first obstacle, withdrawals and each unit starting with Ethernet coverage. Retain the QR sequence if details span pages. Require zero drivers, no uncertain withdrawal and a stable local halt. Stop on any discrepancy. Record any return to Windows.

Functional success requires live values, attribution and exclusions per unit. A precise refusal is useful safety evidence and leaves register acquisition open. Wait for all four results and engineering approval before integration.
