# NovaOS v0.25.0 · Missing HHDM translation and MMIO ownership · 3 December 2026

**Recommendation.** Keep integration and physical networking closed. Submit the passive candidate for four individually identified boots once approved. Q35 demonstrates a mechanism sufficient to cause the exact failure. The failing MSI map is unavailable. [Français](README.md) · [Reproduction](reproduire.md) · [Physical register](../qualifications-demarrage.md)

| Delivery | Value |
|---|---|
| Branch | `codex/v025-ethernet-physique-integre`, starting here at `40e4d02d703d2d33cfe3f7178eb9462136394f4b` |
| Image source | `7b4e938c5bd325c8d770945629871ad1dca3f80a` |
| Accepted main | `eaa21db2710c5846cdd8d2c4ccbf35aaa9cfff91` |
| Shared private x86_64 image | `OS-archives/v025-r02-mmio/novaos-passif-4005560320-aca72410.img` |
| Logical bytes | 4,005,560,320 |
| Full SHA-256 | `aca72410eadc9d827501e45e4919b7733045b702acdb20ceddf7a3b7e4188764` |

Two isolated builds matched across all four boot files and the complete disk. The archived image passed byte comparison and hashing. Retain this delivery copy (32,672 allocated 512-byte blocks at copy time) until an accepted replacement and attribution of the observations. Logs alone cannot supply the exact operator medium. [Component hashes and measurements](qualification.json)

## Failure before AP startup

The BSP has already displayed the Limine topology stage. In `Memory::init` (kernel/src/memory/mod.rs, 182–215), the kernel joins only contiguous regions of equal type, adds the direct-map offset to each required physical page and demands an inherited translation to that same page. Walking CR3 in `tables.rs` and `heritage.rs` yields Missing at the first clear Present bit, before inserting the new mapping. The older Occupied failure arose while inserting a rounded page twice across a split. Both negative controls remain in the suite.

Unpatched Limine 10.8.5 saves the count, allocates a snapshot and copies the saved number of entries from the changed map (`common/protos/limine.c:198`). Allocation prefers memory below 4 GiB, reserves a range and normalizes the map (`common/mm/pmm.s2.c:615–689`). A split can displace the last descriptor beyond the copied prefix. HHDM construction uses that snapshot. The later handoff reads the current map (`limine.c:1506,1634`). The pinned dependency is present as early as 5Z, `76cc5888cfdaec2b33e950a6d4047610294f1ac5`. The first commit triggering the physical symptom is unknown.

The [patch](../../../boot/preparation-a8/carte-hhdm.patch) budgets for the two extra entries possible when splitting one interval, checks arithmetic, reads the count after allocation and stops on excess growth. Both passes share the complete snapshot. Presence, target, cache and alias checks remain mandatory. Holes keep their original status.

Both entries share PE and ELF. STANDARD passes `smp-test sans-qr`. QR passes `smp-test` and also prepares collection before ExitBootServices. Alignment, allocation order and merging can therefore vary, including between boots of the same entry. QR display delays occur later. The failing MSI entry was never recorded.

### Controlled comparison

Q35, 768 MiB including 256 MiB starting at 4 GiB, APIC IDs 0/2/4/6 and the delivery ELF. Both test loaders allocate one module page to force the boundary and record counts there. Before the first kernel instruction the bench reads that page, the final map and physical page-table entries. It never clears a PTE. EFI reports 65,536 conventional pages with attributes 0xF. Limine reports usable RAM. With the measured Q35 offset `ffff800000000000`, the first expected translation is `ffff800100000000`. Applying that arithmetic to the MSI requires its own offset. [Evidence](comparaison.json)

| Measurement | Old snapshot | Fixed snapshot |
|---|---|---|
| Count before and after allocation | 180 then 181 | 180 then 181 |
| Entries copied and final base | 180, 0xe0000000 | 181, 0x100000000 |
| Level 3 at boundary | zero | present, then a 2 MiB leaf targeting 4 GiB |
| 1920 × 1080 | [Exact R02, one started, none scheduled](hhdm-ancienne.png) | [Passive success, four CPUs](hhdm-corrigee.png) |

Earlier small maps could fit below 4 GiB. The Occupied fixture split the handoff after table construction. Coverage lacked a pre-copy placement change and an independent walk of the final translation. Permanent tests now cover both loaders, both entries with high RAM, a hole between valid pages, each absent level, 4 KiB/2 MiB/1 GiB leaves, PAT and EFI exclusions. Executable/module ranges actually move across profiles. The 1 GiB leaf test uses synthetic tables.

## Physical evidence and admission

The owner reported four final photographs for the previous image `20a5d513`. Older private PCI prefixes in `vtd-collecte-descripteurs` contain 11 and 17 functions, 327 and 483 records including 29 and 20 descriptors, and incomplete TLV tails of 10 and 12 bytes respectively. They describe other boots. Neither the failing final EFI descriptor nor the conflicting PI allocation and holder can be recovered from these records. Exact ranges and ownership remain unknown.

| Prior physical observation | New decision and evidence needed |
|---|---|
| MSI GE62 6QC, one R02, one passive success, PCI 16/16, 23 bounded exclusions, 17 assigned resources, incomplete PI, DXE never called, Runtime veto, 0/2 DRHD | Record target, page, EFI interval, type and attributes. Only a compatible exact MMIO window can clear the Runtime veto. EFI alone names no holder. |
| Dynabook TECRA A50-J, both passive boots successful, PCI 21/21, 28 exclusions, 18 assignments, one uncertain window, complete PI, 42 PI exclusions, three platform resources, PI veto, 0/4 DRHD | Record interval, type, capabilities, attributes and holder class. Check the continued exclusion of internal DMI SPI, BAR 0xfe010000, command 0x0402, MSE set, length 0x1000. Evidence does not connect SPI to this veto. |

The private V3 handoff pairs each PI exclusion with a 40-byte record by index and exact geometry, without exporting handles. Reject truncation, mismatches and unknown types. Earlier handoffs remain readable. The first veto supersedes the first compatible observation from that source. An earlier failure can prevent subsequent reads. Missing PI confers no authority.

* EFI Runtime describes firmware mapping persistence. The new Runtime path rejects code, data, uncertain reservations, wider ranges, assigned virtual addresses, read protection and conflicting cache attributes. Only an exact type 11 UC window with allowed attributes can be checked against an independent decoder. Ordinary reads retain their strict policy.
* PI distinguishes the allocating image and optional device. Require exact Reserved or MMIO geometry, UC, compatible attributes, complete PI coverage and no competing holder. Even unclaimed records require independent hardware evidence. For ECAM alone, also recognize the unique bridge producer through root and allocation protocol code, or a device-free platform reservation whose image contains both DXE map services. Reject an unidentified image, partial overlap or inconsistent identity.
* Check MCFG and PCIEXBAR, MCHBAR and nearby windows, then the VT decoder and DMAR scope before DRHD access. PCI, SPI, ACPI, RMRR, RAM and alias exclusions still apply. On the BSP alone verify the temporary RO/NX/UC leaf and its removal. Leave domains alone and never follow inherited DMA pointers. A passive observation grants no lease.
* An early fix blocked Q35 ECAM. Checking both DXE core services identified the reserving image. Replay now requires that evidence. Synthetic paths exercise both register access and rejection. Q35 reaches 9/9 ECAM functions and rejects its DRHD for lack of independent decoder evidence. The actual leaf probe covers observable xHCI pages. Physical attribution is pending.

Local Linux 7.4-rc2, inspected read-only, removes some large MMIO windows from E820 for PCI allocation while retaining Runtime mappings (`arch/x86/platform/efi/efi.c:304–340,622–629`). FreeBSD amd64 builds a Runtime call map using the corresponding cache policy. Neither policy establishes decoder ownership. No GPL source was imported. [FreeBSD](https://github.com/freebsd/freebsd-src/blob/main/sys/amd64/amd64/efirt_machdep.c#L173) · [UEFI 2.11](https://uefi.org/specs/UEFI/2.11/07_Services_Boot_Services.html) · [PI 1.8](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html)

## Console and qualification

Limine 10.8.5 uses 8×16 bitmaps, a spacing column and integer scaling via Flanterm (`common/lib/gterm.c:693,747,801–832`, TOSH-SAT.F16 reference in the backend). NovaOS independently renders BSD-2-Clause Spleen 2.3.0, with notice in TIERS.TXT. Native 8×16 and 12×24 drawings occupy 9×18 and 13×26 cells. Integer scaling preserves proportions. White on #050c16 gives about 19.6:1 theoretical contrast. The automatic GOP surface sets the grid. The banner, input, early milestones, R02, paged report and QR footer share allocation-free glyph rendering. Very small early surfaces retain an 8×8 fallback. The Limine menu, separate historical EFI products and pre-kernel refusal pattern retain their own rendering. Perceived readability on the panels needs physical confirmation. [License and provenance](../../../licenses/Spleen.txt) · [1024 × 768](hhdm-compacte.png) · [2048 × 2048](standard.png)

| Bench | Result and scope |
|---|---|
| Passive Q35 | Nine terminal successes on the exact image, 1/2/4/6/8 vCPUs, xAPIC and eight-way x2APIC, sparse IDs, 384–1,536 MiB, STANDARD and QR, fragmentation and high RAM. The tenth boot is the historical Occupied refusal. Zero differences across 37,748,736 automatic terminal pixels. Virtual GOP chose 2048 × 2048. The three comparison images request test resolutions, including two at 1920 × 1080 with the same ELF. |
| QR and storage | Three independent reconstructions of 13 pages and 6,166 bytes each. USB/SATA/NVMe counters stable from nova_start to terminal, zero writes, empty passive network captures. Firmware had already read 4,608 SATA bytes on STANDARD. Physical I/O remains unmeasured. [Traces](traces.zip) |
| Darwin ARM64 and Rosetta x86_64 | Per target, C EFI checks, 40 Rust handoff/MMIO/display/register/path/walker tests and two console tests including nine geometries in both colour orders, stride guards, pagination, accents and caret. ABI check passed with 48 selectors. |
| ArmVirt GICv2 | Four rendezvous at 1/2/4/8, masks 1/3/15/255, protected code on the AArch64 regression kernel. |
| Isolated Q35 Ethernet | Separate active kernel, 12 profiles including 17 exchanges and 34 frames in one incarnation, 38 remappings in the suite, DMA/IRQ faults, driver loss, withdrawal, quarantine and storage witnesses. Replay rejects all 17 independently altered responses. Two Ring 3 drivers exercised on a model. Per host, 13 driver, 51 service and 14 TCP tests. 14 Python bench checks. [Captures](ethernet.zip) · [Actors](acteurs.json) |

Input raster tests use the console code on host buffers. Full historical interactive 6D/6E campaigns, AArch64 GICv3 DMA, UTM and active Secure Boot fall outside this targeted matrix. Each campaign used the shared lock and a temporary inactive store checked around each boot and then removed. Original hashes were checked. Reproduction notes include corrected tooling errors.

## Next physical decision

Only after approval, verify the source hash and identify the dedicated same-capacity medium. On each PC record the choice before running STANDARD once and QR once. Photograph the terminal or R02. Record any EFI/PI lines, first obstacle, each DRHD, driver count, shutdown and completed or omitted checks. Stop on anomalies, activation or a firmware change prompt. Require four passive verdicts, zero activation, expected inventories and attributable refusals. Unit admission also requires a matching decoder, exclusions, authorized reads and verified withdrawal. Four successes alone would leave MSI variability to document.
