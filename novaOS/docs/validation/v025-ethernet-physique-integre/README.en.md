# PCI, VT-d and Ethernet — passive candidate, 3 December 2026

**Decision for project review.** This image is ready for review for both menu entries on both PCs. Ethernet activation on either physical machine still requires separate approval. The laboratory exchanged real frames on an emulated 82574L. [Français](README.md) · [Physical admission and withdrawal](admission.md) · [Reproduction](reproduire.md)

| Deliverable | Value |
|---|---|
| Source commit | `98a74041d54488eb62bf0990b78e864ebfe6fc6b`, branch `codex/v025-ethernet-physique-integre` |
| File in the archive alongside the repository | `OS-archives/v025-ethernet-physique-integre/novaos-ethernet-passif-4005560320-9a0de66a.img` |
| Length and full SHA-256 | 4,005,560,320 bytes · `9a0de66a574393e0ab60bd0c5c2f5e04cfb46266cdf7def6026156b4598373fa` |
| Menu | STANDARD defaults to the passive diagnostic. The optional QR entry loads the same ELF. |
| Build verification | Independent builds produced four identical boot components. Two generated GPT images compared equal byte for byte. The verifier checked both FAT32 partitions, NOVAOS and NOVALOGS. |

## Physical evidence from the preceding image

The owner transcribed four photographs for image SHA-256 `7f6044f8459e74228869566c5a9ebcbaced6ee708c18f0a2e0567514971b1114`. STANDARD and QR reached **PASSIF OK with zero active drivers** on both machines. Complete QR sequences and detailed PCI root translation windows are unavailable. Physical results for the new image are pending. [Physical register](../qualifications-demarrage.md)

| Machine | Recorded resources | Reason for refusal and new evidence channel |
|---|---|---|
| MSI GE62 6QC, 8086:1910 rev. 07 | PCI 16/16, 23 bounded exclusions, 17 attributed resources. DXE table `75563cb0`, global entry `75567858`, local entry `75567764`. EFI type 04, attributes `0xf`, local refusal 21. | Both entries share a Boot Services Data page. The cache attributes do not establish executable service provenance. NovaOS declines the calls. If the UEFI Memory Attribute protocol has a separately validated code entry, NovaOS reads RP, XP and RO twice. Missing or unstable permissions appear as unknown. Clearing XP alone would not satisfy admission. |
| Dynabook TECRA A50-J, 8086:9a14 rev. 01 | PCI 19/21, 26 bounded exclusions, 17 attributed resources. SPI 8086:a0a4 at 00:1f.5, BAR0 `fe010000`, command `0402`, MSE 1, EFI descriptor `79 00`. | The End Tag supplies no memory resource. CPU translation remains unproven. The photo now shows the root window count, number of covering windows, and closest window's PCI base, CPU base and length. Two GCD metadata queries can identify the candidate CPU page's geometry and holder. The diagnostic continues inventory past this specific failure and retains the global mapping refusal. It never reads the SPI aperture or flash. |

For the two recognised host bridge profiles, the EFI reads CAPID0_A, EPBAR and DMIBAR twice using the bridge's own PCI handle. The triplet is reported only if stable, including when GCD information is incomplete. VTDD reports fuse state. None of these observations grants a mapping. The two OEM behaviours cannot be traced to a demonstrated faulty NovaOS commit. [PI DXE services](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) · [UEFI Memory Attribute Protocol](https://uefi.org/specs/UEFI/2.10/37_Secure_Technologies.html) · [Intel PCH, 631120-002](https://cdrdv2-public.intel.com/631120/631120-002.pdf)

## Individual remapping units

The following addresses come from the earlier DMAR inventories. The four photographs do not establish a matching live decoder for any aperture. Replay of published fixtures accounts for 16 and 21 functions respectively. Strict alias controls deny admission. [Fixture provenance](../../../tests/fixtures/hardware/README.md) · [Decoder sources](../vtd-decodeurs-natifs/README.md)

| Machine and unit | Declared base | Physical scope and result |
|---|---|---|
| MSI U1 | FED90000 | iGPU 00:02.0. GFXVTBAR awaits corroboration. |
| MSI U2 | FED91000 | Default, Ethernet 03:00.0 behind 00:1c.3, SATA and xHCI. VTVC0BAR, live domains and IRQ source await attribution. |
| Dynabook U1 | FED90000 | iGPU 00:02.0. GFXVTBAR awaits corroboration. |
| Dynabook U2 | FED84000 | Port 00:07.0. iTBT0 unconfirmed. |
| Dynabook U3 | FED85000 | Port 00:07.1. iTBT1 unconfirmed. |
| Dynabook U4 | FED91000 | Default, Ethernet 00:1f.6, NVMe and USB. VTVC0BAR, live domains and IRQ source await attribution. |

## Qualification of this release

| Environment | Result and scope |
|---|---|
| Passive Q35 | Seven candidate boots on 1/2/4/6/8 vCPU, xAPIC and x2APIC. QMP verified IDs 0,1,2,4,5,6 and 0,2,4,6. All 29,360,128 pixels matched across seven 2048 × 2048 captures. Two independent 13-page QR captures each decoded to 6,166 bytes. |
| R02 regression | The historical image reproduced `Occupied / R02` with injected fragmentation. Both candidate entries reached their terminal on four discontinuous APIC IDs with the same injection. The physical origin of the original MSI R02 is still unresolved. |
| Mappings and media | On STANDARD the observer read CPU page tables and PAT for the temporary RO/NX/UC mapping and its removal. On all seven runs, USB, SATA and NVMe counters were unchanged from kernel entry to terminal. SATA and NVMe sentinels and the full USB hash were preserved, and both passive NIC captures were empty. Earlier firmware reads fall outside this interval. [Measurements](qualification.json) · [Traces](traces.zip) |
| ArmVirt/GICv2 | Four boots on 1/2/4/8 CPUs, rendezvous masks 1/3/15/255. GIC preflight, original firmware hashes and temporary variable-store contents verified. |
| Active Q35, separate laboratory ELF | Eleven profiles. IPv4/ICMP and UDP/IPv4 traversed the emulated 82574L, Ring 3 Ethernet service and client, and a peer outside the guest. The UDP capture contained two 60-byte frames with a matching 16-byte challenge and independently checked IPv4 and UDP checksums. Three remapped IRQs, eight completed invalidation batches, eight frames reused after withdrawal, final FSTS zero. Each incarnation handles one TX/RX pair. |
| Isolation | MSI-X, two concurrent NIC/block domains, two ICMP incarnations, out-of-domain DMA, unexpected IRQ, driver loss, and separate SATA/NVMe/xHCI refusal profiles. The authorised disk continued reading while the NIC was withdrawn. The protected internal disk counters remained unchanged. Driver loss can occur after transmission and results in quarantine. [PCAPs, tables, withdrawal and traces](ethernet.zip) |
| Darwin hosts | On each of ARM64 native and x86_64 Rosetta, 12 driver tests and 51 network service tests passed. Both DMAR projections, EFI C tests including GCD holder/shape/instability, handoff, screen and register suites passed. Fourteen evidence-oracle tests passed. The ABI generator verified 48 selectors. An initial manual DHCP/DNS test compilation omitted its feature flags. The official suite subsequently passed on both hosts. |

ARP/NDP, IPv6, TCP, DHCP and DNS have historical VirtIO qualifications and host service tests. Their full path over this PCI port, independent socket applications on that port, and the two physical PHYs are still unqualified. The 82574L results apply to the emulated controller. [Network foundation](../socle-reseau/README.md) · [TCP](../tcp-natif/README.md) · [Driver contracts and licences](../../ethernet-physique/sources.md)

The archived image uses about 16.50 MiB of APFS allocation. Retain it until a validated successor replaces the candidate for the two-machine, two-entry qualification. NovaOS v0.25.0 remains open.

Cleanup removed the three build and VM directories created for this mandate (9,245,520 KiB allocated) and the discarded initial image assembly. OS-build contains 0 KiB of files. Available space was reported as 444,000,000 KiB initially and 435,434,632 KiB (415.26 GiB) after cleanup. APFS and concurrent volume use affect these figures. The QEMU lock was released. The 70 local branches and 43 worktrees include historical work whose cleanup is suspended. This lot uses one branch.
