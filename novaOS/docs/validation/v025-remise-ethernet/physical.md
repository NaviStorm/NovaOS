# Passive hardware closeout, 6 December 2026

[Français](physique.md) · [Linux comparison](linux.en.md) · [Proposed decision](strategy.md) · [Digests](preuves-physiques.json) · [Replay](relecture-physique.md)

**The project owner confirms six successful boots with no visible regression.** The boot prerequisite for integration is satisfied. The engineering authority still decides on merging. A8 remains closed. No physical Ethernet exchange took place.

* Git `03dfee8f0aca644e2e1f4aa158b734be9ac60ec1`
* SHA-256 `2ad2632e149232cf88723e0bd3e1388b7161437a272aba1d23af9283ff9dde7f`

| PC | STANDARD | Zstd | Brut / Raw | PCIe | VT-d | Retraits / Removals |
|---|---|---|---|---|---|---|
| MSI GE62 6QC | 5728 | 5729 · 3/3 | 5730 · 21/21 | 16/16 | 2/2 | 4 999 |
| Dynabook TECRA A50-J | 5731 | 5732 · 3/3 | 5734 · 26/26 | 21/21 | 4/4 | 8 860 |

| PC | Zstd → NVPCID01 (octets / bytes) | SHA-256 NVPCID01 |
|---|---:|---|
| MSI | 4 231 → 16 369 | `3f7edcfead95ccf2adcff815226bb607e4474f0e4e259b36e0412f64733bf925` |
| Dynabook | 5 167 → 20 773 | `8e18d3b1f909de71c012ce5d9b1ee33e78ac859c3d0715823defb5aa749a2edd` |

Numbers identify original IMG_….HEIC files. The four optical footers show success, with partial left-edge cropping on some shots. Both STANDARD screens show passive success, zero active drivers and no assigned DMA. Shared fields agree across the summary and both reports per PC. No uncertain removal. All 53 expected indices occur once per sheet. Lengths, decompression, embedded hash, structure, EFI portion and remaining budget checks passed. Both independent reconstructions per PC match byte for byte. Display timings and encoding can differ outside the report.

The archived 4,005,560,320-byte image was read back in full. The owner associates these photos with this image. Stick identity, physical readback and Windows return were unreported. Originals and full reports remain private. Prior [lab tests on the same binary](README.en.md) still apply. No new boot, image or functional change.

## SMP evidence

The [executed path](../../../kernel/src/main.rs#L147) and [terminal gate](../../../kernel/src/admission_a8.rs#L1107) require all discovered CPUs online, calibration stage 5, error 0, at least two local IRQs and ONLINE=1 after parking on each successful boot. See [secondary acknowledgements](../../../kernel/src/sched/mod.rs#L649). On 5728 the IRQ crossed the former R05 deadline at **34,365,628,190 cycles**, most recent removal 4,742, before reaching 4,999. This counter cannot time the earlier incident.

Visible pages are 2/3 and 3/4. No direct CPU count, initial mask or exact IRQ count is available. Historical counts of four and eight would imply 000F and 00FF if unchanged. QR does not carry these counters. The [separate worker test](../../../kernel/src/main.rs#L333) does not run here. No ARRIVED or DONE masks can be certified.

## New observations

Type 17 identifies two separate denials. On MSI the GM107 veto prevents ALX BAR reads. On Dynabook TGP configuration is readable but the PI window blocks MAC reads. Three extra removals since R05 cannot establish a BAR read. The CPU can read all six units. Zero sampled FSTS cannot prove drainage. The passive path preserved roots and did not follow inherited tables. Their contents were not independently verified immutable.
