# MSI R05 during passive inventory

[Français](README.md) · [Qualification](qualification.md) · [Replay](reproduire.md) · [Six proposed trials](operateur.md) · [Digests](SHA256SUMS)

**Passive candidate pending MOE decision.** On Q35 with 16 GiB, the first kernel extending inventory past the PEG bridge reproduces the milestones, four APIC identifiers and masks in IMG_5721. Serial output attributes this stop to the bootstrap processor watchdog. The fix allows progress while verified MMIO withdrawals continue within the original interval. All four CPUs reach scheduling. Physical attribution still needs confirmation on MSI.

One image serves all three menu entries on both PCs. It is under `OS-archives/v025-r05-msi/novaos-passif.img` beside the repository. Size 4,005,560,320 bytes, whole-image SHA-256 `e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5`. Both builds and the archive matched byte for byte. [Sources and tools](construction.json)

## Earlier physical observations

| Machine and image | STANDARD | Compressed sheet | Raw sheet |
|---|---|---|---|
| MSI GE62 6QC, `99d5bb00` | IMG_5711, success, 16/16 functions, 996 verified removals, 0/2 DRHD | IMG_5712, 2 codes | IMG_5713, 19 codes |
| MSI, `66832332` | IMG_5721, R05 after scheduler entry | Same refusal reported by the operator | Same refusal reported by the operator |
| Dynabook TECRA A50-J, `66832332` | IMG_5718, success, 21/21 functions, 8,857 verified removals, none uncertain, zero drivers | IMG_5719, 3 codes | IMG_5720, 25 codes |

All 49 codes on the four sheets were recovered from HEIC originals, including perspective correction of Dynabook tile index 23. Both reconstructed byte streams per machine match in full. The reader checks digests and capture budget. The 32 bridge and 27 GPU words on MSI match the lab fixture. Originals and raw contents remain private. The operator supplied the image-to-machine association. Media readback and Windows return were unreported. [Report sizes and hashes](releves.txt)

## Locating the regression

The last working MSI image was `99d5bb00` (guest source `11c871f0`, evidence `ccd78628`). The **first guest change exposing the timeout** was [5ed7763d](https://github.com/NaviStorm/NovaOS/commit/5ed7763da0ae53bf3a82e5e6f6cda0a43cb09c06). It introduced the isolated graphics bridge path. Commits `6b421598`, `ed80beb3` and `98073889` subsequently changed tooling or documentation. The last identifies the failing release `66832332`. Both archived images were read back in full. The failing kernel rebuilt exactly. The earlier rebuild had identical executable text and differences confined to 14 nested executables. All 35 inspected ELF occurrences matched between the two original images. [Comparison](comparaison-elf.json)

The scheduler milestone precedes `Stage::Bsp`, boot identity and A8 capture. AP launch, rendezvous and LAPIC calibration come later. Masks 1/1/0/0 describe a single BSP during capture. Hardware reported IDs 0, 2, 4 and 6. All three modes share that path before AP launch. The historical R05 screen covers timeouts, panics and other stops after scheduler entry. [Boot order](../../../kernel/src/main.rs) · [Shutdown](../../../kernel/src/smp.rs)

The global veto previously ended the MSI path at the VSEC. The separate CPU read decision allows further work when bridge windows, routing, exclusions and repeated observations agree. Every new observation pays for CPU page table alias checks, temporary read-only, NX, UC mapping and verified removal. Cost depends on page table shape and visit count. The watchdog from `e4634817` timed the entire stage from a single reference. Capture has preceded AP startup since `75cc2aff`. A BSP interrupt could therefore report an SMP timeout while the inventory continued to progress. The watchdog defect predates its trigger. Earlier tests exercised the PEG in memory and interrupts on the short Q35 path separately. They missed the combined cost of real mapping and the extended path.

### Timing and attribution limits

IMG_5711 reports inclusive microseconds of 3,394,721 for PCI, 3,392,417 for alias checks, 170 for exclusions, 889 for mapping and 831 for removal. These intervals overlap. Alias checks account for 99.93% of PCI time on that run. At the historical MSI TSC rate of 2,304,004,928 Hz, 2³⁵ ticks take 14.913 seconds. Extrapolating the mean alias cost alone to 4,999 withdrawals gives 17.027 seconds. This is a projection. Visit count, GPU word +900, DRHD contents, page tables, interrupt delivery and actual frequency on the failed boot are unknown.

The operator estimates **one to two seconds** from the milestone to R05. If that timing and clock rate hold, ordinary expiry cannot fully explain IMG_5721. The photograph lacks a cycle count and shutdown reason. Dynabook succeeds with more withdrawals, so count alone cannot predict expiry. A fault, panic or counter anomaly on MSI remains possible. Success without a timing witness leaves this question open.

### Correction and controls

The [BSP progress tracker](../../../kernel/src/suivi_inventaire.rs) credits a successful read and a distinct verified withdrawal after releasing the heap lock. With local interrupts guarded, expiry is checked before credit. Initial threshold, calibrated deadline, SMP launch and resource checks are preserved. Finite traversal bounds the visits. Waiting, repeating, failing or uncertain removal cannot renew an expired interval. A frozen CPU with interrupts masked can also stop software diagnostics.

The witness records the first real BSP timer interrupt reaching the old deadline in the main task. Collect the line, cycle count and withdrawal in STANDARD. On early shutdown the allocation-free display attempts to show reason, cycles, withdrawal and, where available, PC or panic location. Crossing the former limit establishes what the old calculation would decide at that instant on the new run. Retrospective attribution to IMG_5721 still requires consistent path and timing evidence.

The triggering commit preserved timer setup, AP launch and stack selection. STANDARD and raw QR use a 64 KiB main stack. Compressed QR uses 192 KiB. All three failed. Counting prologues of `main_thread` and `capturer` with `llvm-objdump -dC` on successive rebuilt ELFs gives 5,648 + 6,016, 6,080 + 6,240 and 5,808 + 6,240 bytes including return addresses. These frames alone cannot bound nested calls or interrupts. Stack checks and the [heap re-entry detector](../../../boot/preparation-a8/garde_tas.rs) cover exercised paths. No exhaustion or re-entry was observed there. Actual stack and heap measurements from the failed boot are unavailable.

The [permanent test](../../../boot/preparation-a8/suivi_inventaire_tests.rs) covers progress, duplicate and reversed numbers, exact expiry, missing interrupts between withdrawals, counter wrap and leaving the stage. Its minimal loop uses 4,998 credits. The [three-revision replay](horloge.py) exercises the actual PCI reader and watchdog with 996 then 4,999 withdrawals on a simulated bus. A synthetic interrupt follows each withdrawal, charging either one cycle or 7,847,535 cycles inferred from the photo. The short path keeps its veto. At higher cost the triggering revision stops at withdrawal 4,379 with “delai SMP”. The fix completes both simulated reads and keeps the device veto. All twelve outcomes agree on native Darwin ARM64 and Rosetta x86_64. [Measurements](horloge-finale.txt)

## Physical decision

The [Q35 comparison](qualification.md) reproduces the watchdog defect and verifies the correction. MOE approval is requested for all three modes per PC, including the STANDARD IRQ witness on MSI. Verify all four Dynabook reads. Integration awaits physical validation, causal review and MOE decision. A8 closed. [Procedure](operateur.md)
