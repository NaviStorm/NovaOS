# NovaOS v0.25.0 · Who may take control of hardware?

[Français](README.md) · [Kernel comparison](comparison.md) · [Verifiable sources](sources.md)

**Submitted for MOE decision on 6 December 2026.** Baseline `2af7f93dfabe83f4248ed2880adc3ee8a91bb9db`. Study only. No new rights, kernel execution, image, UEFI changes or merge. A8 remains closed.

**Single recommendation.** Make the NovaOS broker the sole manager of resources reclaimed at boot. Allow it to establish and delegate exclusive control when the previous authority has ended and protection has remained continuous. Explicit cooperation from the previous manager remains one form of evidence and becomes necessary if that manager retains competing powers that cannot otherwise be bounded. Start with the Dynabook. Neither machine currently meets every condition.

## Actual blockers

The [baseline report](../v025-delegation-ethernet/README.en.md) describes two independent dead ends. The Live path [passes no grant](../../../kernel/src/memory/mac_passif.rs#L51) where a [freeze guarantee](../../../kernel/src/memory/delegation_mac.rs#L40) is expected. The [platform handoff](../../../boot/diagnostic-5u/remise_plateforme.rs) expresses cooperation that only the test bench supplies. The [hardware guard](../../../kernel/src/hardware/physical_dma/natif.rs#L304) protects cold installation, including against an already loaded pointer. Removing that check in isolation would be dangerous. So would a receipt without enforcement.

| Status for this decision | What stays or changes |
|---|---|
| MOA objectives from this mandate and the [seven gates](../../../AGENTS.md#niveaux-dadmission-des-pilotes) | Ring 3 drivers, explicit least privilege, verifiable exclusivity, memory confidentiality and integrity, DMA **and** IRQ containment, preservation of peers and reservations, proven withdrawal or quarantine, no unauthorized internal writes. |
| Scope decisions | [STANDARD diagnostics](../../diagnostic-uefi-5w.md) tolerate unknown DMA history only for observation. The enhanced profile retains its pre-load requirements and receipts. A successful STANDARD boot qualifies neither active path. |
| Means required in the preceding mandate or chosen during implementation | External delegation by a named owner, externally supplied Gel, blank root, uniform ACS mask. These currently prevent unsafe use. No specification examined requires these particular representations as the only proof. |
| Decisions still required | Explicitly replace the prior requirement to name the individual holder and obtain its grant with equivalent proof that its class of authority has ended. Keep the absolute prohibition if any **possible** writer remains unidentified. Current rules prevail pending decision. Implementation and physical trials require separate approvals. |

[Linux, FreeBSD, OpenBSD and Apple’s public Intel code](comparison.md) show that an OS can create a root without an OEM token. They cannot supply NovaOS with the missing continuity evidence. EBS settles ordinary software responsibility. It does not complete bus transactions.

## Trust contract and feasibility

Trust the CPU, compliant chipset with applicable errata addressed, boot trust anchor, small privileged broker monitor and persistent privileged agents’ adherence to a bounded, verifiable contract. Require contract provenance, version and scope, binding to the actual boot configuration, checks of locks and exceptions and reassessment on firmware change. Profiles describe family properties and checks. A machine name never establishes them. Treat drivers, DMA inputs, external devices and messages as potentially faulty or hostile.

Hostile SMM capable of rewriting the IOMMU and an unrestricted requester that could already have modified the verifier are outside a late software-only proof. Secure Boot checks code at load time without protecting its pages thereafter. A TPM quote or repeated sample cannot repair that gap. Require protection of the chain and its dependencies from first use, including tables, stacks, loader and emergency enforcement. Retain any earlier protection required by the selected profile.

**Obtaining evidence on standard platforms.** Start from the published platform boot contract and checkable standard mechanisms (DMAR, protected memory, PCIe path state, termination of Boot Services, negotiated controls, documented Runtime/SMM/management exceptions). Bind versions and observed locked state to each assumption. For each source over each interval up to the new domain, demonstrate an independent effective barrier covering every forbidden target or reliable upstream hardware inhibition maintained with drainage. Include interrupts and direct P2P paths. Range protection counts only within coverage. A clean fault log, BME clear alone and delays never suffice. An unenforced statement leaves a gap.

Conditional positive example without a NovaOS-specific OEM protocol. If a bridge window belongs exclusively to a Boot allocator with no persistent agent, successful EBS ends its authority. Once concurrent access is excluded, the broker can claim the child. If a hardware barrier verified since loading also contains all masters during dormant root replacement and peers are preserved, the broker installs an empty domain, verifies denials and opens only delegated pages and interrupts. Naming the former allocator adds no protection in this case. Conversely, identical GSTS readings may conceal an SMM agent able to restart a queue on one machine. Unless the difference can be established or the agent neutralized, the reading cannot establish safe handoff.

### Who issues the internal grant?

Approved boot policy authorizes the monitor to reclaim a narrowly defined class of resources. The monitor checks policy against hardware and issues a bounded, unforgeable internal capability in its protected space. Drivers can neither supply their own evidence nor choose registers. A protected local generation identifier can invalidate old capabilities if none survive reboot. No new external signing service is needed for this. Existing enhanced receipts keep their meaning.

| Possible holder | Actor | Exit condition |
|---|---|---|
| Boot-only allocator or driver | The agent finishes under UEFI, then the monitor takes over | Independent evidence of Boot-only scope, end of residual access, successful EBS, no other writer and continuous protection. |
| Cooperative persistent agent | Previous manager remains sole writer until the agreed transfer point | It supplies checkable acknowledgments and loses the ability to rearm. If it must remain sole manager, leave the unit intact. No concurrent second programmer. |
| Unbounded agent, mixed ownership or lost state | No successor | Keep existing protections and deny dependent rights. Handoff failure cannot certify inherited state as safe. |

The first case is the architectural change submitted for decision. It removes dependence on a specific OEM producer only where the platform can establish that nobody remains from whom to obtain a transfer. The second covers necessary cooperation without imposing a separate architecture on every machine.

## Proposed transition and checks

**Invariant.** For every path to a protected page, register, interrupt or medium throughout handoff, possible access must be authorized under the current contract or prevented by an independent barrier. During policy changes expose only rights common to both policies or block the source. One authorized writer per resource. No earlier request can reach a reassigned page or vector.

1. **Prepare under UEFI.** Within the already authenticated and protected chain, reserve pages and build the takeover plan offline. Compute the closure of DRHDs, segments, explicit then residual scopes, RIDs and aliases, bridges, P2P, direct paths, integrated engines, RMRRs and other exceptions, IOAPIC/HPET/MSI routes and reset dependencies. Include other units able to reach common memory. Freeze hotplug, reconfiguration, resume and delegation. Identify Boot and persistent agents while handles exist. Any AML call capable of writing requires prior control of its effects.
2. **End Boot use.** Stage required contents in memory. Have legitimate owners stop supported producers under the previous policy. Establish no new submissions, autonomous rearming, outstanding commands or late interrupts. Account for disconnects and EBS callbacks. No blanket bridge shutdown. No shared reset, command, FLUSH or write to internal storage. A previously commanded disk can write even after DMA stops. Uncertainty blocks any transition affecting it.
3. **Cross EBS.** Seal unique epoch, final map digest and bytes, key, stride, topology, states and barriers in protected memory. On stale key, invalidate all grants, restrict retries to remaining permitted services and rebuild evidence or abort. After success, no Boot Services. Revalidate facts and continuity through callbacks. Keep potentially reachable old pages reserved, including reclaimable Boot pages. If their set cannot be bounded or rendered inaccessible, do not risk reuse.
4. **Issue internal transition authority.** The privileged monitor serializes each dependent resource set. Bind a finite sequence of checked operations (registers, masks, order, preconditions, allowed effects and acknowledgments) to boot, generation and holder. Approved boot policy supplies minimal takeover authority. This resolves the need to stop an engine before issuing a driver lease. Drivers remain in Ring 3 without arbitrary MMIO. No write while an earlier writer may still act, except by the legitimate owner in a cooperative protocol. Independently validated CPU reads confer no write rights.
5. **Quiesce under continuous protection.** For each source stop new submissions and rearming, control local and upstream masks, block issue at a trusted point, allow old transactions to finish or cancel them under containment in hardware-specific order. Preserve signals needed for drainage. Check engines, reads, posted writes, queues, faults, in-flight interrupts and acknowledgments separately. A single Pending register cannot suffice. Handle ATS, device caches, PRI, PASID, virtual functions and wake or establish sustained inactivity. Reject uncontrolled sources. Maintain necessary peer routes throughout.
6. **Establish system protection.** Build fresh protected tables with entries absent by default. Preserve each peer’s exact contract or prove authorized quiescence without loss of required service. Reserve every RMRR, map only legitimate SIDs with the minimum compatible rights and no sensitive overlap. No general identity domain or traversal of inherited pointers. Handle QI, faults and IR even with TES clear. A live queue or table requires safe succession or preservation. Publish tables with the required cache visibility and ordering for that revision. Under the barrier load the root, verify completion of this command, invalidate context, PASID, IOTLB and device caches according to capability and drain with completion evidence. Credit ESRTPS only for specified effects. Verify effective TES before removing the barrier. Require an ordered command and documented status without demanding observation of a transient pulse.
7. **Establish IR separately before unmasking.** Prepare strict source and destination entries, forbid bypass format, verify table switch, interrupt entry cache invalidation, routing and purge. Preserve timers and shared paths without an open interval. Respect hardware dependencies among QI, IR and translation even where IR must precede part of step 6. No lease without effective origin validation.
8. **Delegate and withdraw.** Open only rings, directional private pinned pages and a controlled vector to the admitted driver. Separate shutdown, non-transmitting trial and TX/RX authority. Reject replay, map, generation or holder changes. On closure, driver death, fault or change, block application authority and submissions, maintain the barrier, drain, withdraw translations and routes, invalidate and purge before release. Independently verify denial of stale access. Scrub pages before reassignment. Repeat admission after sleep or topology changes.

### Per-unit root decision

| Stable unit state | Possible action after approval under the conditions above |
|---|---|
| RTPS=0, TES=0 | Cold installation after controlling other state. No presumption of silence. |
| RTPS=1, TES=0 | Classify as dormant, protect old pages and rebuild without import only if Boot authority has ended and rearming is impossible. Never clear state to satisfy the cold guard. |
| RTPS=1, TES=1 | Preserve protection. Require continuous cooperative handoff or independent coverage throughout transition for all consumers. Defer active migration if unavailable. Never switch off translation globally for convenience. |
| TES=1 without coherent load, unstable reads, unknown mode or potential concurrent writer | Preserve state. No root change. |

**Failure and kernel loss.** Before first mutation cancel without grant. From first mutation record the pending step in protected memory, pin old and new objects, retain barriers and avoid blind restoration. The kernel must revoke without driver cooperation. If the kernel stops responding, hardware must preserve safety (fixed rights inaccessible to others, no reuse and no unauthorized output), or a qualified independent supervisor must enforce it, including before reuse across reboot. Where bounded revocation time is required static containment alone fails. Software quarantine cannot stop a free requester. Do not begin if containment cannot survive failure.

## Two separate hardware decisions

[Earlier physical evidence](../v025-remise-ethernet/physical.md) · [Rights and topologies](../v025-remise-ethernet/rights.md). Six boots of image `2ad2632e…` precede the study baseline. Passive attribution of four units on the Dynabook and two on the MSI. No physical exchange established. These numbers describe observations and must never become selection constants.

**Dynabook TECRA A50-J first.** I219-V13 TGP 8086:15fc rev 20, 00:1f.6, D0, COMMAND 0006, BME enabled. BAR0 [84400000,84420000) ends the PI MMIO window [6A000000,84420000), zero translation. Identify the Boot allocation by its producer role, prove its uses have ended and exclude aliases, persistent reservations and competing suballocations across all 32 pages. Keep the parent reserved. Only then limit the first grant to the eight allowed MAC reads on two temporary RO/NX/UC pages with verified unmapping. ImageHandle alone and arithmetic containment cannot suffice.

FED91000 reports GSTS 40000000. The dormant path avoids importing an opaque root. Preserve 18 declared functions including ten with BME set, cover all 21 possible members and aliases, especially NVMe 58:00.0 and declared IOAPIC 2 / HPET 0 sources (00f7 / 00f6). Assess other units separately, including FED90000 version 40 outside the active legacy profile. Determine what protects memory while TES is clear and who can restart management. Resolve PXE/SNP, SMM, ME/AMT, wake, MAC and PHY. Neither SWFLAG nor DRV_LOAD alone guarantees exclusion. Without control of agents, continuity and storage, **safe takeover on this firmware cannot be demonstrated with present evidence**. Repeating identical observations would not help.

**MSI GE62 6QC.** Killer E2400 ALX B0 1969:e0a1 rev 10, 03:00.0, COMMAND 0007. FED91000 reports zero GSTS. Even cold takeover involves 15 declared functions including nine with BME set, conservative set of 16, SATA 00:17.0, USB RMRR 00:14.0 and sources f0f8 and 00f8. On A113 bridge 00:1c.3, CAP 000F and CTL 0000 at the correct +4/+8 offsets establish no active separation. Current mask 001D also requires UF 0010. Assess each bit against actual topology and documented alternatives including redirection, forged requests and completions. Future ACS programming would require whole-bridge authority, transition protection, readback and adversarial tests. No software override.

Group inseparable requesters under one policy only if every member is controlled, internal direct paths are safe and no member gains undue rights. Neither grouping nor separate DIDs suffice. The GM107 veto on 01:00.0 remains until an independent barrier excludes all its effects or safe shutdown is established. If separation is impossible, declare this Ethernet path incompatible with the required assurance on this platform. Do not require BIOS GPU disablement.

### First hardware path to check on both PCs

The [six DRHD records](../v025-remise-ethernet/preuves-physiques.json) already support a concrete hypothesis. Identical rows are grouped after individual decoding. Addresses, versions and registers are hexadecimal.

| Machine and units | VER | CAP | ECAP |
|---|---|---|---|
| Dynabook FED84000, FED85000, FED91000 | 10 | D2008C40660462 | F050DA |
| Dynabook FED90000 | 40 | 1C0000C40660462 | 29A00F0505E |
| MSI FED91000 | 10 | D2008C40660462 | F050DA |
| MSI FED90000 | 10 | 1C0000C40660462 | 7E3FF0505E |

On each unit CAP[5,6] advertises both protected memory regions (PMRs), CAP[54,55] write and read drains, CAP[63] is clear and ECAP[1,3] advertises QI and IR. Reproduce by extracting zero-based bits ([L4](sources.md)). Plan the applicable explicit invalidations without ESRTPS credit. Drain capabilities have specific scope over requests handled by the unit. They do not empty engines or bypass paths.

First assess **overlapping PMR and new page table protection** ([Intel VT-d §11.4.8](https://cdrdv2-public.intel.com/774206/vt-directed-io-spec%20.pdf#page=256)). Check revision semantics from specifications, then only under mandate check requested EPM and effective PRS, effective bases and limits, alignment and consistent coverage on all relevant units. Published records establish neither this state nor its continuity. If protection already covers sensitive memory from the start, keep it during preparation. Otherwise only independent prior protection permits gap-free establishment. Late enablement repairs nothing.

Place critical state and new tables under this protection if geometry permits. Reserve only necessary exceptions outside it without exposing other pages and maintain independent blocking wherever two intervals are insufficient. With TES clear, effective PMRs can block DMA to these ranges through the unit. From the first instant of translation the tables themselves must protect those ranges because remapped requests do not uniformly benefit from PMR protection. Internal accesses to translation structures require separate control. Remove earlier protection only if necessary, authorized and after full verification of its replacement. PMRs cannot settle P2P, interrupts or autonomous media writes. A zero fault count does not even establish absence of attempts blocked by PMRs.

The [Linux L4 path](sources.md) removes supported PMRs in its final loop after applicable unit enablement and also has paths for ignored units. NovaOS must justify each removal. Avoid making PMRs mandatory on future generations. Another proven barrier can satisfy the invariant. If early protected launch is the only possibility (for example [Intel TXT](https://cdrdv2-public.intel.com/315168/315168_TXT_MLE_DG_rev_017_7.pdf) on compatible platforms), a separate evaluation would have to establish protection from the start, exclusions and residual agents. Support remains unknown on both PCs.

**Stopping criterion.** If unprotected intervals remain reachable by an untrusted master or firmware can still reprogram the unit without arbitration, no Ethernet driver change alone can solve the problem. Require additional platform assurance or change the qualification platform. Silently starting trust after EBS would change the threat model.

## Options and effort

Engineering estimates in person-days for initial laboratory qualification, excluding supplier wait, purchases, firmware work and physical validation. Alternatives are not additive. Uncertainty is high. Rejected options confer no authority.

| Option | Feasibility and trust | Assurance, risk and portability | Work and effort |
|---|---|---|---|
| Mandatory OEM handoff | No known provider here. Requires a trusted platform agent. | Can enforce continuity and revocation if actually implemented. Firmware dependency and narrow public coverage. | Adapter, receipt validation and failure tests, 15–30 days after provider availability. Unbounded wait. |
| Immediate conventional takeover after EBS | Straightforward on many PCs assuming cooperative drivers, firmware and devices. | Later domain possible. DMA gap, peers, IRQ and pending writes uncovered. Incompatible with the mandate. | Direct initialization and drivers, 10–20 days for a prototype that cannot pass current security requirements. |
| **System broker with continuity evidence** | Standard hardware eligible by verifiable properties, early protection and bounded persistent agents. Conditional on Dynabook, MSI separation unresolved. | Checked exclusivity, least privilege, preserved peers and withdrawal under explicit assumptions. Risk from wrong contracts, errata, failures or hidden paths. Reusable on new chipsets and with a distinct SMMUv3 backend. | Breakdown below, 46–78 days for first profile. |
| Earlier persistent monitor or modified cooperative firmware | Possible on controlled platforms with a protected launch root and control of all sources. No deployment established here. | May maintain policy across kernel loss. Late launch, hostile SMM or unfiltered P2P remain problematic. High trust and porting costs. | Supervisor, boot, arbitration and recovery, 90–180 days or more, OEM dependencies unquantifiable. |

Adopt only the third model. Accept cooperative evidence in the same broker where available. Avoid two stacks. Simply adopting unknown inherited tables is excluded throughout.

## Critical path and decision

1. **5–9 days.** Establish the Dynabook bootstrap contract and MSI PCIe boundary from existing specifications and evidence. For each interval record source, target, authority, barrier, establishment, failure persistence, withdrawal and counterexample. Start with protection before and during TES clear, termination of Boot writers and persistent agents. If any cannot be established, stop the affected physical path and favor documented standard hardware. Do not spend the balance on an assumption.
2. **12–20 days.** Bind EFI chain and broker to a single epoch, claim the child BAR and bounded transition operations, cover failed EBS, map changes and concurrent rearming.
3. **16–27 days.** Implement cold or dormant takeover under protection, peer preservation, IR, withdrawal and interruption tests at every mutation including kernel loss. Leave active roots without qualified handoff intact.
4. **13–22 days.** Integrate Ring 3 TGP, exercise shutdown and withdrawal before transmission and verify the first integrated profile. Add 12–25 days for ALX and routing tests if MSI separation can be established. No software delay can compensate for a missing hardware barrier.

**Future acceptance, not executed.** On an isolated bench replay both states and a positive control with observable continuous protection. Inject late DMA and IRQ, wrong SID, P2P, stale ATS entry, failed purge, changed map, driver loss and manager loss. Independently check rejected transactions, sentinels, peer isolation, absence of disk commands and hashes, denial of stale grants. Hashes alone miss identical writes. Retain R02/R05, HHDM, SMP, 48 selectors, ArmVirt and the 13 Q35 scenarios. Simulation cannot establish PC SMM behavior.

Only after separate approvals require takeover then withdrawal without transmission under independent observation. For the first exchange use an isolated cable and single peer, fixed identities, fresh challenge frame each way, matching captures and counters, no other traffic, checked withdrawal and inability to transmit again. Stop immediately on discrepancy. No physical trial is authorized here. Boot changes remain subject to validation on both PCs before merge.

**Requested vote.** Accept or reject equivalent proof that Boot authority has ended, preserving every guarantee and prioritizing Dynabook. If accepted, decide the implementation mandate separately. If rejected, the current path depends on an absent provider. In either case the study grants no physical rights, permits no unknown root write and changes no current rule.
