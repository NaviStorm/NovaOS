# NovaOS v0.25.0 · SR-IOV, VT-d admission and console

[Français](README.md) · [PCI reader and limits](attribution.en.md) · [Visual comparison](console.md) · [Q35 Ethernet](ethernet.en.md) · [Replay](reproduire.md) · [Digests](SHA256SUMS)

**Recommendation on 4 December 2026.** Submit the common passive candidate to engineering review. Keep `main` at `590cf1f995b1af25fe8664a7c5055890a8f94371`. The temporary MSI exception covers development. Merging requires both physical validations and engineering approval. Physical network A8 remains closed.

## Candidate

| Item | Value |
|---|---|
| Branch and base | `codex/v025-ethernet-physique-integre`, base `347973937893df88aa15a07e3b4381e91451c3b0` |
| Qualified code | [`ade09eb544338aa086d46200c6474462aca4018b`](https://github.com/NaviStorm/NovaOS/commit/ade09eb544338aa086d46200c6474462aca4018b) |
| Private archive relative to the parent of OS | `OS-archives/v025-sriov-vtd/novaos-passif.img` |
| Raw x86_64 file | 4,005,560,320 bytes |
| Full SHA-256 | `37432fca6e5c6adc9aabfd2258cf3588f6c5b0693b1549b5522ec335aa85800c` |
| Checks | Separate loader and component builds. Four identical files, full byte comparison with `cmp`, both digests and archive readback. [Manifest](qualification.json) |
| Menu | Passive diagnostic by default after 8 seconds, optional QR collection. Both entries use the same kernel, the first with `sans-qr`. |

Retain the complete image for both physical validations and exact media identification until replacement is approved and comparisons close. No permanent VM depends on it. The archive directory occupies 16,356 allocated KiB including the digest file. The image is sparse. Use its logical length to identify the target. No physical medium was prepared.

## Reader decision

The [Dynabook record](../qualifications-demarrage.md) covers only `dce5dc0e…`. The previous reader vetoed the SR-IOV ID before reading control. The new reader separates presence, activity and CPU page attribution. A consistent PF with VFs disabled can allow PCI discovery to continue. Live VFs, unproven competing ranges and changes block progress. The observed word alone cannot predict the next verdict. [Same-input comparison](hotes-bar.json) · [Sources](references.md)

No new kernel or application rights. The observations and broker sequence are private interfaces. The 48 selectors, IPC contracts, versions, hardware leases and physical veto stand. The active Ethernet profile uses a separate lab image.

## Fresh qualification

| Scope | Result and evidence |
|---|---|
| Darwin ARM64 and x86_64 under Rosetta | Per architecture, 53 Rust handoff, photo, MMIO, register, traversal and inheritance tests, C EFI tests and 3 console tests. ABI generator check and 48 selectors. [Logs](traces.zip) |
| PCI, MCFG, SPI | Projected populations of 16 and 21 functions. Partial geometry, backwards links, single/multifunction, BAR, EFI/PI, missing ownership records and failed unmapping. 24 named VF mutations, changes in every word, collisions, truncated structures and parent comparison. [Provenance](population.md) |
| Simulated VT-d | Completed fixtures reach 2 and 4 DRHD units, Ethernet first. 5,951 and 12,643 removals on the positive paths. Excluded pages and sentinel targets remain untouched. Missing registers are synthetic. |
| Passive Q35 | 9/9 expected candidate verdicts. STANDARD and QR, fragmented and high memory, 1/2/4/6/8 vCPUs, IDs 0/2/4/6 and 0/1/2/4/5/6, xAPIC and eight-way x2APIC. Complementary configurations. Each boot reports 9 functions, 738 verified removals, zero uncertain removals, no driver and the required missing independent VT-d decoder refusal. |
| R02 and HHDM | The historical fragmented control reproduces Occupied. With the same candidate ELF and two control loaders, the old calculation reproduces [Missing at ffff800100000000](hhdm-ancienne.png). The fix covers the 2 MiB leaf at 4 GiB and reaches the verdict in [Full HD](hhdm-corrigee.png) and [1024×768](hhdm-compacte.png). [Page walks and placement changes](comparaison.json) |
| Console and QR | Zero differing pixels on nine 2048×2048 Q35 terminal screens and the checked HHDM controls. Full HD increases from 41 to 49 rows. Optical reconstruction of all three QR series, 13 pages and 6,166 bytes each. |
| Passive media | USB file and SATA/NVMe witness integrity checked. Unchanged counters in the instrumented interval, zero writes and empty network captures. Boot reads precede the interval. |
| ArmVirt/GICv2 | GIC preflight, rendezvous and read-only code on 1/2/4/8 CPUs. This SMP regression test establishes no Intel device support on ARM. |
| Actors and networking | [Ring 3 probe](acteurs.json) with both candidate drivers, six successes and eight expected rejections on models. [Separate Q35 campaign, measurements and limits](ethernet.en.md). |
| Stores | Shared lock. One inactive copy per campaign and profile, trust checks around each boot, removal and original integrity checks. Active Secure Boot, UTM and physical tests were not run. |

An initial new host test incorrectly targeted a null header outside the AER body. The corrected synthetic link targets +1A0h inside the body starting at +180h. Both host suites checked the rejection before guest tests. No store was used by the failed test.

## Observations requested after passive approval

On each machine verify the source digest and identify the dedicated drive. Keep the authorized boot policy. Record both entries separately, CPU count, verdict, first obstacle, BDF and extended words, SR-IOV state, decoders, individual DRHD results and removal count. Photograph relevant pages. Keep the complete QR sequence if the summary is insufficient. Record omitted checks, shutdown and any return to the usual operating system. Leave keys and firmware unchanged.

Require no R02, zero drivers, zero uncertain removals and a readable reason. A reasoned refusal can qualify the diagnostic itself. Unit admission independently requires a route, owner, consistent exclusions, stable reads and verified removal. Stop on deviation. Physical activation remains prohibited regardless of diagnostic or 82574L success.
