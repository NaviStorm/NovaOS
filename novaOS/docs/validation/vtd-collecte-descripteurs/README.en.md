# Passive acquisition of UEFI PCI descriptors · 2 December 2026

**Decision requested.** Seek owner approval for one passive optical capture on each PC. The common candidate returns a machine-readable record to the Mac. Q35 exercised the complete optical path. Native writes to NOVALOGS and active physical Ethernet remain closed. [Operator instructions](operateur.md) · [Français](README.md)

## Physical observations available at intake

The previous image `43e0dd72f4a46e1123e4cb74caf76813839e8e1d8728377ed43e03ccc76fd7a6` rejected a root list on the MSI at step 8 (reason 5, contradictory interval) and a BAR list on the Dynabook at step 16 (reason 8, expected resource absent). Both firmware calls returned EFI_SUCCESS. At intake there were no physical list bytes that could establish the underlying cause. The permanent register records both passive verdicts, zero active drivers, SMP and APIC measurements, and the unverified post-write medium digest and return to Windows. The reference normalizer is the one from `63207e4d`. [Physical register](../qualifications-demarrage.md)

## Acquisition and wire format

The first Limine EFI records the failing admission list while the original buffer is still available. A separate pass before ExitBootServices enumerates Root Bridge I/O and PCI I/O handles. It records each root segment and Configuration result, each function's BDF, the parent root resolved through its device path, and the 16 DWORDs of its standard PCI header. This includes PCI identifiers, revision, low and high BAR registers and bridge window registers. Each applicable GetBarAttributes index (six for type 0 or two for type 1) is queried independently. The protocol index and a candidate configuration offset are recorded separately. A 64-bit association can be checked against both register halves and the descriptor address. An unavailable DWORD remains unknown.

The `NVPCID01` diagnostic handoff is independent of the `NVPCIR02` admission decision. The kernel copies the record into its own memory before releasing loader memory. The diagnostic uses the existing framebuffer and restores its text journal after the final QR before halting. It requires no additional driver or MMIO/DMA grant. Pre-EBS reads use firmware services whose indirect effects on actual PCs remain unmeasured.

| Little-endian structure | Contents |
|---|---|
| 16-byte header | ASCII NVPCID01, total length u32 and partial-record flag u32 when the collection budget is exhausted. |
| 16-byte record header + payload | Type u8, flag/reason u8, index u16, payload size u32, EFI status u64 and original bytes. |
| Types 1, 2, 7, 10 | Enumeration, root, function (segment/bus/device/function) and parent-root ordinal. Ordinals apply to this boot. |
| Types 3, 8 | Configuration or GetBarAttributes call and its status, PCI configuration register reads keyed by offset. A BAR call's candidate offset may be FFFFFFFF (unknown). |
| Types 4, 5, 6 | Raw descriptor and normalizer reason, End Tag with checksum, or local refusal with the safely readable prefix. |
| Types 9, 11 | Original 136-byte diagnostic with product model, step, BDF, reason, status, PCIEXBAR and MCHBAR. When present, a first-refusal marker introduces the bytes seen during admission. |
| QR and JSON | NVP1 pages carry up to 480 bytes, the full stream's SHA-256, zero-based index, count and hexadecimal data. The NovaOS/PCI/1 JSON preserves every record and adds decoded ACPI fields, BARs and bridge registers per function. It round-trips to the original bytes. |

The EFI memory map and a 1 MiB diagnostic TLV budget bound reads. The protocols do not report the allocation size for a returned list. The collector copies known fixed-size formats and End Tags completely. An unknown shape, truncation or contradictory length yields only the safe header prefix and the pass continues on independent resources. Scope is limited to functions exposed by the firmware. Unknown PCI header types retain their registers and statuses. Partial lists and an exhausted budget must be reported during analysis. Raw translations, bases, limits, granularity, flags, registers and parent ordinals support offline comparisons. [Collector](../../../boot/preparation-a8/collecte_pci.h) · [Decoder and replay](../../../boot/collecte-pci)

## Q35 x86_64 results, Secure Boot off

| Test | Independent observation |
|---|---|
| 1 vCPU, one root | 8 functions, 128 register reads, 49 resource calls, 16 descriptors and 13 terminated lists. Twelve QR pages returned exactly the 5,574 bytes read from guest memory at kernel entry. |
| 4 vCPU, two roots | Hex buses 00 and 40, 10 functions, 160 reads, 58 calls, 19 descriptors and 15 terminated lists. Fifteen pages returned 6,776 bytes. The guard rejected bridge 0000:40:00.0 at step 12, withholding ECAM/DRHD access. Acquisition still included the second root and its functions. All four CPUs reached HLT. |
| Separate fixture image | The test EFI exercised a truncated descriptor, unknown format, empty list, contradictory interval, budget overflow, injected EFI error and a memory descriptor above 4 GiB. The RAM marker reported success. The verifier compares all four 82574L BARs with QMP and the 64-bit xHCI BAR (base 0x800000000) with the EFI descriptor. The ordinary candidate also captured actual EFI_UNSUPPORTED statuses for unavailable BARs. |
| Optical recovery on macOS | Vision decoded independent Q35 pixels for both topologies and an H.264 recording of the single-CPU case. Digest and byte comparisons with guest RAM passed. The assembler accepts reordered pages and identical duplicates. Missing, mixed, contradictory and damaged pages fail. C replay reproduced reasons 5 and 8 on two **synthetic** lists. |
| EFI entry to halt | Six SATA reads (4,608 bytes) had occurred before EFI entry. Read/write/FLUSH counters stayed constant until HLT. Zero SetVariable calls. Two equal-value 0x7 xHCI PCI command writes occurred within the firmware's ExitBootServices call. Zero observed VT-d writes. The evidence retains the raw PCI write counter. |
| Host coverage and ABI | Darwin native ARM64 and Rosetta x86_64 tests covered EFI resources, mixed BARs, refusal paths, GOP/EDID, handoff, MMIO and rendering. The 48 ABI selectors are unchanged. All 15 firmware-store checks, including development runs, verified the trust databases. The temporary copy was removed, originals verified and lock released. |

Three bench checks affected interpretation. The debugger must read the handed-off bytes through the kernel's physical-memory mapping at nova_start. The second bridge must belong to the intended root on hexadecimal bus 40. The expected negative result there is refusal of ECAM while acquisition continues. Page hashes establish transfer integrity and completeness. They do not authenticate the firmware or machine. [Synthetic evidence](preuves-q35.zip) · [Checksums](SHA256SUMS)

## NOVALOGS and the physical boundary

The host witness opens and locks the ordinary image file before VM startup. Only a read-only descriptor is passed to QEMU. QMP identifies the boot file descriptor set, USB device and port. A distinct USB medium and SATA disk act as witnesses. After verified shutdown the exporter checks file identity, expected full-image hash, GPT and preallocated FAT32 extents. It writes BOOT0001/rapport.json (2,048 bytes with zlib/Base64 and SHA-256), JOURNAL.TXT (1,024) and finally VALIDES.SHA (512). Each write is synchronized and read back. Every byte outside these 3,584 bytes, including NOVAOS, compared equal. The other USB file was refused and its digest stayed unchanged. The SATA witness was intact. The JSON read back from FAT on the Mac decoded to the original guest bytes. This qualification covers a pristine reference image and a payload that fits one slot. Larger reports require optical recovery or a separately approved format.

**Proposed future native path.** Link first-EFI boot origin, controller, port, route, LUN and media incarnation to an exclusive lease maintained after ExitBootServices. A label or GUID can be cloned. Check medium geometry, ranges and contents before writing. Restrict commands and DMA to dedicated pages and the three extents of one free slot. Publish the seal after FLUSH and readback. Protect older slots, demonstrate drainage and revocation, reject ambiguous reconnects and quarantine uncertain resources. Power loss, full media and attempts to reach a different device need separate physical-broker qualification and owner/engineering approval. The host witness grants no EFI or kernel storage lease.

**Delivered candidate** · 4,005,560,320 bytes · SHA-256 `8f4cdc1adb67b98208c2fe38527bdcadb2b90830e24187b769d414e99de02a94`. The compact distribution reconstructs exactly the file for this geometry. Testing the candidate on the two PCs requires a separate decision. Keep OEM records and recordings in private archives. Review confidentiality and redistribution rights before any publication. [Compact image](collecte-pci-68mio.img.gz) · [Operator and reproduction instructions](operateur.md)
