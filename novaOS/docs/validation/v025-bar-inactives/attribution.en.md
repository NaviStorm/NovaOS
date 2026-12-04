# When a zero base permits further inspection

[Français](attribution.fr.md) · [Report](README.en.md) · [Technical sources](references.md) · [Machine results](hotes-bar.json)

## Failure evidence and causal limits

On image `9ea4c34f…`, the [Dynabook record](../qualifications-demarrage.md) reports both boots without R02, 167 checked removals, zero uncertain removals, zero drivers and 0/4 admitted DRHDs. Passing the CNVi check agrees with the observed words at 00:14.3 offsets 164, 168, 16C, 170 and 174 hex, respectively `0001000B 01400010 00000000 31800001 00000800`. Offset 318h fits BAR0 `603D164000 + 4000h`. The reader checks the descriptor without reading its target.

The next failure reproduces at 0000:00:15.0, 8086:A0E8, header 80h. PCI Command 0004h gives MSE=0 and BME=1. Words 00000004 and 00000000 at +10h/+14h describe a 64-bit memory BAR with a zero base. The [differential replay](../../../boot/preparation-a8/comparer_inactif.py) supplies identical inputs to `7519a841` and the current reader. The former stopped on any typed zero base before distinguishing decode and ownership evidence. It rejects all three variants. The new reader proceeds only on the stable documented variant with MSE clear and the claim retained. Enabled MSE and a missing claim now give separate reasons.

The [earlier EFI QR](../../../boot/preparation-a8/rejeu_bar/dynabook.pci) described the same function with Command 0006h, raw BAR0 `603D16F004` and resource `603D16F000 + 1000h`. Windows assigned a different address again. These observations cannot establish when or by whom a base may have been cleared. They explain why size and the prior range matter. Only the current boot's EFI handoff can supply the tested claim. A photograph from another boot cannot replace it. Earlier EFI denials remain binding.

The generic rejection appears in [a4a9094a](https://github.com/NaviStorm/NovaOS/commit/a4a9094a6086d0369de7c32775207c762195e954). This identifies the software decision. A prior physical assignment in that boot remains unproven.

## Implemented rule

| Stable observation | CPU inventory consequence |
|---|---|
| Slot absent by documented layout | Unimplemented for this profile. An unexplained zero elsewhere stays indeterminate. |
| Known type, zero base | Deny unless the narrow conditions below hold. Never map zero. |
| Assigned base, MSE=0 | Reserve the proven extent even with decoding off. |
| Assigned base, MSE=1 | Check size, path and collisions. Decode permission alone establishes no ownership. |
| Fixed resource | Require separate evidence, especially SPI. No neighbouring BAR waiver. |
| Conflict, drift, uncertain width, path or owner | Stop dependent inspection. A later favourable read cannot clear the failure. |

The [profile](../../../boot/preparation-a8/bar_passif.rs) covers visible Intel Serial IO I²C functions on segment and bus zero, D21:F0–3 A0E8–EB or D25:F0–1 A0C5–C6, class 0C8000, revisions 00/10/20, type 0. Selection uses neither PC model nor a physical address. All of the following are required.

1. Two consistent views, MSE=0, BAR0=4/0, recognised layout and capabilities, no ambiguous resize. Check allowed power descriptors without chasing pointers. The last two documented absent slots must be zero. An optional second BAR with zero words and no claim remains indeterminate in presence and cannot decode. An assigned second extent needs independent reconciliation and exclusion.
2. Retain the same boot's EFI memory claim for this BDF and register. Require exactly 4 KiB, direct, nonzero, bounded, contained by a single proven root, without another overlap or unproven translation. Keep the exclusion registry intact. No access to the previous page, sizing writes or reassignment.
3. [Reconciliation](../../../boot/preparation-a8/ressources_natives.rs) and [cross-inventory comparison](../../../kernel/src/memory/mmio_passif.rs) check observations on the path to apertures. The full command including BME matters. Drift, allocation failure, uncertain reads or removal stop progress. Discrete observations cannot detect a transient change wholly between samples.
4. The [display](../../../kernel/src/admission_a8.rs) separates EFI evidence, CPU state, MSE/BME, retained exclusion and failures. Enabled BME leaves a DMA risk. Neither CPU inspection nor zero NovaOS drivers establish device idleness, firmware drainage or interrupt isolation. No grants or activation.

## Reaching VT-d units

[Profile tests](../../../boot/preparation-a8/rejeu_bar/inactives.rs) cross claim presence, MSE and BME, second BAR, ambiguous absence, collisions, changes and translations. [Population tests](../../../boot/preparation-a8/rejeu_bar/populations.rs) cover the 37 projected functions, rejection on losing claims, fixed windows, SR-IOV, VSEC and a second simulated unassigned I²C instance at 00:15.2. Tests independently change BME, base and a descriptor between inventories. Each difference blocks further progress even after apparent recovery. Other unproven families, hidden modes, revisions and unknown capabilities retain their denials. Future observations require their own evidence.

**Augmented simulation.** Partial MSI (16) and Dynabook (21) projections were checked against available archives. Missing fields including claims needed for success are synthetic. See [original projection provenance](../v025-vsec-vtd/population.md) and additions above. After ECAM and exclusions the reader checks MCHBAR, matches decoders against DRHDs, prioritises FED91000 on these topologies, then checks VER, CAP, ECAP, GSTS and FSTS individually on 2 and 4 units. Injected values 10h, 1234h, Ah, 0, 0 exercise the reader. The simulator checks addresses actually touched, every RO/NX/UC mapping removal and no target reads of SPI, CNVi, I²C or inherited tables. This establishes no physical admission. The decisive missing evidence is the current EFI claim for 00:15.0 and stability of its CPU view.
