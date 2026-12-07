# Ethernet admission through the native VT-d kernel backend

**The emulated 82574L can transmit, receive and return its pages under NovaOS kernel authority. Physical Ethernet A8 remains closed on both the MSI and the Dynabook.** All thirteen final Q35 runs on 1 December 2026 used the same x86_64 ELF. Four exercised successful withdrawal and nine exercised refusal or failure. The previous passive USB image remains the physical reference. [Français](README.md) · [QMP evidence, packet captures, tests and firmware checks](preuves.zip) · [Digest](SHA256SUMS) · [Reproduction](reproduire.md)

## Domain ownership

`physical_domain(group, owner)` now consults the x86_64 kernel’s exclusive registry. It grants a lease when a platform authority has handed over a cold unit, the group and owner match, and resources are available. Each opening is tied to the boot, incarnation and epoch. A foreign owner, a fault, an inherited root or a stale lease prevents access. The application handle and the public boot marker exchanged on the wire are separate values. [Registry and VT-d operations](../../../kernel/src/hardware/physical_dma/natif.rs) · [Entry point](../../../kernel/src/hardware/physical_dma.rs)

The only caller that currently establishes this handoff is an isolated, single-vCPU Q35 TCG profile. It enumerates PCI, resolves DMAR and validates BARs and their neighbours, device state, the remapping unit, the PHY and the interrupt source. The kernel serializes publication and withdrawal and retains the root, context table, IRTA, invalidation queue and completion word. The registry admits one isolated requester and DID per owned unit. A physical platform with existing shared domains still needs a verifiable handoff. [Platform handoff](../../../kernel/src/hardware/physical_dma/banc_q35.rs)

The resolver indexes functions by segment and RID, sizes its RMRR bit sets from the inventory and checks its allocation budget. Tests cover 130 PCI functions and budget exhaustion. The default working budget is 1 MiB. The ECAM reader validates capability lengths, versions and list progression. A bridge without a confinement proof, unknown scope, unresolved alias, RMRR on the selected unit, uncontrolled peer routing, or the presence of ATS/PRI/PASID prevents a cold takeover. The DMAR decoder and historical EFI recorder retain their own input limits. [Resolver](../../../boot/diagnostic-5u/lib.rs) · [PCIe capabilities](../../../boot/diagnostic-5u/pcie.rs)

The boot decoder currently refuses a DMAR larger than 16 KiB, more than 32 DRHD/RMRR records, or more than 128 scopes. These implementation bounds constrain early discovery work. Replacing them with one caller-supplied budget needs qualification on larger descriptions. The exercised translation format is legacy four-level VT-d with 4 KiB pages. The 13-frame budget and single vector describe this lab lease.

## Packet and resource evidence

The loader enters the NovaOS kernel, which creates the tables and starts the e1000e process in Ring 3 with a private address space and capability. The actor selects its PCI profile, inspects the PHY, negotiates the link, builds descriptors and validates the reply. The kernel broker retains MMIO, interrupt and DMA-page authority. Its lab interface passes CPU copies to userspace. QMP/GDB observes registers and guest RAM. An independent peer replies over a local socket isolated from the host network. [Actor](../../../user/ethernet-pci/natif.rs) · [82574L broker](../../../kernel/src/hardware/physical_dma/port_82574.rs) · [Observer](../../../tests/vtd_natif/observateur.py)

| 82574L mode | 60-byte TX/RX frames | IRQs received by NovaOS | Frames reallocated to CPU owners |
|---|---:|---:|---:|
| xAPIC, MSI | 1/1 | 2 | 8 |
| xAPIC, MSI-X | 1/1 | 2 | 8 |
| x2APIC, MSI | 1/1 | 3 | 8 |
| x2APIC, MSI-X | 1/1 | 2 | 8 |

Packet bytes match the peer capture. The table walk finds requester `00:07.0`, SID `0x38`, DID 1 and one source-checked IRTE for vector `0x56`. The two descriptor rings allow DMA reads and writes. The TX payload allows device reads and the RX payload allows device writes. Withdrawal checks descriptor completion, heads and tails, stopped engines, PCIe Transactions Pending, masks, local interrupt state, IEC, context-cache and IOTLB invalidations. The full lifecycle, including the initial closed lease, completes eight WAIT batches. The root stays in place. The context and interrupt entry are absent at reuse.

The CPU allocator reassigned the **four previous Ethernet pages and all four translation pages**. The external observer found eight distinct new owner markers at the eight physical addresses it had previously read, with all remaining bytes zero. Peak nominal pinning was **13 frames of 4 KiB, or 52 KiB**. Five service frames (20 KiB) remain owned for the provider lifetime. The private PTE verification copy adds 16 KiB while active. These figures exclude stacks, allocator overhead and bookkeeping. [Offline verifier](../../../tests/vtd_natif/qualifier.py)

| Refusal or failure | Observation and outcome |
|---|---|
| Missing VT-d, active inherited SATA, attached xHCI, attached NVMe | Four runs, zero frames. Present remappers remain without a published root. For xHCI and NVMe, the independently read controller state, queue pointers and PCI command remain unchanged. |
| Partial initialization with an insufficient budget | The actor’s context stays absent. Only the five service frames remain pinned. |
| DMA to the unmapped guard | FRCD and the QEMU trace agree on SID `0x38`, IOVA `0x5000`, fault reason 6. No traffic. Eleven frames, including service frames, remain pinned. |
| Driver death after submission, missing peer response, unsolicited link interrupt | Three runs. The route is withdrawn and IEC completes. All thirteen frames remain pinned. Previous delivery or a timeout cannot establish safe reuse. |

Each nominal run also checks a descriptor outside the lease, a foreign owner and an attempt to reuse a consumed right. All thirteen protected-device counter deltas are zero for read/write bytes, operations and flushes **from `nova_start` to the terminal verdict**. The complete witness-disk digest is unchanged. Earlier firmware reads fall outside this measurement. Continued I/O in an already active neighbouring domain remains to be qualified.

## Verification and reproducibility

- **Darwin hosts.** Per architecture, 29 resolver tests, 12 driver tests and 74 hardware tests in ten suites passed. Broker checks also replayed eight historical IRTE snapshots and three historical contexts. Suites with overlapping coverage are reported separately.
- **Regressions.** The current passive x86_64 kernel and AArch64 GICv2 kernel compiled. Offline replay of six earlier Q35 boots covered 1/2/4/6/8 CPUs, SMT, sparse APIC IDs and masked IRQ0, with 3,691,264 matching pixels, eight interrupt cases and two PCAPs. ArmVirt GICv2 results for 1/2/4/8 CPUs come from the earlier archive. The new active tests exercised one Q35 vCPU. The ABI registry retains 48 selectors. [Q35 baseline](../ethernet-vtd-physique/README.en.md) · [ArmVirt baseline](../correction-regression-dynabook/README.en.md)
- **Binary.** Two builds in separate Cargo targets produced the identical 5,781,112-byte shipping ELF, SHA-256 `962335cba50556ca726f227a8bbc9347c510e9d88bd448e7a9969b5468b1fd3b`. An earlier comparison with unloaded symbols retained differed in `.symtab` and `.strtab`. The final medium omits these sections. The external debugger uses the separate unstripped executable. One intermediate run inadvertently combined the 6A Live features and stopped at R03 before Ethernet admission. A new preflight checks the feature-specific symbols before medium creation.
- **UEFI.** One disposable copy of the inactive 5M store was used. All **72 checked openings**, including development attempts, form a continuous hash chain. Before and after each opening, the checks compare the identities, metadata and contents of PK, KEK, db and dbx against the originals. The observed allowed initializations were `certdb=04000000` and `VendorKeysNv=01`. The original store was re-read, the copy was removed and the shared lock released. The archive contains the checks and thirteen captures.

## Physical decision

| Target | Current finding | Evidence still needed for activation |
|---|---|---|
| MSI GE62 6QC, Killer E2400 `1969:e0a1` | 2 DRHDs, 16 PCI functions. Passive discovery distinguishes HPET and PCI. Strict admission returns `Ambigu` where their identities overlap. | Exclusive attribution of DMA and IRQ sources and aliases behind bridges, SATA/USB preservation, PHY identity and ownership, revision-specific ALX reset and drainage. |
| Dynabook TECRA A50-J, I219-V13 `8086:15fc` | DMAR revision 2, 4 DRHDs, 21 PCI functions. Topology resolves. Strict admission returns `Alias`. | Requester ownership, PCH and PHY resources shared with firmware, firmware arbitration, stepping-specific errata, reset scope and engine-stop evidence. |

Both hosts reproduced these refusals using the original inventories and distributable fixtures. Both driver families have tests for MDIO completion validation. Only the emulated 82574L has exchanged traffic through this native broker. Admission on either PC requires a verifiable platform handoff and evidence that existing neighbour domains survive. DMAR, a driver match and a PHY link do not establish ownership. [Hardware fixtures](../../../tests/fixtures/hardware/README.md) · [Specifications and driver sources](../../ethernet-physique/sources.md)

**Recommendation to the MOE.** Retain the previous 4,005,560,320-byte passive image. Its complete SHA-256 was rechecked (`383985d21fec6655d14150b8a35c18551153ccc4fcb7f2b036ac74202de29926`). A new physical image would currently grant neither controller a provable capability. An active trial requires an admission proof, qualified withdrawal and a separate A8 decision. The direct-link profile sets out the prerequisites for using `nsh` and `netctl`. [Proposed RJ45 profile](rj45.md)
