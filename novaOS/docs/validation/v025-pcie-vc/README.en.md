# NovaOS v0.25.0 · Virtual Channel and passive VT-d admission

[Français](README.md) · [Attribution](attribution.en.md) · [PCIe catalogue](catalogue.md) · [Ethernet](ethernet.en.md) · [Console](console.md) · [Replay](reproduire.md) · [Digests](SHA256SUMS)

**Recommendation, 4 December 2026.** Submit the common passive image for four MSI and Dynabook checks. Keep the development branch separate. Physical network A8 stays closed. The [permanent register](../qualifications-demarrage.md) records the parent results. The temporary MSI waiver has ended.

## Image identity

| Item | Value |
|---|---|
| Accepted base fast-forwarded into main | `7d7e9ea8f082063edc24b8f81582d37e91229f7a` |
| Existing branch | `codex/v025-ethernet-physique-integre` |
| [Qualified code](https://github.com/NaviStorm/NovaOS/commit/db71f4fad39965763a402da3c7c58707f9fcdaaf) | `db71f4fad39965763a402da3c7c58707f9fcdaaf` |
| Private archive relative to the parent of the repository | `OS-archives/v025-pcie-vc/novaos-passif.img` |
| Raw x86_64 size | 4,005,560,320 bytes |
| Full SHA-256 | `fab25cc799538383d247565a44d93d64ce562435a12bf805c097ec2265d23c43` |
| Menu | Default passive diagnostics after 8 s. Explicit QR option. Same ELF. |

Two separate Limine and component builds produced four identical files. Both raw images and the private archive were compared byte by byte against the tested image. See the [build measurements](construction.json) and [component digests](qualification.json). The sparse archive used 19 MiB at creation. Keep it to identify the next physical trials. Review retention after a validated replacement, reproducibility and dependency checks. No campaign VM disk is required for offline replay.

## Findings

Both previous attribution stops at VC version 1 resulted from the missing reader case. The [parent comparison](hotes-bar.json) shows traversal for consistent layouts and continued rejection of contradictions. VC describes traffic arbitration. A memory RCLD link adds an exclusion. Neither grants authority.

| Evidence | Result and boundary |
|---|---|
| Physical, previous image `bbc3949a` | STANDARD and QR succeeded on both PCs. MSI 13 removals per boot, Dynabook 1,016. No R02, active driver or uncertain removal. Two confirmed I²C exclusions. **0/6 DRHD units admitted**. |
| [Completed populations](population.md) | 37/37 functions, MCHBAR and 2+4 corroborated units in the model. FED91000 first. Simulated VC bodies, successors and VT-d replies. No additional physical conclusion. |
| [Version registry](capacites.md) | 59 positions listed. Each host rejected all 1,048,541 out-of-profile pairs before reading payload. 35 pairs reach conditional parsing. Coverage of recent revisions is limited by [available sources](references.md). |
| Darwin ARM64 and x86_64 via Rosetta | Per architecture, 70 Rust handoff, photo, MMIO, register, traversal and inheritance tests, C EFI checks and 3 console tests. Partial MCFG, non-monotonic lists, EFI/PI, SPI, active and unassigned BARs, ReBAR, SR-IOV, VSEC, DVSEC and VC/MFVC. ABI check passed, 48 selectors. [Logs](traces.zip). |
| Passive Q35 | **9/9** expected verdicts. STANDARD at 4, QR at 2, additional 1, 6 and 8 vCPU cases, fragmented memory on both entries at 4, high memory at 4 and 2. xAPIC including IDs 0/2/4/6 and 0/1/2/4/5/6, x2APIC at 8. Every case reports 9 functions, 738 verified RO/NX/UC removals, zero uncertain and zero drivers. Expected refusal for missing independent VT-d decoder. |
| R02 | The older fragmented control reproduces Occupied. With the same candidate kernel and controlled loader variants, the old HHDM reproduces [Missing at ffff800100000000](hhdm-ancienne.png). The fix covers the 2 MiB leaf at 4 GiB. [Page walks](comparaison.json). |
| Display and QR | Zero mismatched pixels on nine 2048×2048 terminal screens. [Full HD](hhdm-corrigee.png) retains 8×16 Spleen glyphs, 9×18 cells, 213×60 including footer. [Compact](hhdm-compacte.png). Three optical reconstructions, ordinary, fragmented and high, each 6,166 bytes across 13 pages. |
| Passive storage | USB images and SATA/NVMe witnesses unchanged. Stable counters during the instrumented interval and empty Ethernet captures. Boot reads precede that interval, including 4,608 bytes on the internal witness in the STANDARD case. |
| ArmVirt/GICv2 | Matching preflight, rendezvous and read-only code at 1/2/4/8 vCPUs. AArch64 SMP regression coverage only. |
| Separate Ethernet | [Ring 3 probe](acteurs.json) on models, six successes and eight denials. [Thirteen Q35 scenarios](ethernet.en.md) passed, including MSI-X, revocation, quarantine and reuse. Positive `--exiger-reseau` replay. |
| Variable stores | Shared lock, one inactive copy per bench and profile, trust database checks before and after every boot, copies removed and originals verified. |

No new physical trial, NOVALOGS write, active Secure Boot or UTM run. Q35 lacks both physical VC bodies. Their detail lines still need checking on the actual displays. The [post-quantum audit](../../reconciliation-v0300/cryptographie/README.md) and [roadmap](../../reconciliation-v0300/proposition.md) remain in force. No cryptographic implementation work. PCIe Ethernet remains the priority.

## Evidence requested after MOE approval

1. From the repository on macOS verify `(cd ../OS-archives/v025-pcie-vc && shasum -a 256 -c SHA256SUMS)`. Identify the dedicated drive and capacity. Retain firmware settings and keys. Record whether the written drive was also verified.
2. Use one-time boot selection for STANDARD then QR on the MSI GE62 6QC and Dynabook TECRA A50-J. For each boot record entry, date, resolution, last milestone and verdict. Photograph the summary and VC details or first refusal. Keep the QR sequence when needed.
3. Check BDFs, headers, three port words, triplets, states and tables. Identify the actual successor at +140 on MSI and +260 on Dynabook. Also record both Dynabook exclusions at 00:15.0 and 00:15.2. Record the first obstacle, counters and individual units, starting with FED91000 where attributable. Require ownership, route, exclusions, stability, five registers and verified removal for each admission.
4. Require legibility, no R02, zero active drivers and zero uncertain removals. An explicit denial can validate the diagnostic while keeping that unit closed. Stop on discrepancy. Record shutdown, any return to Windows and omitted checks. Wait for all four results and MOE approval before integration. No physical networking is authorised.
