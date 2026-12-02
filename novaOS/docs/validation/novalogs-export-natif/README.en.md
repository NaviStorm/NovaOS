# NOVALOGS · diagnostic export after ExitBootServices

**Decision, 2 December 2026.** The same x86_64 lab image reached its diagnostic verdict and QR fallback on Q35 boots. The five-file writer, sector confinement, interrupted slots and offline recovery on macOS were exercised with synthetic data. A full five-file write originating from the running guest remains unqualified. The 6C post-EBS receipt grants 3,584 bytes. Use of the historical lab signer for the new format and its extents requires an MOE decision. The 4,005,560,320-byte candidate for the two PCs remains conditional. Physical Ethernet A8 remains closed. [Français](README.md) · [Reproduction and recovery](reproduire.md)

## When an export may be attempted

| Stage | Available evidence | Decision |
|---|---|---|
| Before ExitBootServices | The first EFI has its Loaded Image DeviceHandle. Device Path relates the load path to USB and controller nodes. Block I/O reports MediaId, geometry and FlushBlocks. | The diagnostic requests no writable firmware volume. These protocols alone establish neither exclusive ownership of xHCI rings, DMA permissions nor media continuity through a disconnect. Kernel diagnostics are generated later. |
| After ExitBootServices | The instrumented Q35 supervisor observes VM, actual boot device, USB port, route and LUN, EFI and kernel loading, VT-d tables, loans and the last completed firmware BOT command. | The kernel requires a fresh dedicated receipt before accessing xHCI registers. It displays the reason for refusal and falls back to QR when the handoff is unavailable. The path makes no Boot Services calls. This evidence is unavailable on the physical PCs. |

Labels, both GUIDs, file paths, serial numbers and fingerprints can be duplicated. The lab requires one attributable device, an uninterrupted USB load path, absence of reconnect and an exclusively held regular file. Loss of ownership requires a new admission. [UEFI Loaded Image](https://uefi.org/specs/UEFI/2.10/09_Protocols_EFI_Loaded_Image.html) · [UEFI Media Access](https://uefi.org/specs/UEFI/2.11/13_Protocols_Media_Access.html) · [Historical 6C handoff](../../live-noyau-6c.md)

## Writer and data

The explicit `novalogs-diagnostic-q35` profile collects during the existing read window and attempts publication automatically once hardware inventory has finished. The producer passes report, journal and collection bytes. The broker selects the five extents. The transport checks bounds, epoch, port, command completion, permissions and the table identity. A separate NBD guardian enforces a second boundary outside the VM. Ethernet driver identification runs in Ring 3. The early storage broker and transport reuse the kernel 6C path. A USB service isolated in Ring 3 on physical hardware still requires qualification.

BOOT0001 through BOOT0008 each have the following fixed FAT capacities. The manifest records logical lengths for recovery.

| File | Capacity | Payload |
|---|---:|---|
| RAPPORT.JSON | 32,768 bytes | Campaign and source versions, image SHA-256, boot epoch, architecture, CPU, APIC, kernel events, passive inventory verdict, available ACPI DMAR/MCFG/APIC/HPET and documented EFI memory descriptor fields. |
| JOURNAL.TXT | 65,536 bytes | Actual RAM console inventory, CPU/SMP, PCIEXBAR/MCHBAR, ECAM, VT-d/DRHD and MMIO, PCIe capabilities, detected drivers, errors and verdict. |
| COLLECTE.BIN | 2,049 sectors of 512 bytes | NVPCID01 PCI/UEFI records and raw resource descriptors. Logical limit is 1 MiB + 16 bytes. |
| MANIFEST.JSON | 2,048 bytes | Format, BOOT directory, session and three logical payload lengths. |
| SHA256SUMS | 512 bytes | Final marker with SHA-256 of the three logical payloads and their manifest. |

Missing tables and memory maps are explicit. The console records denied reads and their reasons. Full service logs and an authenticated UTC clock are unavailable. Firmware memory descriptor padding is excluded. No disk contents, password buffers or private keys are requested. Future OEM collections belong in private archives. Checksums detect corruption and incomplete publication. Someone able to rewrite all files can recompute them.

## Authority, durability and revocation

- The historical 6C signing domain retains its three-file layout. The v2 lab verifier requires a distinct Ed25519 domain, fresh kernel challenge, boot epoch, VM and media instance, component digests, DMA tables/loans, expiry and one slot. The 5Q receipt grants firmware read authority. The instrumented boot exercised an absent write receipt.
- The image builder preallocates all files, FAT copies, directories and GPT structures. Before reservation the independent guardian checks these, immutable ranges and all previous slots. It skips partially written slots, refuses invalid sealed reports or a full volume and rejects an already published boot epoch.
- For each chunk of at most 2,048 bytes the native transport uses WRITE(10), range-limited SYNCHRONIZE CACHE(10), READ(10) and an exact comparison. It publishes the marker last. A lost response after marker submission leaves the outcome uncertain until reread. Inventory and persistence have independent verdicts.
- Inherited rings never wrap. Available TRBs, mapped-page boundaries, event capacity and outstanding tag space determine the budget checked before the first WRITE. Pages remain pinned. Errors, reconnection or loss of isolation quarantine uncertain resources. Reuse by another owner requires separate drain and invalidation evidence. No new interrupt or internal storage rights are granted.

## Results

| Check | Observation |
|---|---|
| Standard Q35, one USB device, then a clone with identical label and GUIDs | Two real boots. Passive verdict OK, persistence refused, 12 QR pages each. Zero USB bytes written. Firmware read 4,608 bytes from the internal witness before kernel entry. From nova_start to terminal, zero internal I/O. [Counters and OVMF checks](resultats-q35.json) |
| Signing authority | Two additional refusal boots supplied an authentic archived 6C receipt and a v2 envelope with the current challenge and an invalid signature. Both refused export before opening the transport and displayed QR. [Rejected receipts](refus-recus.json) |
| Optical fallback after write refusal | QMP captured every page of another boot. Vision on macOS decoded the displayed pixels. The 12 QR codes reconstructed the exact 5,574 bytes independently read by the debugger at nova_start. [Decoded pages](pages-qr-q35.txt) · [Measurements](resultats-optique.json) |
| Instrumented Q35 with xHCI, VT-d, SATA and NVMe | Same image. USB load and EBS succeeded. A total of 2,393 firmware transactions were submitted and completed. Controller halted at handoff. Stable tables, unchanged SATA/NVMe witnesses, zero internal I/O, zero USB writes, 11 QR pages. This bench had no matching Ring 3 Ethernet driver, reported as a passive diagnostic refusal. [VT-d witness](temoin-vtd.json) · [Console](console-q35.txt) |
| Post-EBS rejection on instrumented Q35 | Five additional boots exercised hot-added duplicate media, substitution on the same USB port, read-only media, missing NOVALOGS and a damaged FAT volume. No write receipt issued, zero bytes written, history and internal witnesses intact. [Five negative runs](refus-q35.json) |
| Host Rust producer with qemu-io over NBD | Eight reports, each containing a 14,968-byte collection. Twelve writes, twelve flushes and twelve reads per report. Each report wrote 18,944 bytes in 17.1–28.5 ms on this bench. Ninth reservation refused. Two FAT readers recovered the files. All 71,303,168 media bytes were covered by the comparison. [Writes and timings](resultats-media.json) · [Exact chunks](depots-qemu-io.zip) |
| Faults on a disposable disk with one previous report | Eleven qemu-io cases exercise writes to GPT, a previous report, a different BOOT, read-only media, expiry, revocation, premature marker, failed flush or reread and client interruption. The previous report retained its digest throughout. Four partially written slots were classified as interrupted. [Results and image digests](resultats-pannes.json) |
| Independent checks | Darwin ARM64 and x86_64 under Rosetta passed 17 Python and 3 Rust tests per architecture. The Rust loops cover 20 injected failures and 8 refusals before writing. Six GPT/FAT changes were rejected, including a removed NOVALOGS partition with valid CRCs on both GPTs. macOS CLI validation of one report took 0.03 s and 18,006,016 bytes peak RSS. Standard Q35 console used 2,185 of 4,096 reserved bytes, protected Q35 used 1,833 of 2,048. Native full-export latency remains unmeasured. |
| Historical evidence | Verified historical 5N evidence (20 boots, 24 files). Independently checked 28 archived 6C boots including the native three-file write, reconnection, substitution and power loss. The standalone macOS tool verifies, extracts and analyzes without requiring a repository checkout. [Download the reader](novalogs.pyz). The new reader accepted seven valid historical reports and identified the interrupted one. The ABI registry retains its 48 operations and its generated files pass validation. [6C evidence](../live-noyau-6c/qualification-native.zip) |

The 68 MiB lab image was reproduced in two directories from the same prepared Limine source. The complete files matched byte for byte. Image SHA-256 `a4fac80fe582fa03aca297258e08340f3ee31c232d87878dca4802ca73686964`. PE SHA-256 `2e5d08066aa860568424d265ee6432ead2cbf8572169e534e7cd6b8c3cd20dc5`. Kernel SHA-256 `6a16f0523da77da258dd194e5c6996c3aa095d7709744999aa61eae538ae1c20`.

**Regression coverage.** The runs exercised the 8 × 8 console, PCI collector, QR, single-CPU xAPIC and x2APIC and Ring 3 Ethernet identification. Historical SMT/SMP, ArmVirt GICv2, ICMP on 82574L, nsh and netctl campaigns were not rerun. The new backend is gated to x86_64 Q35. The FAT32 fix handles the 13 UTF-16 code units of MANIFEST.JSON. The older writer added a terminator to an already full directory entry, shifting the following entry. A test checks the exact 32-byte entry and a separate FAT implementation confirmed the name.

**Decision for the MOE.** Approve or decline signing v2 receipts for one blank BOOT slot per isolated Q35 run. With approval, one boot must demonstrate full guest-generated contents, observed BOT commands, correct reread and controller halt. Physical MSI or Dynabook admission additionally requires a handoff authority independent of the lab, proof of exclusive post-EBS USB ownership and DMA/interrupt domains, and qualification of the device's cache flush. The earlier video recordings remain partial evidence. No physical test was performed.
