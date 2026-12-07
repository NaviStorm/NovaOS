> [Original / original](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/README.en.md). Archive documentaire. Commandes, empreintes et résultats se rapportent au dépôt source. Documentation snapshot. Commands, checksums and results refer to the source tree. A8 fermé / closed.

# Native hardware takeover feasibility · NovaOS v0.25.0

[Français](README.md) · [Sources, registers and reproduction](sources.md) · [Model and results](#model-scope) · [Original decision paper](../v025-arbitrage-autorite/README.en.md)

**Proposed decision on 6 December 2026 against `cdbdf69dc4712a7e1aa0e4aa4a4edba9391f72be` — do not commit the estimated 46–78 person-days.** The protocol is feasible in a model with explicit assumptions. Both PCs lack evidence of protection from the first instant the chain depends on its memory and throughout takeover. A late observation cannot reconstruct this history.

| Platform | Hardware verdict | Immediate decision |
|---|---|---|
| Dynabook TECRA A50-J | **Conditional, unestablished.** First target if its boot contract can be verified. | Preserve FED91000 and BAR0. Seek platform guarantees for UEFI execution, persistent agents and other masters. |
| MSI GE62 6QC | **Impossible through the current ACS profile alone.** Other separation remains conditional and unestablished. | Keep the GM107 veto. A proven cut of direct traffic and aliases is also missing. |

Offline study and software model tests only. No grant, boot, hardware access, firmware change, root write, image or merge. A8 remains closed. No implementation plan activated. Current rules remain in force.

## 1. What PMRs can actually establish

References [I4, I5, U, L, P and W](sources.md) distinguish specifications, implementations and observations. **Specification** revisions 4.1 and 5.0 differ from unit **VER** values. Five units report 1.0 and the Dynabook graphics unit FED90000 reports 4.0. Both Intel editions give the same rule.

**Important clarification to the decision paper.** For PCI and CXL.io, Intel specifies blocking DMA to an effective PMR whether translation is on or off for major version 2 or higher **or** starting with Skylake Core and Xeon Scalable families. The MSI is Skylake-H and the Dynabook Tiger Lake. The 1.0 units therefore fall under the family criterion according to the published rule. The general caveat about remapped requests concerns certain earlier implementations. Confirm applicability to each engine and stepping, including iTBT, before crediting protection. Always require the tables themselves to deny these accesses. A previous citation described a document as the mobile Tiger Lake datasheet. Its cover identifies desktop Rocket Lake [W and source caveat](sources.md). It cannot settle a silicon discrepancy.

| State for an access passing through the unit | Maximum guarantee |
|---|---|
| PRS=0, EPM differs from PRS, unknown scope or byte outside the ranges | No PMR credit for that access. Mismatch denotes a transition unsuitable as stable evidence. |
| PRS=EPM=1, TES=0 | DMA requests to covered bytes are blocked. Outside coverage this unit provides no translation protection. |
| PRS=EPM=1, TES=1, strong rule applicable | Blocking persists after enablement. Tables must already be safe at first translated access and remain safe if the PMR disappears. |
| Same state, older or uncertain rule | Never rely solely on PMR for requests subject to remapping. Distinguish pass-through and already translated paths. |
| Internal remapper structure access, P2P bypass, CXL.cache, IRQ, CPU/SMM or autonomous media write | No sufficient PMR guarantee. Control these paths separately. PMR rejection may leave no remapping fault. |

**Geometry, I5 §11.4.8.** CAP bits 5 and 6 advertise PLMR and PHMR on all six units. PMEN +64h exposes requested EPM[31] and effective PRS[0]. Pairs +68h/+6Ch (32 bits) and +70h/+78h (64 bits, applicable physical width) give base and **inclusive** limit. The first region is below 4 GiB. The second may also cover low addresses. For documented granularity of 2^g bytes, clear the bottom g base bits and set the bottom g limit bits, then convert to a half-open interval with widened checked addition. Equal significant fields select one quantum. Effective limit below base disables the range. Do not assume 4 KiB. Verify width, reserved bits and granularity per register. The model handles only one common shift per pair. Unknown or unequal shifts preclude a placement conclusion. All-ones write probing is excluded. Never relocate a live range. A pending request must complete before another transition.

Require consistent coverage across **every** unit able to reach the pages, including those whose roots NovaOS leaves untouched. Exclude MMIO. Intel recommends avoiding RMRRs. The model excludes them strictly to preserve consumers. Respect Runtime, ACPI NVS, SMRAM, specific reservations and display use. An RMRR reserves a targeted exception and grants neither programming authority nor general DMA permission. Reserve each region and preserve only indispensable accesses by actual requesters, never global identity.

**Scope limit.** Two common windows cannot represent an arbitrary page list. They ensure neither blanket denial outside the windows nor peer memory integrity. Close remaining paths or establish their permissions. Published checks lack PMEN, all four bounds, effective granularity, a complete same-epoch sensitive page map and protection history.

**Intel alternative unavailable here.** PMRs are slated for deprecation. I5 §3.4.4 proposes Abort DMA on compatible units. ECAP[52] is clear in all six observations. None advertises the mode and a formerly reserved encoding cannot make it available. Even on future compatible hardware this requires prior authority, safe mode transition and no indispensable active RMRR consumer that would be cut off. It cannot repair earlier exposure.

## 2. Authority without a proprietary OEM protocol

**Two independent obligations.** Termination of a Boot right can potentially follow from the standard contract and verified holder role. Absence of competing access must be established for each hardware path. Neither an unenforced signed receipt nor EBS alone supplies both. No architectural need exists for an OEM signature on each lease if both are established. An uncontrolled persistent privileged source requires verifiable cooperation or prevents takeover.

1. **Before first dependency.** Authenticate the loader, minimal broker, policy and fallback enforcement from an approved anchor. Before writing or validating them, protect every page they rely on, including code, data, stacks, CPU tables, EFI maps, epoch evidence, DMA/IR tables, invalidation queues and fault handling. Include copies, aliases and temporary allocations. A TPM measurement may bind configuration to known policy. It cannot prove inhibition of every source. If verifier memory could already have been modified, subsequent self-checks are circular. Passive STANDARD does not become an authenticated active path.
2. **During Boot.** The legitimate incumbent remains sole authority. Stage dependencies before ending boot medium use. Establish a barrier since inception on every path or independent inhibition of the master with prior transaction completion. Close reprogramming, wake, hotplug and resume paths. Define exactly what peers must retain. Blanket blocking of USB, storage or graphics would be dangerous.
3. **At the boundary.** Protect Boot-only scope evidence, complete final map, key, epoch and barriers. A failed EBS attempt voids the plan. No Boot Services after success. Cover callbacks and verify locks and absence of Runtime, SMM, ME or other writers. GCD identifies an allocator. _OSC grants only negotiated controls. Neither yields a whole unit. A persistent authority may act itself until a verified transfer point. Without exclusion preserve registers.
4. **Only after proof.** Approved policy could recognize the broker as sole successor for expired Boot resources and grant finite internal transition authority bound to this boot, distinct from driver leases. Reject importing or following opaque tables. Reserve anything still reachable. Preserve old protection until replacement is established, including on other units. Never replace a root solely because TES is clear. Never interrupt active translation. Ring 3 drivers cannot select arbitrary registers, pages or routes. No change to the 48 selectors.
5. **Failure and withdrawal.** Invalidate software rights, block rearming, maintain containment during purges and retain old and new pages and vectors if any outcome is missing. Kernel loss requires a safe hardware state persisting without it or an already qualified independent supervisor. No return after failure or reboot without withdrawal evidence. Quarantine prevents reuse. It cannot stop an unrestricted master. Blind rollback is prohibited.

### Outstanding transactions and interrupts

Both PCs advertise DRD/DWD, QI and IR. ESRTPS is absent throughout. Apply [I5 §§6.5.4–6.6](sources.md) per engine and traffic class.

| Obligation | Required completion evidence | What may escape |
|---|---|---|
| Stop masters | Identified legitimate holder or enforceable upstream inhibition. Freeze producers, new commands, rearming and wake. Acknowledge each engine’s idle state under its own rules and preserve necessary completion signals. | BME, delay, fault count or Transactions Pending alone cannot finish posted writes, internal management or an accepted disk command. |
| Possible PMR enablement | With draining support, PRS after enablement covers translated requests queued in the root complex as specified for PMEN. | Late PRS cannot date the operation or establish endpoint, peer or interrupt quiescence. |
| Untranslated memory DMA AT=00 including pass-through | Drain required before effective TES on disabled-to-enabled transition. For explicit removal verify scope, DR/DW, actual result and IVT completion or queued wait. Writes visible to CPU, read data fully fetched. | No automatic reverse credit on disablement. Fetched data may still return to the requester. No guarantee for peer destinations. |
| AT=10, device caches and PRI | Prove inactivity or control page requests, remove translations, obtain Device-TLB completion and write ordering, handle late responses. | IOTLB alone incomplete. A source able to forge or ignore protocol needs an independent barrier. |
| New pointer or context change | Fresh protected tables, default absent entries, checked ordering and visibility. On these units after root load perform ordered global context, applicable PASID, IOTLB and applicable HPT invalidations. Check correlated completion, faults and effective protection before release. | Earlier RTPS, clear FSTS or uncontrolled inherited queue cannot acknowledge this command. No unknown inherited table access. |
| IRQ | Mask at appropriate levels, preserve critical routes, exclude compatibility bypass, validate origin and destination, complete sufficiently scoped IEC invalidation, CPU barriers and handler completion on every core. Include shared INTx. | Remapped interrupt drain may end at local controller acceptance. Check IRR, ISR, handlers and routing before reuse. |

None of these steps justifies an unprotected gap between observations. Media hashes miss identical writes. Require command prevention, proof of no outstanding internal commands and independent observation on disposable substitutes. No FLUSH, shared reset or fault testing on real media.

## 3. Decision matrix

**D** demonstrable within the exact row scope. **C** conditional with indispensable evidence missing. **I** impossible by the specified mechanism on known hardware or with known observations. Acquisition methods are documentary or laboratory paths, never physical authorization. Common rows apply to both PCs.

| Guarantee | Mechanism | Available | Missing | Safe acquisition | Decision |
|---|---|---|---|---|---|
| Identify units and capabilities | DRHD, VER/CAP/ECAP/GSTS | P and W agree on six bases | Nothing for sampled instant | Offline replay | D |
| Confirm effective PMRs and bounds | EPM, PRS, two pairs, HAW | Two regions advertised everywhere, HAW 39 | Effective values, granularities, errata | Exact documentation and existing trustworthy trace. Future passive reading only with proven attribution and separate mandate, no write probe | C |
| Cover all sensitive memory | Common placement, complementary inhibition | Bounded calculation tested | Same-epoch protected map, exceptions and actual paths | Replay trusted loader trace or platform evidence against placement model | C |
| Retrospectively prove continuity from samples alone | Final observations | Two indistinguishable histories exist | Earlier history unrecoverable this way | Model counterexample. Require independent assurance from inception | I |
| Authenticate broker, policy and pages | Verified chain, locked protection or prior inhibition | Inventories and passive diagnostics | Binding first code to protected memory, including failure | Published launch contract, versions and measurements bound to hardware exclusion | C |
| Infer complete hardware transfer from EBS alone | Boot Services termination | U transfers neither SMM nor outstanding operations | No EBS status describes these | Reject this inference, check agents separately | I |
| End Boot authority | EBS, Boot-only scope and exclusive lock | UEFI rules and lab verifier | Producer class, callbacks, SMM/Runtime, no rearming | Platform review and independent ownership trace, stale key model | C |
| Preserve memory and peers | SID/alias closure, upstream protection, exact RMRR rights | W scopes and exceptions | Live consumers, other paths, inherited pages | Per-engine contract and graph per traffic class, isolated adversarial tests | C |
| Neutralize inherited DMA | Inhibition, per-class drain, invalidations | Capabilities above | Correlated acknowledgments and no rearming | Vendor traces and late responses on isolated doubles | C |
| Prevent all internal writes | Command prohibition and control of storage queues | Functions identified | Safe initial state and preservation of other functions | Boot path evidence and independent command witness on disposable substitutes | C |
| Preserve and contain IRQ | IR, source validation, IEC, CPU purge | DMAR sources and IR advertised | Actual routes and generation-specific purge | Model forged SID, INTx and late interrupts, compare required routes | C |
| Revoke even on failure | Persistent barrier, shutdown, pinning and purge | Quarantine modeled | Autonomous persistence, proof before reuse | Failure state analysis and simulated driver then broker loss | C |
| Use Abort DMA as immediate replacement | ECAP.ADMS | Bit absent on all six | Supported mechanism | Offline capability check. Do not attempt mode | I |

### Dynabook first

I219-V13 00:1f.6 on the root bus. FED91000 loaded a pointer (RTPS=1) with TES=0, as did the other three units. Ten of 18 functions in its scope have BME set. The conservative set includes 21. **DMAR 05, bit 2 set**, provides a favorable indication. Firmware declares platform-initiated DMA restricted to RMRRs at handoff. This historical Windows indication covers neither every hostile device nor earlier operations nor future SMM writes. The sole declared RMRR concerns integrated graphics on FED90000. No implied right for Ethernet, USB or NVMe on FED91000.

| Guarantee | Mechanism | Available | Missing | Safe acquisition | Decision |
|---|---|---|---|---|---|
| Verify BAR0 inclusion | Parent window and translation | [84400000,84420000) within [6A000000,84420000), zero translation | Nothing for geometry | P and previous delegation study | D |
| Delegate child alone | Exclusive end of Boot producer, no aliases, RO/NX/UC | PI reports an image holder | End of all competing rights on 32 pages | Document bridge role and reservations. Model collisions and map changes | C |
| Reclaim FED91000 | Common barrier, previous writer gone, bounded dormant root replacement | GSTS 40000000, RTPS alone | Prior protection, ownership and persistent access, old objects unreachable | Exact exit contract including ME/SMM, inhibition or PMR since load and verified succession | C |
| Preserve NVMe 58:00.0, USB, iTBT and graphics | Maintain contracts and exceptions, block external paths | Separate FED84000/85000, graphics FED90000 v4, 72 MiB RMRR | No disk commands, end of loader USB use, control of ports 07.0/07.1 and graphics | Verifiable dependency matrix and firmware policy. Leave independent units intact while accounting for their RAM access | C |
| Maintain interrupts | IOAPIC 2 and HPET 0 routes | Declared SIDs 00f7/00f6 | Provenance and gap-free transition | Actual routing analysis and switch model with pending interrupt | C |
| Transfer MAC and PHY exclusively to Ring 3 TGP | PXE/SNP stop, management arbitration and bounded broker | D0, COMMAND 0006, BAR denied | ME/AMT, wake, queues and PHY rights | Agent documentation and exclusion. Replay contention and withdrawal. SWFLAG or DRV_LOAD alone insufficient | C |

**Dynabook decision.** The decisive obstacle precedes Ethernet programming. What prevents DMA writes to the first verifier and tables before takeover given all four sampled TES bits were clear? Require a documented answer covering intervals, all four paths and exceptions. Another final snapshot cannot answer this. Stop this path if the platform cannot provide demonstrable prior protection.

### MSI separately

Killer E2400 03:00.0 behind A113 00:1c.3. GM107 GPU 01:00.0 behind 00:01.0, separate Wi-Fi branch 02:00.0 behind 00:1c.0. Separate parents cannot establish absence of internal complex routing. Both zero GSTS samples establish no quiescence. DMAR 03 lacks the bit 2 claim and requests x2APIC opt-out. Account for the actual negotiated mode.

| Guarantee | Mechanism | Available | Missing | Safe acquisition | Decision |
|---|---|---|---|---|---|
| Satisfy current mask 001D on A113 | ACS +4/+8, erratum checked in L | CAP 000F, CTL 0000, UF 0010 absent | Unavailable bit | Enumerate all 65,536 control words without writes | I |
| Isolate by actual path properties | RID validation, aliases, request and completion redirection, direct translation blocking or fully safe group | Topology and second A110 branch, controls inactive | Bidirectional internal routing proof including spoofed traffic | Complex diagram and errata, per-port rationale for required checks and independent adversarial test. No software ACS override | C |
| Exclude GM107 and protect ALX BAR | Proven external cut or complete group shutdown | Opaque VSEC, veto in place | Inability to reach pages, registers and IRQ or rearm | Wiring, filtering and failure persistence evidence. Reject groups sharing incompatible rights | C |
| Preserve FED91000 consumers | Cold takeover under continuous protection | 15 functions, nine BME, conservative set of 16, SATA 00:17.0, separate USB and graphics RMRRs | USB 00:14.0, storage and GPU continuity, command completion and initial protection | Justify both exceptions and simulate still-active peer | C |
| Maintain IRQ and withdraw ALX | Control routes and function | Declared IOAPIC/HPET f0f8/00f8, COMMAND 0007 | Actual sources, ALX idle and purge without shared reset | Platform traces and modeled withdrawal tests | C |

**MSI decision.** Missing UF alone cannot prove a particular root port permits P2P. It rules out the current mask solution. Another proof must cover each direction, traffic class and alias. A separate DID cannot filter a path bypassing the remapper. Grouping works only if every member is controlled and all internal communication remains authorized. The NVIDIA veto stands.

## Model scope

[Model](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/modele.py) · [Tests](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/test_modele.py) · [Results](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/resultats.txt) · [Replay](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/relecture.txt). The model handles intervals and proof obligations. It reads no registers. Both positive topologies, their pages, granularities, agents, acknowledgments and barriers are **synthetic**. No missing fact is injected into hardware verdicts.

* `placement` seeks common coverage by at most two aligned intervals on a supplied complete map with forbidden holes. For each ordering, the longest coverable prefix up to the first aligned obstacle leaves the smallest possible remainder. Testing this remainder with the other region suffices. The initial calculation accepted a range straddling 4 GiB in the absence of a hole. I5 describes the high region above or below that boundary. Numerical representation cannot establish straddling support on the PCs. The evaluated profile therefore requires each region on one side. Only a hypothetical placement variant explores crossing, with and without a fictional MMIO hole. Transition always rejects such a range. Real RMRR examples assert no actual placement.
* `bypass` finds a minimal residual directed path after removing only edges assumed to have proven cuts. Repeat per source, direction, target, class and epoch. The test graph aggregates peers and forbidden targets. Unknown closure fails. Simulated paths are not observed wiring.
* `evaluate` checks eight intervals from load to reuse. Each fact must hold throughout its interval including transitions. Ordered completion evidence is required for takeover, lease and withdrawal. Numbers are symbolic. The scenario assumes a constant barrier, cold or dormant target root and unchanged other units. Only two directional rights and a symbolic route are tolerated during lease and drainage. Missing evidence requires stopping or quarantine without reuse. This result expresses an obligation without demonstrating hardware enforcement.
* Tests cover individual omissions, ordering, replay, all 256 binary continuity histories, collisions, late access, holder loss and four deliberately inadequate rules. Three enumeration oracles check reduced geometry, placement and paths. Positive `MODEL_ONLY` means consistency of premises in this model. Trust, quiescence and failure persistence are external obligations. No liveness, exhaustive hardware coverage or resistance to hostile SMM follows.

### Results and decision limits

18 host tests passed on Darwin ARM64 with Python 3.15.2 and again with Python 3.12.16. Oracles compared 5,120 decodings, 5,985 placements and 729 reduced directed graphs. Of 256 continuity histories only the gap-free one satisfies the model with every other premise supplied. Each of 205 individual interval obligation removals fails the corresponding trace. The four faulty shortcuts accept stale RTPS, a pending interrupt, a competing writer with TES clear and missing initial protection respectively. The model rejects all four. All 65,536 ACS words are checked arithmetically.

Acknowledgments, map completeness, agent behavior and barrier persistence are supplied premises. The checker tests presence and modeled relationships. Forged input can therefore simulate success. Periods denote continuous guarantees rather than endpoint samples. The abstract machine controls no equipment, verifies no signature and cannot serve as an admission authority. No new QEMU or physical result. Unknown real obligations make both positive traces inapplicable to the PCs.

**Decisive counterexample.** A master modifies a broker page immediately before the first observation and then stops. A second history contains no modification. Identical later capability and status readings across the six units could not distinguish the histories. Even finding PMRs active at that instant would leave this possibility open. Resolution requires proven upstream protection or an independent trusted restart accounting for all relevant earlier effects.

## Alternatives and reopening threshold

1. Prefer standard hardware whose vendor documents isolation before loading, barriers maintained across EBS, exceptions and end of Boot agents. Require verifiable effective configuration, Ethernet port isolation, storage separation, source-validating IRQ remapping and protection surviving failure. A generic certification or Windows installation is insufficient.
2. Otherwise qualify on hardware with controlled boot, a dedicated controller on an isolated path, physically absent or independent storage, no concurrent management agent and verifiable early protection. A lockable upstream fence, independent protected region or hardware-protected launch must cover the same intervals. Late launch cannot repair prior media or peer history. This alternative qualifies neither PC.
3. On a future generation consider Abort DMA only with ADMS, supported mode succession, prior protection and no affected indispensable consumer. Verifiable firmware cooperation or a persistent supervisor is another possibility. Review trust, licensing and maintenance before any decision.

**First evidence to seek.** For the Dynabook request the handoff policy applicable to BIOS 2.90 and its configuration, with enforceable mechanisms supporting DMAR bit 2. It must identify when barriers become effective on each of the four units, who can change them, which pages remain accessible and what protects the intervals before and after EBS. A descriptive answer without verifiable state is insufficient. For MSI first seek the internal routing matrix for the Skylake complex and PCH with the exact bridge variants. These requests are proposed only. No third party was contacted.

**Reopen only on evidence.** Establish the protected chain from inception, gap-free coverage plan across all units, end of competing writers, peer preservation, drainage, interrupts and withdrawal on failure for a specific platform. Add the PCIe cut for MSI. Without these, no speculative development plan, repeated campaign or activation request. Decision submitted to MOE.
