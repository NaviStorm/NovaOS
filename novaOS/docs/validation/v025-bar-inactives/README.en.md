# NovaOS v0.25.0 · Unassigned BARs, passive VT-d inspection and 8 × 16 Spleen

[Français](README.md) · [PCI reader and limits](attribution.en.md) · [Visual comparison](console.md) · [Q35 Ethernet](ethernet.en.md) · [Replay](reproduire.md) · [Digests](SHA256SUMS) · [Wi-Fi](../v025-vsec-vtd/wifi.md) · [Sources](references.md)

**Recommendation on 4 December 2026.** Submit the common passive candidate to engineering review. Keep `main` at `590cf1f995b1af25fe8664a7c5055890a8f94371`. The temporary MSI exception covers development. Merging requires both physical validations and engineering approval. Physical network A8 remains closed.

## Candidate

| Item | Value |
|---|---|
| Branch and base | `codex/v025-ethernet-physique-integre`, base `7519a84198d2c2dd4ed4d68bd4187e4afd8c27bc` |
| Qualified code | [`d137eb963b5b7080daa928e08e174b5d82949894`](https://github.com/NaviStorm/NovaOS/commit/d137eb963b5b7080daa928e08e174b5d82949894) |
| Private archive relative to the parent of OS | `OS-archives/v025-bar-inactives/novaos-passif.img` |
| Raw x86_64 file | 4,005,560,320 bytes |
| Full SHA-256 | `bbc3949a1d737a494e2404e037a4f2a96656c1c4b0f7627ff274ecb54e1969e7` |
| Checks | Separate loader and component builds. Four identical files, full byte comparison with `cmp`, both digests and archive readback. [Manifest](qualification.json) |
| Menu | Passive diagnostic by default after 8 seconds, optional QR collection. Both entries use the same kernel, the first with `sans-qr`. |

The sparse image alone occupied 16,864 KiB allocated at measurement. Use its logical size to identify target capacity. Retain the exact bytes for both trials and comparisons until an approved replacement. No permanent VM depends on it. Another build after the MSI-X fix produced [the same four files](passif-apres-msix.txt). No physical media prepared.

## Reader decision

The [previous physical record](../qualifications-demarrage.md) concerns `9ea4c34f…`. Both Dynabook entries passed SR-IOV and DevIdle, then stopped at 00:15.0 BAR0 with 0/4 admitted DRHDs. The reader now separates unassigned base and enabled decoding. CPU inspection may proceed while retaining the entire EFI exclusion under the [checked conditions](attribution.en.md). BME remains independent. The claim must come from the same boot. Neither machine has validated this candidate yet.

No new kernel or application rights. The diagnostic record is private to the kernel. The 48 selectors, IPC contracts, versions, hardware leases and physical veto stand. The active Ethernet profile uses a separate lab image.

## Fresh qualification

| Scope | Result and evidence |
|---|---|
| Darwin ARM64 and x86_64 under Rosetta | Per architecture, 62 Rust handoff, photo, MMIO, register, traversal and inheritance tests, C EFI tests and 3 console tests. ABI generator check and 48 selectors. [Logs](traces.zip) |
| PCI, MCFG, SPI | Projected populations of 16 and 21 functions. Partial geometry, backwards links, single/multifunction, BAR, EFI/PI, missing ownership records and failed unmapping. 24 named VF mutations, changes in every word, collisions, truncated structures and parent comparison. [Provenance](population.md)  DevIdle and DVSEC, 26 named negative inputs, changes and disappearance. [Differential](hotes-bar.json) |
| Simulated VT-d | Completed fixtures reach 2 and 4 DRHD units, Ethernet first. 5,951 and 12,643 removals on the positive paths. Excluded pages and sentinel targets remain untouched. Missing registers are synthetic. |
| Passive Q35 | 9/9 expected candidate verdicts. STANDARD and QR, fragmented and high memory, 1/2/4/6/8 vCPUs, IDs 0/2/4/6 and 0/1/2/4/5/6, xAPIC and eight-way x2APIC. Complementary configurations. Each boot reports 9 functions, 738 verified removals, zero uncertain removals, no driver and the required missing independent VT-d decoder refusal. |
| R02 and HHDM | The historical fragmented control reproduces Occupied. With the same candidate ELF and two control loaders, the old calculation reproduces [Missing at ffff800100000000](hhdm-ancienne.png). The fix covers the 2 MiB leaf at 4 GiB and reaches the verdict in [Full HD](hhdm-corrigee.png) and [1024×768](hhdm-compacte.png). [Page walks and placement changes](comparaison.json) |
| Console and QR | Pixel checks match all nine Q35 terminal screens at 2048×2048 and the checked HHDM regions. Full HD now has 213×60 cells including the footer. Three optical QR reconstructions (normal, fragmented, high), each 13 pages and 6,166 bytes. |
| Passive media | USB file and SATA/NVMe witness integrity checked. Unchanged counters in the instrumented interval, zero writes and empty network captures. Boot reads precede the interval. |
| ArmVirt/GICv2 | GIC preflight, rendezvous and read-only code on 1/2/4/8 CPUs. This SMP regression test establishes no Intel device support on ARM. |
| Actors and networking | [Ring 3 probe](acteurs.json) with both candidate drivers, six successes and eight expected rejections on models. [Separate Q35 campaign, measurements and limits](ethernet.en.md). |
| Stores | Shared lock. One inactive copy per campaign and profile, trust checks around each boot, removal and original integrity checks. Active Secure Boot, UTM and physical tests were not run. |

An initial new fixture test failed on its incorrect PCI class encoding. The reported suites ran after correction. Three prior BAR, SR-IOV and VSEC archives were also replayed. The initial interrupted network bench and the subsequent real MSI-X teardown denial are separate from the final qualification. The [failure record](retrait-msix.md) retains the observed reason, attribution limits and stronger check. No active PC testing or NOVALOGS writes. The [post-quantum audit](../../reconciliation-v0300/cryptographie/README.en.md) and [roadmap](../../reconciliation-v0300/jalon-prestable.en.md) are separate. Implementation awaits approval.

## Observations requested after passive approval

Only after separate passive approval, check the source SHA-256, capacity and identity of the dedicated stick. Preserve machine settings and keys. On MSI GE62 6QC and Dynabook TECRA A50-J, use one-time boot selection for STANDARD then QR, recording each entry. Photograph useful pages. Keep all QR pages when the summary is insufficient. Record CPUs, resolution, grid, verdict text, first blocker, BDF, command, BAR state, PM, retained EFI claim, decoders, DRHDs and removal counters. On Dynabook check 00:15.0 then 00:15.2 without assuming a claim exists. Report unknown MSI variants. On both prioritise FED91000 if attributed, then every other unit and its five available registers. Never fill gaps from simulation. Record omitted checks, power-off and any return to the usual system.

Require no R02, zero drivers, zero uncertain removals and a readable reason. A reasoned refusal can qualify the diagnostic itself. Unit admission independently requires a route, owner, consistent exclusions, stable reads and verified removal. Stop on deviation. Physical activation remains prohibited regardless of diagnostic or 82574L success.
