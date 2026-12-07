# Passive Ethernet broker qualification · 7 December 2026

[Français](physique.md) · [Digests and results](preuves-physiques.json) · [Private replay and Git readiness](relecture-physique.md) · [Lab qualification](README.en.md)

**Six successful boots and 53 of 53 QR frames verified.** No unexpected refusal or visible regression on these paths. Both laptops meet the boot prerequisite. Integration awaits an MOE decision. Physical A8 remains closed.

| Reference | Identity |
|---|---|
| Candidate tested | `0d1b245bfd59998d99d16daa89219ca4416ad103` |
| Image sources | `abd6ed0639f36eca99e6272cb21b9a8ff5b7a616` |
| SHA-256 of the 4,005,560,320 bytes reread from the archive | `965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b` |

## Physical evidence

| Laptop | STANDARD | Zstd QR | Raw QR | PCI | DRHD read | Verified / uncertain withdrawals |
|---|---|---|---|---:|---:|---:|
| Dynabook TECRA A50-J | 5735 | 5736 · 3/3 | 5737 · 26/26 | 21/21 | 4/4 | 8,860 / 0 |
| MSI GE62 6QC | 5738 | 5739 · 3/3 | 5740 · 21/21 | 16/16 | 2/2 | 4,999 / 0 |

Numbers identify the original IMG_….HEIC files. Both STANDARD screens show passive success, zero active drivers and no DMA loan. QR footers corroborate the successes reported by MOA. The start of the verdict is cropped in 5739. The QR records confirm denial of activation on both machines. Withdrawal counts come from the reports and the STANDARD displays where visible. They do not count MAC reads.

| Laptop | Zstd → NVPCID01 bytes | Shared SHA-256 of both reconstructions |
|---|---:|---|
| Dynabook | 5,168 → 20,768 | `73e35283b168a5e75f555bc0070eade0e7d56d6a984c0dede63d3604a7c49e23` |
| MSI | 4,231 → 16,369 | `3f7edcfead95ccf2adcff815226bb607e4474f0e4e259b36e0412f64733bf925` |

Each panel has a complete set of unique indices. Sizes, NVP2 headers, embedded report digests and structure validate without source budget exhaustion. Raw and decompressed bytes match exactly per laptop. The manifest records computed hashes of frames, stream, report and EFI prefix. These checks establish reconstruction integrity. MOA associates the photographs with the image. Stick identity, full physical readback and return to Windows were not reported. All six photos, pages and full reports remain private.

## Dynabook · scope of PI code 4097

The reconstructed EFI prefix matches the [previous physical candidate](../v025-remise-ethernet/physical.md). Only the type 17 Ethernet handoff changes among 660 records. Two lines account for the five-byte reduction with adjusted framing. Holder 1 becomes 4097 and the refusal changes from an occupied or incompatible PI resource to a missing exclusive delegation. Recorded VT-d registers and geometry are unchanged.

**4097 is a NovaOS provenance classification.** The [classifier added in b88e4675](https://github.com/NaviStorm/NovaOS/commit/b88e4675f8a248401091325a826bb256fd554bba) explains the change without assuming a firmware or owner change. The earlier 1 indicated an ImageHandle without a DeviceHandle. Decimal 4097 (`0x1001`, `NOVA_PI_FENETRE_PONT`) retains that presence and identifies the producer role. It conveys no process ID, signed image identity or authority over the controller or its VT-d root.

1. Before ExitBootServices, [nova_titulaire_pi and its checks](../../../boot/preparation-a8/ressources_mmio.h#L465) require a recognised host, a unique root, a zero-translation producer window matching the entire type 3 GCD extent and a corroborated ECAM route. Descriptors are checked at both ends and the base is reread.
2. The loader checks the loaded image protocol and full boot-services coverage without gaps, overlaps, Runtime attributes or read protection. It associates four parent allocation entries and bridge Configuration, Pci.Read and Mem.Read with the same image. A simultaneous DXE core and bridge match fails. The report retains the outcome. It lacks the handles and code pointers needed to repeat those checks independently. The unknown image shown for ECAM at C0000000 concerns a different range.
3. For I219-V13 `0000:00:1f.6`, the root produces `[0x6A000000,0x84420000)`. BAR0 occupies exactly the final 128 KiB `[0x84400000,0x84420000)`, 32 pages of 4 KiB. Translation is zero, PI attribute 1, capabilities `0xc300000000026001`. The [native tree](../../../boot/preparation-a8/arbre_pci.rs) and preliminary route and exclusion checks reach the claim request. PCI command `0006` includes existing BME. NovaOS infers no loan from this.
4. The [passive profile](../../../kernel/src/memory/mac_passif.rs#L43) explicitly passes `None`. The [refusal before opening](../../../kernel/src/memory/mac_passif.rs#L229) therefore precedes full claim validation, the walk of 32 pages and the first MAC read. Code 4097 satisfies one expected [parent predicate](../../../kernel/src/memory/delegation_mac.rs#L127). The complete check has yet to pass physically. The revised order of checks also contributes to the new refusal. No BAR relocation was observed.

**Next condition.** During the same boot, the privileged authority must exclude competing users and maintain a single-use claim bound to the final EFI map, producer, generation and child. The native path can independently establish termination of boot producer rights, successful exit, exclusion of persistent agents, continuous memory protection and exclusive routing/cache attributes. It must recheck these during access. Once the entire child is validated, only the [eight specified registers](../../../user/ethernet-pci/lecture_bornee.rs#L50) on pages 84400000 and 84405000 qualify for a temporary RO/NX/UC CPU claim. [Model cases 00 and 20](../v025-courtier-ethernet/delegation.txt) illustrate this step. Another photograph of the same classification cannot establish exclusivity.

DMA and IRQ handoff remains independent. On FED91000, GSTS `40000000` indicates RTPS set with TES inactive. The inherited root is present, its owner unknown and replacement prohibited. The passive path preserves it without following its tables. This provides neither an independent content check nor drain evidence. Outstanding requirements include protecting the unit's 18 functions, storage and interrupt routes, controlling aliases, MAC/PHY agents and in-flight traffic, and qualifying revocation. Zero FSTS is a point observation.

## MSI · veto and R05 regression

All 514 records and the entire report equal the previous sample. Both DRHD units remain readable. Port 00:1c.3 reports ACS CAP/CTL `000f/0000`. GM107 VSEC effects, aliases and peer paths remain insufficiently controlled. The veto on ALX BAR0 reads and activation remains justified.

IMG_5738 shows the old threshold crossed on IRQ at **34,364,028,320 cycles**, last withdrawal **4,365**, followed by 4,999 verified withdrawals and terminal success. Only STANDARD supplies this measurement. It proves progress beyond the threshold without establishing the original incident's wall time. No terminal R02 or R05 is visible across the six runs.

## SMP and limits

The [launch path](../../../kernel/src/main.rs#L147) and [pre-Ring 3 guard](../../../kernel/src/admission_a8.rs#L1105) require all discovered CPUs online, calibration stage 5, error 0 and at least two local IRQs. The subsequent parking request waits for the online mask to return to 1. Under the stated image identity, successful completion implies these checks passed.

Neither the final photos nor the QR payloads expose exact started and scheduled counters, initial ONLINE masks or IRQ counts. Historical populations of 4 and 8 would imply 000F and 00FF if unchanged. These are not measurements from this run. The passive path terminates before the [SMP worker test](../../../kernel/src/main.rs#L332). Its [ARRIVED and DONE](../../../kernel/src/sched/smp_probe.rs) masks remain unqualified here. Footer fractions describe pagination.

No new boot, image or functional development for this closure. Evidence cannot certify the absence of all physical internal I/O, a physical Ethernet exchange or active DMA/IRQ isolation. Integration and activation require separate decisions.
