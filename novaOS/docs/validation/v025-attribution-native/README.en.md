# Native PCI and VT-d resource attribution · 3 December 2026

**Decision requested.** Approve four passive observations separately. Review STANDARD and QR on both computers before merging. Physical Ethernet A8 remains closed. [Français](README.md) · [Reproduction](reproduire.md) · [Design references and broker contract](sources.md)

| | |
|---|---|
| Source | `c2516cc627ba27321fd425f25b2cfc1d3397be32` |
| Base main | `eaa21db2710c5846cdd8d2c4ccbf35aaa9cfff91` |
| x86_64 | `OS-archives/v025-attribution-native/novaos-passif-4005560320-20a5d513.img` |
| USB | 4 005 560 320 bytes |
| SHA-256 | `20a5d5132564c5fb89b1859230141a6a6bd5a7b1a75a70a343fa6f27231cfdaa` |
| BOOTX64.EFI | `679a7c56c9a7073a05476a8d61db6809560b8aaf229824f20662412d204b2aeb` |
| NOVAOS.ELF | `b0a38aef1091f2779de2d86fe1d98c38e0d2ce7846e4aa9b778155a3d701d47c` |

The archive sits next to the repository. Two independent builds produced identical boot files and identical whole disks. The archived copy passed a full readback. Keep this candidate until a validated successor replaces it for physical comparison. APFS allocated 32,480 blocks of 512 bytes. Active Ethernet uses a separate laboratory kernel.

## Attribution

The previous handoff discarded all PCI evidence on a local failure. The new kernel checks live decoding after ExitBootServices and can keep bounded exclusions without granting their owners access. Each DRHD needs a positive hardware decoder, matching DMAR scope and a conflict-free page. [Physical record](../qualifications-demarrage.md) · [Interval registry](../../../boot/preparation-a8/ressources_natives.rs) · [Kernel mapping path](../../../kernel/src/memory/mmio_passif.rs)

| Computer | Observed on 9a0de66a | Candidate behavior | Evidence still required |
|---|---|---|---|
| MSI GE62 6QC | Both DXE entries in data pages, 16/16 functions, 0/2 DRHD | Keep complete PCI exclusions when both code checks fail specifically on that type before either call. Mark PI unavailable. Reject damaged or partial maps. | Live ECAM population, both VT BARs and final map conflicts. |
| Dynabook TECRA A50-J | Empty SPI descriptor outside all producer windows, 20/21 functions, 0/4 DRHD | Bound the documented internal DMI target, exclude the SPI page and BIOS mirrors, continue enumeration without accessing SPI. | Check all 21 functions, BAR and Command stability, GCD exclusions and graphics, default and iTBT scopes. |

Private handoff V2 binds CPU intervals to bus addresses, segment, BDF, register, source and role. Older formats remain readable. The kernel walks ECAM including sparse functions, then reconciles identities, bridges, 32/64-bit BARs, representable current ReBAR v1 sizes and windows with earlier bounds. It examines MSI, MSI-X, ACS, ATS, PRI and PASID. The generic walker supports disjoint roots and multiple segments. The Intel mapping profile requires a single proven segment-zero MCFG window. Ordinary BAR sizes still depend on pre-exit descriptors. Population changes, unknown translations, unbounded decoders and unsupported extensions that could change decoding fail closed.

PCIEXBAR must corroborate MCFG. Live host identity, MCHBAR, TOLUD, CAPID0_A and adjacent windows precede comparison of stable VT BARs with each DRHD. Bounded aliases disqualify affected pages. Final EFI and Limine maps, PCI, ACPI, RMRR and available PI exclusions retain veto power. A compatible EFI reserved descriptor or gap alone grants nothing. The BSP maps one temporary RO/NX/UC page, checks aliases and the CPU leaf, then removes it. Inherited DMA pointers stay opaque. The observation establishes neither lasting firmware exclusion nor pre-load DMA isolation.

## Evidence

- Darwin ARM64 and x86_64 under Rosetta each passed EFI checks, 16 handoff tests, 15 MMIO tests, five register tests, two display tests and the integrated synthetic path. The latter runs kernel decisions on in-memory pages using observed host words and a reduced population. **2/2 and 4/4 are synthetic**. TOLUD, VT BARs, scopes and register contents are fixtures. Overlap, wrong scope and decoder loss prevent the disputed read. Full DMAR projections still reject active admission with Ambigu/Alias on MSI and Alias on Dynabook.
- Seven Q35 candidate boots cover 1/2/4/6/8 vCPUs, xAPIC, x2APIC at eight, sparse IDs, both menu entries and Limine fragmentation. The historical control reproduces R02. Each candidate finds 9/9 PCI functions, two MSI and three MSI-X. Q35 rejects its DRHD because the independent Intel decoder is missing. Zero active drivers, zero differing pixels, two identical 13-page QR payloads. All three media counters stayed stable in the observed interval, with zero writes. Passive Ethernet captures contain no packets. The STANDARD probe verifies page permissions and removal on the observable xHCI path. Real DRHD mappings still require physical observation. [Screen](standard.png) · [Measurements](qualification.json) · [Traces](traces.zip)
- ArmVirt GICv2 completed the 1/2/4/8 CPU rendezvous. The ABI check passed with 48 selectors after regenerating two stale source line references. Inactive variable stores were checked around each boot and temporary copies removed.
- Both host targets passed 13 PCI model tests, 51 configuration service tests and 14 TCP tests per architecture, with SDK and RPC checks. Fourteen historical Python checks and replay of the previous Ethernet archive passed. The historical probe kernel ran both candidate driver ELFs against a CPU model in six 288-frame paths and eight refusals. CPU reclamation proves nothing about physical DMA drainage. [Ring 3 evidence](acteurs.json)

## Isolated Q35 Ethernet

The separate active kernel uses an emulated 82574L, a Python peer over a local socket and Ethernet v1. Only the suite profile admits a 1,560-byte private portal message from the holder. Four directional DMA pages remain assigned. The broker checks descriptor completion, heads, tails and interrupt state before reuse. **17 round trips, 34 frames and two ring wraps** share one driver incarnation. Replay compares capture, peer, DD, ring indices, processes, tables and interrupts. The oracle rejects each of 17 individually altered replies. [Twelve scenarios, packets and logs](ethernet.zip)

| Function | Tested scope |
|---|---|
| ARP, NDP, IPv6 | Resolve the authorized neighbor and exchange ICMPv6 Echo. Separate ICMPv4 and UDPv4 regression cases. |
| UDP application | Fourth process, native Rust API, bind, denied destination, exchange and close over both families. |
| DHCP | Discovery, selection and grant validation for v4 and v6. The first run requested broadcast despite unicast replies. The published run corrects and checks the flag. Persistent installation, renewal and expiry on this port remain open. |
| DNS | A over IPv4 and AAAA over IPv6, compressed replies from the lab peer. |
| TCP | Shared stream engine, active open, four bytes, return and close over both families. Server operation, loss, concurrency and a TCP SDK application on this port remain open. |

The profile alternates one transmission and one reception. The suite recorded 40 MSI remappings and eight frames of memory reused after withdrawal. Other cases cover MSI-X, concurrent domains, DMA faults, unexpected interrupts, driver loss and refusal with unowned SATA, NVMe or xHCI. Relevant failures exercise quarantine. These runs provide functional evidence only.

## Physical decision and v0.25.0 exit

After separate approval, verify the image and read back the entire dedicated medium. On each PC use one-shot USB selection for STANDARD and then QR on a second boot. Photograph the final panel, retaining QR pages when available. Record the host, ECAM count, SPI or DXE status, every decoder, refusal and readable register. Stop on disagreement, activation, writes or missing verdict. Power down at local halt, remove the medium while off and deliberately return to Windows. Prior firmware access, fallback and pre-load DMA remain STANDARD risks.

Compare the two entries per computer. Require zero activations and explain every unit outcome. A safe refusal qualifies the refusal path. Closing MMIO requires an actual read of the NIC's unit and accounting for other refused units. Active admission additionally requires SID/alias and RMRR resolution, MAC/PHY ownership, protected neighbor stability, a directional domain, dedicated IRQ route, drain, invalidation and revocation. The physical ALX/TGP evidence producer and active hardware tests remain open. Submit these guarantees and network limitations for review before closing v0.25.0.
