# PCIe attribution and independent collection

[Report](README.en.md) · [Analyse française](attribution.fr.md) · [Sources and masks](references.md) · [Inventory and raw observations](population.md) · [Differential](hotes-bar.json)

## Why the Dynabook stopped earlier

The [three-reader replay](../../../boot/preparation-a8/comparer_dpc.py) compiles the same caller for Darwin ARM64 and x86_64. [fab25cc7.txt](../../../boot/preparation-a8/rejeu_bar/fab25cc7.txt) records the photographed words. The previous inventory associates 0000:00:07.0 with 8086:9a23, class 060400, revision 01. Admission checks live identity again. The incoming link, PCI Express Flags 0042, remaining page contents and VC body are simulated.

| Reader | +a04 reads | 9a23, +a00 = 0001001d, +a04 = 00000020 | Separate NVMe VC test |
|---|---:|---|---|
| main 7d7e9ea8 | 0 | reserves only three DPC words and proceeds | unknown type |
| previous candidate 61d670d5 | 1 | refuses zero RP log size | simulated geometry accepted |
| current | 4 | excludes an opaque suffix under the conditions below | simulated geometry accepted |

Commit `db71f4fa` changed handling of capabilities next to VC. Bus traversal encounters the port before NVMe 58:00.0. The new length check therefore stopped the previous reader before it reached VC. The photos cannot establish the real VC body or successor at +260. Both still need a hardware observation. This explanation requires no assumed BIOS change.

## Narrow DPC proof

In [extensions.rs](../../../boot/preparation-a8/extensions.rs), version 1 describes PCIe configuration within one 4 KiB function. The photographed word includes capability and control. Bit 5 declares RP extensions. Bits 11 through 8 are zero. Without FLIT support the reader requires reserved bit 13 clear. With support (PCI Express Capabilities bit 15), bit 13 supplies size bit 4. Current link status does not decide that interpretation. The reader refuses FLIT RP log geometry. Without RP extensions it rejects a nonzero size. For ordinary non-FLIT RP it reserves through +20h plus 4 × N bytes for 4 through 9 words.

Linux identifies affected ports including 9a23 and uses four words for dumping. Actual hardware size is unproven. NovaOS preserves the zero. The only exceptional geometry path requires all of the following together. A non-FLIT PCIe v2 Root Port, bridge header, matching identity, class and revision, a unique DPC v1 at +a00, stable raw word 00000020 and terminal link. The offset is function-relative. Machine model and BDF confer no authority.

1. Even the maximum conventional log fits. The reader excludes all of [a00,1000), including holes. One occupancy bitmap covers headers, bodies, links, backwards jumps and deferred tables across the entire chain. A prior table overlapping the suffix, a cycle or an intersection vetoes the view. A read filter also denies +a08 onward on this identity, even if a false link occurs before DPC.
2. Standardized fields beyond control hold status, source, error containment information and logs. Captured addresses describe prior transactions. No BAR window, CPU route, domain or DRHD computation takes these fields as input. Actual log size is absent from resource calculations. Port health, DPC events, recovery, DMA authority and link activation remain unknown.
3. Each pass checks the port and both raw words again. Inventory repeats the chain and compares views between passes before other apertures. No status or log reads, acknowledgements or configuration writes. Other inconsistent sizes, mismatched identity, truncation, unstable reads or lost ownership evidence veto admission. The argument depends on standardized DPC semantics and cannot be applied to a vendor payload.

## MSI and VSEC

Prior data match 01:00.0 to 10de:139b A2. Headers +600 = 9001000b and +604 = 02410001 specify ID 1, revision 1, length 36, exclusive end +624 and link +900. The reader bounds and rereads both headers. The [GM107 masks](references.md) describe driver save/restore and a configuration mirror in BAR0. They leave passive read effects and decoding unknown. The explicit refusal is `VSEC NVIDIA | effets et ressources GM107 non prouves`. The reader never follows the body, that link to +900, private pointers or the mirror. The optional EFI probe also stops at insufficiently proven nonterminal DPC/VSEC/DVSEC links.

Lifting this veto requires a GM107 A2 definition covering every word and gap, read effects without GPU ownership and any enables, bases, lengths, translations, aliases or exclusions. Alternatively, a documented guarantee of independence from relevant decoding could allow an opaque body if its bounds and the complete chain were independently established. More boots alone cannot supply that contract.

## Failure boundaries and optical records

The [reader](../../../boot/preparation-a8/ressources_natives.rs) distinguishes complete views, rejected functions and traversal failure. The [kernel path](../../../kernel/src/memory/mmio_passif.rs) checks the expected population, route, exclusions and temporary RO/NX/UC mapping. It removes each page before the next. A local failure retains the first inventory veto. Continuing requires stable identity and conventional routing, two corroborations of BAR and window ownership and proven teardown. A rejected bridge keeps its window reserved against overlaps and prunes its descendants. Before changing buses after a refusal, the reader rechecks the root and established ancestors. Siblings cannot infer MFVC from a rejected function zero. Losing the root, necessary title, route, tracking memory or teardown proof stops dependent collection. Later success cannot restore admission. These records grant no DRHD, driver or network authority.

The [producer](../../../boot/preparation-a8/annexe_optique.rs) appends RAM observations to the existing optional QR stream. NVP1, NVPCID01, 480-byte chunks and SHA-256 remain. The total length changes only on success. Restoring the previous length recovers the EFI prefix. The [decoder](../../../boot/collecte-pci/relire.py) also reads earlier reports. The appendix describes one boot. Its checksum detects transfer errors and provides no origin authentication.

* Type 12 revision 1 records the EFI boundary, counts, teardown, uncertainty, veto and possible traversal stop.
* Type 13 records each expected BDF, EFI identity/class, local outcome, reason and actually read offset/value pairs. No gap scan. Distinct observations of a word are retained within the pass. Missing observations convey no value. Global interruption may leave only the reason and last attempted position.
* Type 14 records each available DRHD declaration, segment, base and refusal or five passive registers. Missing declarations leave the population unknown.
* Bounds, ordering, unique functions and consistent vetoes are checked. On allocation failure or exhaustion of the existing 1 MiB + 16 optical budget, the console reports fallback to EFI alone. Missing handoff leaves coverage unknown. No additional USB transfer.

## Negative controls

[Chain tests](../../../boot/preparation-a8/rejeu_bar/confinement_dpc.rs) cross 128 FLIT support, RP extension and length combinations and instrument forbidden reads. The [population tests](../../../boot/preparation-a8/rejeu_bar/populations.rs) retain the historical fully completed model with six successful simulated reads. It omits the new NVIDIA obstacle. With the two physical words per machine overlaid, the MSI model observes all 16 functions including ALX and refuses both DRHDs. The Dynabook model observes 21 and reads four injected replies, FED91000 first, assuming the simulated port and VC. A further case injects two independent failures across 21 functions. Rejecting a bridge prunes the dependent NVMe while preserving another bus. Losing a required title on MSI stops traversal before ALX. None of these variants measures hardware.
