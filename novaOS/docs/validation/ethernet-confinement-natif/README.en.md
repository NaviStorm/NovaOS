# Native Ethernet confinement · 1 December 2026

**Keep active networking A8 closed on both PCs.** Both machines completed the previous passive boot. The new image identifies the stage of a VT-d refusal and retains the local halt. A separate Q35 probe delivered interrupts from an emulated 82574L and rejected an unauthorized PCI source. Ownership of the physical domains, aliases, PHYs and revocation path remains open. [Français](README.md) · [Existing evidence and Windows procedure](collection.en.md) · [Test evidence](preuves.tar.gz)

## Physical observations supplied by the owner

Both PCs booted the same Kingston image, source SHA-256 `a26ce854c69095daad097db70dae4615b6959baedc709abd7139b15bde7a2d1a`, with Secure Boot off. The MOE exceptionally accepted the missing full read-back after writing the stick. The two results validate the functional fix on the Dynabook and the MSI regression check. The mechanism behind the historical physical stall is still unproven.

| Observation | MSI GE62 6QC | Dynabook TECRA A50-J |
|---|---|---|
| CPUs, APIC | 4/4, xAPIC | 8/8, x2APIC |
| APIC stage, errors, local IRQs | 5, 0, 2 | 5, 0, 2 |
| Ticks before APIC, capture time | 1, 286 µs | 0, 193 µs |
| Usable RAM | 16,183 MiB | 24,055 MiB |
| Ethernet and selected driver | Killer E2400, 1969:e0a1, 03:00.0, ALX B0 | Intel I219-V13, 8086:15fc, 00:1f.6, e1000e TGP |
| Ring 3 drivers identified / active | 1 / 0 | 1 / 0 |
| VT-d, platform drivers | Indeterminate, IOAPIC selected, HPET conflict | Indeterminate, IOAPIC selected, HPET conflict |
| Passive verdict, display and Windows return | OK, corrected, confirmed | OK, corrected, confirmed |

## VT-d diagnosis

The previous path discarded the resolver error and its location by converting it to an empty option. Failures can occur at the ACPI header, a DMAR record or scope, or a PCI function. The resolver supports multiple DRHDs. We cannot identify the record responsible on either physical machine from the surviving summaries. [Evidence by machine](collection.en.md)

The loader hands over firmware information before SMP. The new report lists declared units even if scope resolution subsequently fails, and preserves error, offset and type where available. The **descriptive** resolver can pass a recognized RHSA NUMA-affinity record. The admission path retains its strict policy. Explicit and default DRHDs, RMRRs and a shared remapping unit indicate declared coverage. Effective owners and domains require additional evidence. Failure in the earlier ACPI discovery stage stops capture. The current one-page hand-off holds 251 PCI records. The 5U model admits up to 64 functions, 32 supported records and 128 scopes. Exceeding the applicable budget refuses analysis. [Resolver](../../../boot/diagnostic-5u/lib.rs) · [Live report](../../../kernel/src/admission_a8.rs)

On a type-0 Ethernet function the EFI loader reads PCI command, BAR0 attributes and MSI/MSI-X presence and enable bits. The conventional capability walk checks access errors, cycles, duplicate interrupt capabilities, detected overlaps and 256-byte bounds. Incomplete or old evidence remains unknown. BAR extent and ownership need independently assigned resources. The native reader checks the resolved DRHD page against Limine reserved memory and one matching UC EFI MMIO descriptor. Only the BSP receives a temporary read-only mapping for VER, CAP, ECAP and GSTS. Inherited table pointers are never followed. Physical MMIO reads depend on accurate matching firmware descriptions and require separate authorization on these PCs. [EFI reader](../../../boot/preparation-a8/inventaire.h) · [VT-d reader](../../../kernel/src/hardware/physical_dma/lecture.rs)

## Qualification results

| Check | Evidence and scope |
|---|---|
| Passive USB candidate on Q35 | One xAPIC CPU, four with SMT, six across two sockets (APIC IDs 0,1,2,4,5,6), and eight x2APIC CPUs with IRQ0 masked. Each reached halt with stage 5, zero errors and two local IRQs. The manager ran at CPL3. The four images from 640×480 to 1280×800 matched all 2,904,064 independently reconstructed pixels. |
| PCI and VT-d on this image | BME inherited as 1, BAR0 memory, MSI and MSI-X available and disabled. NIC, xHCI and SATA were covered by the same declared DRHD, with no matching RMRR for the NIC. No approved single-page EFI MMIO mapping was available. The kernel reported unknown registers, and QMP read GSTS=0 and RTADDR=0. Zero driver activations alone does not establish a clear BME bit. |
| EFI entry to halt | Two empty 24-byte PCAPs, no increase in SATA I/O. Six reads (4,608 bytes) had occurred before EFI entry. Two same-value PCI command writes (0x7) targeted xHCI during ExitBootServices. No NIC or SATA write appeared in the trace and the monitored interval contained zero SetVariable calls. |
| MSI/MSI-X and source checks | Eight fresh lab-ROM boots. With the correct source (RID 0x18, IRTE 5, vector 0x54), all four combinations delivered two ISRs with two EOIs. With allowed SID 0x19 each combination produced a hardware-model fault 0x26 attributed to RID 0x18 and zero ISR/EOI. Host tests separately check nonzero destinations in both encodings. |
| Targeted withdrawal | Source masked/disabled, MSI-X PBA observed empty, IRTE removed, native Rust selective IEC plus WAIT on the vCPU. IQH=IQT=64 and WAIT cookie 2. Vector absent from LAPIC IRR/ISR at inspection. Distinct NIC/SATA domains had no DMA leaves, page tables, SATA counters and disk contents retained their values. No payload traffic or physical buffer reclamation was exercised. A failed operation cannot release quarantined resources. |
| ArmVirt GICv2 | Historical 1/2/4/8 CPU evidence checked, GIC preflight and comparative cross-build performed. All executable and writable load segments match. Five line numbers in read-only assertion locations differ, with the same expressions and columns. Full ELF files differ. No new ArmVirt VM or variable store was used. |
| Hosts and ABI | On native Darwin ARM64 and x86_64 Rosetta, each passed 24 resolver tests, five hand-off tests, eight broker tests, 11 driver tests and 12 catalogue/diagnostic tests. PCI capability errors and historical table/route replays passed. The ABI registry passed nine checks with Apple clang, retaining 48 selectors. Homebrew clang++ initially rejected its own freestanding libc++ headers. |
| Firmware variables | One inactive 5M copy throughout five preliminary and five final boots. All four trust databases and their metadata matched before and after each boot. Copy removed and original archives checked. Secure Boot on was not exercised with the new PE. |

The trace oracle now matches the Ethernet remapping address. An unrelated startup interrupt initially caused a false negative in the test. The lab probe checks the actual register aperture and accepts a second ITR-delayed notification only with a matching EOI. [Q35 probe](../../../tests/ethernet_pci/irq_q35/banc.py) · [Native IEC](../../../kernel/src/hardware/physical_dma/iec.rs) · [Offline evidence check](../../../boot/preparation-a8/relire_confinement.py)

## Remaining hardware requirements

Two equally specific signed candidates, hpet-a and hpet-b, match the same HPET device. The catalogue reports a conflict and activates neither. Both physical machines reached APIC stage 5 and received two local timer interrupts. Electrical HPET health and Ethernet interrupt routing have separate proof requirements. [Platform selection](../../../boot/diagnostic-5e/catalogue.rs) · [Ring 3 manager](../../../user/gestionnaire-4d/inventaire.rs)

- **DMA ownership.** Establish all segments, bridge windows, RIDs and aliases, RMRRs, table ownership, active translation, directional permissions and independent SATA/USB preservation on each PC.
- **BARs, PHY and reset.** Obtain assigned ranges, sizes, exclusive ownership, firmware arbitration and reset scope. ALX B0 has an INTX_DISABLE quirk. I219 TGP requires PHY hand-off, SWFLAG/FFLT_DBG observations and idle rings.
- **Queues and revocation.** Prove RX/TX with existing Ring 3 code and NIC-only pages, stop submissions, demonstrate in-flight completion and invalidate interrupt and DMA caches before page reuse. Preserve quarantine on uncertainty. The single-queue driver refuses MSI-X without ownership of its table and PBA.
- **Interrupt authority.** Allocate a unique vector at the actual APIC destination, verify source and aliases, queue ownership and absence of residual dependencies. A production backend that grants physical access has not been registered.

The read-only Linux reference is 7.4.0-rc2, commit `97d73c8251226cf27cc6656b4c542869bb8c69fa`. ACPI DMAR types are in `include/acpi/actbl1.h`, lines 825–832. Intel `irq_remapping.c` defines IRTE_DEST at 61, source/alias validation at 275–410, and IRTE construction at 1085–1101. ALX `main.c` documents the INTX_DISABLE quirk. Intel e1000e `ich8lan.c` covers SWFLAG acquisition at 1883 and reset at 4834. See the pinned FreeBSD/OpenBSD sources and Intel I219, PCH and 82574 documentation. A revision-specific comprehensive E2400 manual remains unavailable. [Driver references and licences](../../ethernet-physique/sources.md) · [Intel VT-d specification](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf)

## Candidate and next operator decision

The common **4,005,560,320-byte** GPT image contains FAT32 NOVAOS and NOVALOGS. Two independent builds and reconstruction from the compact release give SHA-256 `0bdca7a4cce88992f3adfc0a5cfca592f383172a8db3ef58856a904bdb06d139`. Retain the sparse full image (9,207,808 allocated bytes at creation) under OS-archives/ethernet-confinement-natif until superseded by a verified image or the physical decision is closed. The previous image is retained under OS-archives/correction-regression-dynabook. [Component hashes](construction.json)

1. Recover existing private Windows records first. Request separate owner approval for any missing physical capture. [Procedure and exact commands](collection.en.md)
2. A future passive test requires explicit approval for each PC and medium. Verify the complete file and written medium, keep the owner’s firmware settings, disconnect networking and have the Windows recovery procedure available.
3. Record the panel from startup including APIC/SMP, DMAR error/offset, units, RMRR, NIC, BME, MSI/MSI-X, USB/SATA sharing, zero active drivers and verdict. Stop if unexpected activation, a stall or a firmware change is proposed. Record the last screen, power down, then return deliberately to Windows. No further physical boot or write was performed or authorized.
4. Regenerate to a new ordinary file using `geometrie.py OUTPUT --confinement --octets 4005560320`. Use the common build recipe with `confinement.py` for the one authorized inactive Q35 store. Compare GICv2 builds with `comparer_arm.py OUTPUT NOVAOS.D` from the release aarch64-unknown-none-softfloat dependency list. Replay offline with `relire_confinement.py PATH_TO_FONT8X8_LEGACY_RS`. The lab ROM is separate from the Live image. [Build procedure](../correction-regression-dynabook/operateur.md)
