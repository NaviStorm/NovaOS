# NovaOS v0.25.0 · Intel DevIdle, VT-d admission and Spleen 9 × 18

[Français](README.md) · [PCI reader and limits](attribution.en.md) · [Visual comparison](console.md) · [Q35 Ethernet](ethernet.en.md) · [Replay](reproduire.md) · [Digests](SHA256SUMS) · [Wi-Fi](wifi.md) · [Sources](references.md)

**Recommendation on 4 December 2026.** Submit the common passive candidate to engineering review. Keep `main` at `590cf1f995b1af25fe8664a7c5055890a8f94371`. The temporary MSI exception covers development. Merging requires both physical validations and engineering approval. Physical network A8 remains closed.

## Candidate

| Item | Value |
|---|---|
| Branch and base | `codex/v025-ethernet-physique-integre`, base `d99c9eab2f9b1c64e3fafce61d0261bf3ab8188a` |
| Qualified code | [`1b836c85b83b9991b8769ff095709c2975ef724e`](https://github.com/NaviStorm/NovaOS/commit/1b836c85b83b9991b8769ff095709c2975ef724e) |
| Private archive relative to the parent of OS | `OS-archives/v025-vsec-vtd/novaos-passif.img` |
| Raw x86_64 file | 4,005,560,320 bytes |
| Full SHA-256 | `9ea4c34f2e564f39e30d78a4737f0f8e04005f57d763f426290355ed8c197644` |
| Checks | Separate loader and component builds. Four identical files, full byte comparison with `cmp`, both digests and archive readback. [Manifest](qualification.json) |
| Menu | Passive diagnostic by default after 8 seconds, optional QR collection. Both entries use the same kernel, the first with `sans-qr`. |

Retain the complete image for both physical validations and exact media identification until replacement is approved and comparisons close. No permanent VM depends on it. The archive directory occupies 16,404 allocated KiB including the digest file. The image is sparse. Use its logical length to identify the target. No physical medium was prepared.

## Reader decision

The [previous physical report](../qualifications-demarrage.md) covers image `37432fca…`. Both Dynabook entries passed SR-IOV and stopped at 00:14.3 with 0/4 DRHD units admitted. The observed words identify Intel CNVi DevIdle. The previous reader rejected all such headers before reading the body. The candidate checks three more words and requires containment within an assigned, excluded BAR0. It never accesses the referenced control. Missing evidence still blocks admission. Only completed simulations reach all six VT-d units. No fresh physical measurements.

No new kernel or application rights. The diagnostic record is private to the kernel. The 48 selectors, IPC contracts, versions, hardware leases and physical veto stand. The active Ethernet profile uses a separate lab image.

## Fresh qualification

| Scope | Result and evidence |
|---|---|
| Darwin ARM64 and x86_64 under Rosetta | Per architecture, 58 Rust handoff, photo, MMIO, register, traversal and inheritance tests, C EFI tests and 3 console tests. ABI generator check and 48 selectors. [Logs](traces.zip) |
| PCI, MCFG, SPI | Projected populations of 16 and 21 functions. Partial geometry, backwards links, single/multifunction, BAR, EFI/PI, missing ownership records and failed unmapping. 24 named VF mutations, changes in every word, collisions, truncated structures and parent comparison. [Provenance](population.md)  DevIdle and DVSEC, 26 named negative inputs, changes and disappearance. [Differential](hotes-bar.json) |
| Simulated VT-d | Completed fixtures reach 2 and 4 DRHD units, Ethernet first. 5,951 and 12,643 removals on the positive paths. Excluded pages and sentinel targets remain untouched. Missing registers are synthetic. |
| Passive Q35 | 9/9 expected candidate verdicts. STANDARD and QR, fragmented and high memory, 1/2/4/6/8 vCPUs, IDs 0/2/4/6 and 0/1/2/4/5/6, xAPIC and eight-way x2APIC. Complementary configurations. Each boot reports 9 functions, 738 verified removals, zero uncertain removals, no driver and the required missing independent VT-d decoder refusal. |
| R02 and HHDM | The historical fragmented control reproduces Occupied. With the same candidate ELF and two control loaders, the old calculation reproduces [Missing at ffff800100000000](hhdm-ancienne.png). The fix covers the 2 MiB leaf at 4 GiB and reaches the verdict in [Full HD](hhdm-corrigee.png) and [1024×768](hhdm-compacte.png). [Page walks and placement changes](comparaison.json) |
| Console and QR | Pixel checks match all nine Q35 terminal screens at 2048×2048 and the checked HHDM regions. Full HD now has 192×54 cells including the footer. Three optical QR reconstructions (normal, fragmented, high), each 13 pages and 6,166 bytes. |
| Passive media | USB file and SATA/NVMe witness integrity checked. Unchanged counters in the instrumented interval, zero writes and empty network captures. Boot reads precede the interval. |
| ArmVirt/GICv2 | GIC preflight, rendezvous and read-only code on 1/2/4/8 CPUs. This SMP regression test establishes no Intel device support on ARM. |
| Actors and networking | [Ring 3 probe](acteurs.json) with both candidate drivers, six successes and eight expected rejections on models. [Separate Q35 campaign, measurements and limits](ethernet.en.md). |
| Stores | Shared lock. One inactive copy per campaign and profile, trust checks around each boot, removal and original integrity checks. Active Secure Boot, UTM and physical tests were not run. |

Two initial host checks failed. A changed link exposed redundant ACS traversal, now removed and covered by a forbidden-read assertion. The cursor oracle expected the previous cell width. It now checks both widths. Both host suites passed after correction. Earlier BAR and SR-IOV evidence was also read back successfully. No physical probing, radio driver, firmware distribution, SR-IOV enablement, NOVALOGS write or access to real storage devices. The [connectivity decision](../../reconciliation-v0300/connectivite.en.md) keeps PCIe Ethernet first for v0.25.0 and requires all other listed links before v0.30.0.

## Observations requested after passive approval

On each machine verify the source digest and identify the dedicated drive. Keep the authorized boot policy. Record both entries separately, CPU count, verdict, first obstacle, BDF and extended words, SR-IOV state, decoders, individual DRHD results and removal count. Photograph relevant pages. Keep the complete QR sequence if the summary is insufficient. Record omitted checks, shutdown and any return to the usual operating system. Leave keys and firmware unchanged. On Dynabook capture +16C/+170/+174, the BAR0 assignment and the first remaining refusal. On MSI record any vendor ID, offset and words even when the profile is unknown. Check FED91000 first on both. Keep injected values out of the physical log.

Require no R02, zero drivers, zero uncertain removals and a readable reason. A reasoned refusal can qualify the diagnostic itself. Unit admission independently requires a route, owner, consistent exclusions, stable reads and verified removal. Stop on deviation. Physical activation remains prohibited regardless of diagnostic or 82574L success.
