# NovaOS v0.25.0 — Selecting a native Ethernet platform

[Français](README.md) · [Sources N, D, M, A, B, C](sources.md) · [Documentation-only integration](integration.md)

6 December 2026 · Study at `4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4` · Submitted for engineering approval

**None of the five configurations currently warrants activation or purchase.** Keep the Dynabook as the TGP target if documentary evidence can establish continuity. Investigate the diskless Z690 configuration first as a possible substitute bench. Its firmware publishes both exit paths for DMA protection. Stop if the supplied configuration or table succession cannot be verified. MSI remains blocked. Physical A8 stays closed.

The v0.25.0 target remains a bounded physical exchange verified in both directions followed by proven withdrawal. Another bench can qualify common broker mechanisms. Replacing either required machine or driver needs a separate scope decision. No new hardware or QEMU results, collection, image, hardware writes, firmware changes, purchases or supplier contact. Figures below come from [N](sources.md), specifications or explicit estimates.

## Dynabook TECRA A50-J, BIOS 2.90

**Conditional.** The i7-1165G7 and integrated I219-V13 at `00:1f.6 8086:15fc/20` avoid the MSI external bridge problem. The critical gap is continuous protection from loading the broker to establishing its first safe domain. The public material reviewed cannot establish it.

| Question | Evidence | Decisive missing evidence |
|---|---|---|
| Exact firmware | Inventory identifies 2.90. Dynabook maintenance manual 960-946 includes BIOS rewriting in Appendix G. No matching handoff contract identified in the manual or D1 support references. | Bind regional part number, board stepping, firmware digest, effective settings and documented exit path. A different A50-J SKU or a security advisory is insufficient. |
| DMAR | `05h` advertises interrupt remapping and sets **DMA_CTRL_PLATFORM_OPT_IN_FLAG**. Under D3 the firmware declares that platform-initiated DMA at handoff is restricted to RMRRs. The sole declared reservation is 72 MiB for integrated graphics. | Establish enforcement, duration, hostile masters, in-flight work and surviving agents. The flag reports neither TES, PMEN, IRQ state nor prior permissions. It grants Ethernet nothing. |
| Windows contract and UEFI exit | D4 requires pre-exit buffer isolation, BME off on root ports without children needing transitional DMA, IOMMU restored to power-on state at exit and restriction to RMRRs until drivers start. Native PCI control uses _OSC. Successful ExitBootServices (EBS) ends Boot Services. | Account for enforcement across the return to initial state, including map-key failure, retry and the interval before the first handler. Windows compliance, Secure Boot or PCR evidence alone cannot supply this timeline. |
| PMRs | All four advertise PLMR/PHMR. Under D3 on this generation an effective range blocks PCI DMA through that unit to covered addresses with TES clear or set, subject to implementation and applicable errata. | Require stable requested EPM and effective PRS, at most two intervals per unit, correct granularity and inclusive limits, coverage of each sensitive page from first reliance until confirmed succession. No such trace is available. Later observation cannot repair prior exposure. |
| Persistent agents | PI allows management mode after EBS. Intel CSME can have separate management functions. Active AMT or actual interference on this unit is unknown. | Bound SMM, Runtime, CSME, wake, PXE and shared MAC/PHY management. Require proven termination or an enforceable non-interference contract covering reconfiguration, tables and interrupts. Driver semaphores and DRV_LOAD cannot extinguish those authorities. |

**Scope of the six units.** Use the historical observations [N](sources.md) alongside the generic Tiger Lake description [D2](sources.md). On Dynabook, FED91000 and iTBT units FED84000/FED85000 report VER 10h. Graphics FED90000 reports 40h. All show GSTS 40000000h, RTPS set, TES clear and no evidence of active interrupt remapping. A loaded pointer identifies neither its author nor its present owner. On MSI both units show 10h and zero GSTS. None of the six advertises ADMS or enhanced root switching ESRTPS in the recorded decode. DRD/DWD, QI and IR still require exercise. PMRs cannot by themselves cover the remapper's own structure accesses, interrupts, local peer traffic, SMM or disk commands already submitted. Another proven continuous barrier could serve the same purpose.

### FED91000 succession

1. Bind broker, stacks, code, data, evidence, CPU/IOMMU/IRQ tables and queues to the verified boot. From construction, every path to these pages must remain filtered or its source demonstrably inhibited and drained. Signatures alone leave post-verification modification open.
2. Close the graph over the 18 declared functions, ten with BME set, conservatively including all 21. BME denotes potential activity. Account for aliases, cached translations, consumers and routes, particularly NVMe `58:00.0`, boot xHCI, IOAPIC 2 SID 00f7 and HPET 0 SID 00f6. Preserve other DRHDs, exceptions and neighbours. Prove termination of Boot producers and competing access. Never traverse unknown inherited pointers.
3. BAR0 fits exactly at the end of the parent. Its 32 pages `[84400000,84420000)` lie within `[6A000000,84420000)` with zero translation. PI ownership remains ambiguous. Prove termination or delegation, exclusive title and alias-free attributes before any bounded RO/NX/UC MAC read. This grant is independent of title to the unit.
4. Under continuous protection, establish submission stop, completion of outstanding reads and posted writes, queue and IRQ drain and completed invalidations per engine and applicable device cache. Preserve legitimate storage needs without new writes, USB and graphics. If they preclude a shared transition, stop before mutation. An RMRR scope never grants global identity mapping.
5. Only proven exclusive authority could replace a dormant root behind this barrier. For an active root, preserve known translation continuously or prove a second barrier before switching. RTPS or TES alone never permits replacement. Require default denial, a dedicated domain, source-validated remapped interrupts, no unfiltered compatibility path, readback and independent verification before Ring 3 delegation. On uncertainty keep the path closed, maintain protection and quarantine pages and vectors pending withdrawal evidence.

No specific OEM protocol is intrinsically required. A verifiable trusted startup enforcing these invariants would also suffice. Current records justify no root write. The highest-value new evidence would be a verifiable BIOS 2.90 handoff sequence. Another photograph of the final state would add little.

## MSI GE62 6QC, Skylake-H and Sunrise Point

**Independent separation unproven. Keep the GM107 veto.** [M1 and M2](sources.md) rule out one simplifying assumption. Intel 332986 describes VC0 posted writes from DMI towards processor PCIe port 0. Its read restriction leaves writes possible. Intel 332690 reserves bridge windows for peer traffic and describes conditional forwarding to DMI. This establishes an architectural possibility. Actual reachability on this board and the reverse direction each need separate evidence.

| Path to close both ways | Consequence |
|---|---|
| E2400 `03:00.0` via A113 `00:1c.3` ↔ A110 and Wi-Fi `02:00.0` or other PCH targets | Account for internal decode before VT-d, direct windows, requests, completions, translated addresses and spoofed identities. |
| PCH ↔ DMI ↔ PEG `00:01.0` ↔ GM107 `01:00.0` | Separate branches do not cut the documented route. Require routing matrix and locked filters in each direction, including aliases and proprietary window effects. |
| Group ↔ memory, interrupts and storage | FED91000 has 15 declared functions including nine with BME set, conservatively 16. Preserve SATA, USB and its 128 KiB RMRR, graphics reservation and IRQ routes. DMAR 03h lacks the bit 2 declaration. |

Erratum 23 places PCH control at +148h, already accounted for. A113 CAP 000F advertises source validation, translation blocking, request and completion redirects. CTL 0000 enables none. Uniform mask 001D includes absent UF. Even the Linux comparison adjusted to this port requires 000D, which fails. There is no basis for a mask change, ACS override or software regrouping.

A role-specific profile could dispense with UF only where port semantics and equivalent hardware enforcement eliminate every detour or force it through the filter. Require stepping documentation, stable state, control over changes, adversarial tests and containment during faults. Treating the entire group as indivisible could work only if **all** members and effects could be controlled and stopped. The GPU veto and indispensable neighbours prevent that here. Even successful separation would leave boot continuity to prove.

## Three standard configurations

Indicative European prices on 6 December 2026, excluding shipping, qualification and any provisioning. [A, B and C](sources.md) link specifications and listings. No physical specimen has been validated. All three CPUs support VT-d. Actual DRHD grouping, effective interrupt remapping, per-path ACS CAP/CTL and aliases remain unknown for each exact assembly. No domains granted.

| Rank and target configuration | Documented evidence | Isolation and unknowns | Indicative budget |
|---|---|---|---|
| **A. MSI PRO Z690-A DDR4 MS-7D25 without Wi-Fi**, i5-12400 with iGPU, Z690, 16 GiB, Dasharo UEFI 1.1.8 already supplied, Intel Gigabit CT EXPI9301CT 82574L in PCI_E1 | CPU-connected slot, no discrete GPU. Published firmware handoff paths. Same family as Q35. | No SATA or NVMe media. Account for controllers, unleased onboard I225-V, USB and iGPU. No network boot or uncontrolled option ROM. Verify port ACS, internal routing, card authenticity, stepping and errata. NovaOS selects 10d3/00. Other revisions remain closed. | Board €219, CPU €160, CT about €47. Allow an estimated €130–220 for RAM, power, cooling and case, **about €560–650**. Provisioned firmware price and availability unknown. |
| **B. Dell OptiPlex Micro 7010 (2023)**, non-Plus, i5-13500T, Q670, 16/512 GB, no radio, integrated WGI219LM | Detailed manual, VT for Direct I/O, internal and external pre-boot DMA and kernel DMA options documented as enabled by default. | Require lab unit without M.2 SSD or SATA disk. Integrated routing needs evidence even without an external bridge. Exit state, ME, tables and exact e1000e identity unknown. No automatic TGP match. | **About €710** refurbished 16/512. |
| **C. Lenovo ThinkPad T14 Gen 2 Intel**, non-vPro i5-1135G7, Tiger Lake with integrated mobile PCH, iGPU only, 16/256 GB, I219-V RJ45 | PSREF distinguishes vPro LM, graphics and storage variants. Public maintenance manual. Close to TGP. | Require unit without SSD, secondary media, WWAN or dock. Prove closure of radio and external paths. ACS and internal routing unknown. No continuous boot DMA guarantee established for a particular BIOS. Verify ID and revision. May repeat the Dynabook problem. | **About €439** refurbished 16/256. |

Absence of internal media is a requested property of a future dedicated bench. It reduces write exposure while controllers, RAM and boot media still require protection. Existing computers remain untouched. Equipped-system listings are price references. Verify exact parts before any decision.

### Why investigate A first

The 1.1.8 bill of materials exposes a testable branch [A2–A4](sources.md). The DDR4 profile requests early protection. DXE inclusion is build-dependent. Enabling the IOMMU and retaining it at exit are separate choices. With valid configuration and IOMMU enabled, `IommuHandoff` controls DXE policy bit 1. After invalidations, `OnExitBootServices` calls `DisableDmar` if this bit is clear. The enable path may already have withdrawn PMRs. When the bit is set this callback skips disablement. Device exceptions also exist in the code. Retaining overly broad tables would still fail. Neither the generic EDP test nor the protection default proves handoff on the proposed board.

**Stop criterion before investment.** Require an already provisioned build traceable to its binary and configuration, with evidence of PMR-to-table succession, permissions and exceptions, table lifetime and integrity after EBS, termination of writers, gap-free narrowing or replacement and independent IRQ protection. Check FSP, ME, SMM, board variants, failure recovery and secure boot compatibility. Dasharo lists an Ubuntu boot issue with early protection. Earlier CPU reports do not qualify this combination. Stop without evidence. No flashing or settings changes proposed. Dasharo findings do not transfer to stock MSI firmware.

**How to decide without another boot.** First establish whether retained tables remain reserved beyond EBS, identifiable and protected since construction, with a complete list of writers, exceptions and authorized devices. If so, assess exclusive succession to those same tables and controlled in-place permission narrowing with completed invalidations and TES continuously set. This requires authenticated provenance before inspection and a fully understood format. Reclaimable tables, one competing writer or an excessive exception disqualify this path. Otherwise root replacement requires an independent continuous barrier. Neither proof was found. A exposes a concrete retention path to examine. B mainly documents settings. C offers potential TGP profile reuse if identity matches.

## Critical path and remaining effort

**Keep independent work useful across targets.** Subject to a separate decision, reuse current interfaces, Ethernet v1, Ring 3 drivers and scenarios. Check exact matching and denials, per-operation grants, stop → drain → revoke, late interrupts and prevention of uncertain page reuse. Align comparison of emitted, delivered and rejected frames with loss counters. Reuse applicable evidence. No new network feature, API or alternative driver undertaken here.

| Order and exit condition | Estimated person-days |
|---|---|
| 1. Decide continuity for Dynabook or A on existing documents, excluding MSI without a proven cut. Stop immediately if decisive evidence is unavailable. | Allow 1–3 to assess new evidence |
| 2. If admissible, bind epoch, BAR title, final map and bounded operations. Independent checks above may proceed in parallel with approval. | 12–20 including 3–5 reusable |
| 3. Prove transition, domains, neighbour preservation, interrupts and quarantine through faults. | 16–27 |
| 4. Integrate TGP on Dynabook and qualify the first exchange. One full final campaign after targeted checks. | 13–22 |
| 5. Add ALX and routing challenges once MSI separation is established. | +12–25 |

Conditional remainder **42–72 person-days for Dynabook**, **54–97 for both**. This replaces the original 5–9 study days with 1–3 to decide on new evidence. The reusable 3–5 are included. For A, assume the same 29–50 days for rows 1–3 if succession is compatible, then roughly 10–20 for an already matched 82574L and physical qualification, **39–70 for that bench alone**. Re-estimate for another stepping, firmware port or active root without safe succession. Engineering estimates exclude external delays, supply and approvals. Without decisive evidence there is no defensible physical delivery date.

**Exit criteria for approval.** Targeted model and fault checks first, then the existing final matrix (R02/R05, HHDM, SMP/APIC, PCIe, withdrawal, DMA/IRQ, revocation, quarantine, media integrity, 48 selectors, ArmVirt and 13 isolated Q35 scenarios). Any boot change requires six passive MSI and Dynabook validations before merge. Under separate physical authorizations, first demonstrate takeover and withdrawal without transmission. Only then use an isolated cable, match a fresh challenge, bytes and counters at both ends, revoke, check silence, absence of out-of-domain access and media integrity. Any discrepancy closes the path. Simulation cannot qualify these physical outcomes.
