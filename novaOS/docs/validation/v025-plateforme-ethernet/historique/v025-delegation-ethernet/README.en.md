> [Original / original](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-delegation-ethernet/README.en.md). Archive documentaire. Commandes, empreintes et résultats se rapportent au dépôt source. Documentation snapshot. Commands, checksums and results refer to the source tree. A8 fermé / closed.

# NovaOS v0.25.0 · PCI delegation and FED91000 handoff

[Français](README.md) · [Qualification](qualification.md) · [Reproduction](reproduire.md) · [Digests](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-delegation-ethernet/SHA256SUMS)

**Decision, 6 December 2026. Physical Ethernet remains denied on the Dynabook.** The current boot interfaces identify neither an authorised BAR0 grantor nor the owner of the inherited root. The new bridge producer check may clarify provenance. Even a match cannot supply either grant. Repeating the same photographic campaign cannot resolve this. No USB release for field testing, merge, firmware change, GM107 exemption or additional physical right. A8 stays closed.

Base `05fcadaa11474f43954bbcfbf7c67c2c33f7fd98`. Sources `b88e4675f8a248401091325a826bb256fd554bba`. The [physical observations](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-remise-ethernet/physical.md) apply only to earlier image `2ad2632e`. Neither PC was tested again.

## I219-V13 BAR0

With zero translation the 32 pages of [84400000,84420000) occupy the upper end of [6A000000,84420000), in hexadecimal. The old reader treated the enclosing PI allocation as a flat exclusion and independently required free PI coverage. Fact 1 establishes only an ImageHandle. It says nothing about release of the device.

* Before EBS the [loader](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/boot/preparation-a8/ressources_mmio.h) cross-checks the exact producer window, both GCD endpoints, Boot image code, bridge services and route. Fact 4097 separates this provenance from chipset authority. Whether Dynabook will return it is unknown. QR data grants nothing.
* The [native registry](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/boot/preparation-a8/ressources_natives.rs) reconciles the route, identity, complete BAR and unique parent. The [single-use grant](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/kernel/src/memory/delegation_mac.rs) requires an independently authenticated producer, boot, generation, final EFI key, map bytes, stride, successful EBS and continuous exclusion, including Runtime, SMM and interrupts. The kernel compares the fields and rechecks the epoch through completion. Self-reported data cannot establish the provider contract.
* The [MAC path](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/kernel/src/memory/mac_passif.rs) checks all pages, including untouched ones. Only the exact parent descriptor can be crossed for this child. Other collisions remain fatal. Free PI space alone no longer suffices. Two stable passes use temporary RO/NX/UC pages at +0 and +5000 and eight approved TGP words. ECAM is rechecked and removal required. Opening consumes the ticket even on failure. No whole-window mapping.
* Live supplies no ticket because no verified OEM issuer can call `Gel::recevoir`. The memory harness exercises success. Production deliberately refuses. Authentication of the principal remains the trusted issuer's responsibility.

## Root and consumers

The [previous report](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-remise-ethernet/preuves-physiques.json) shows GSTS 40000000, RTPS set, TES clear and a root present. Hardware accepted a root and reported translation inactive at sampling. Neither bit identifies an owner. The [broker](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/kernel/src/hardware/physical_dma/natif.rs) retains the full cold guard and brackets the final RTADDR check with GSTS immediately before programming under its existing exclusivity requirement. No inherited pointer is followed. Other historical test paths grant nothing to Live.

The [cooperative protocol](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/boot/diagnostic-5u/remise_plateforme.rs) preserves the root. It matches the local unit population, alias owners and domains, RMRRs and declared interrupt sources. Contracts, wider scope, pages and actual routes need independent authentication. Simulation reuses 18 SIDs including storage 58:00.0 and the IOAPIC 2 and HPET 0 source identities. Domains, owners, hashes, root and completions are synthetic. Real evidence must cover the conservative group of 21, ten observed bus masters, neighbours outside the unit and autonomous management.

1. The current owner reserves a non-replayable generation in quarantine before side effects. A clean refusal requires certainty. A lost reply leaves the freeze in place.
2. Under a single writer, stop submissions, purge interrupts, invalidate contexts and IOTLB, prove read and write drain, handle device and interrupt caches and wait for completion. Require completion or justified inapplicability per source. See the [Intel VT-d specification](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf) for drain and wait semantics.
3. Match epoch, map, owner, root, scope, sequence, stage and completion list. Transfer under freeze with no overlapping writers. Interruption or mismatch after reservation keeps quarantine and pinned pages. Success means closed custody only. No inherited root replacement, open domain, IRQ or page reuse.

The platform adapter must execute and prove the operations, surviving kernel loss. Only the harness supplies one. The verifier cannot freeze unknown firmware or manufacture acknowledgements. With TES clear, continuous protection must also be established before any future restart of submissions.

## MAC, PHY and next decision

The [shared decoder](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/user/ethernet-pci/lecture_bornee.rs) and [broker](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/kernel/src/hardware/physical_dma/port_oem.rs) distinguish link, concurrent management, SWFLAG, IRQ mask, RX/TX controls and idle indications. FWSM bit 6 describes reset coupling. It grants no PHY ownership. These indications cannot prove ring drain or interrupt purge. No indirect MDIO, MAC/PHY reset or arbitrary Ring 3 access. Withdrawal and contention tests use simulated registers. Previously observed BME set and INTx unmasked require checking former agents before resuming.

**Resume criterion.** Obtain a verifiable current-boot platform contract separately identifying the bridge producer, unit manager and MAC/PHY agents. It must support delegation, stopping, peer preservation, invalidations and revocation under one authority. Without an equivalent provider, safe handoff is infeasible on this firmware through the available interfaces. Stop this path. Other firmware remains unevaluated. Activation requires a separate decision. Integration requires both PCs to validate the boot changes and MOE approval.

## Evidence needed from the provider

| Verifiable current-boot evidence | Why the existing record falls short |
|---|---|
| Allocator mandate for 00:1f.6 BAR0 alone, UC reads, no other holder, invalidated on EBS retry | [GCD services](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) identify the allocating image. The [EFI map key](https://uefi.org/specs/UEFI/2.10_A/07_Services_Boot_Services.html) binds exit to a map. Neither grants the mandate. |
| Named FED91000 authority, control of competing writers, per-SID contracts and continuity and revocation through faults | RTPS, TES and a root address encode neither authenticated identity nor completion history. Walking inherited tables cannot supply ownership. |
| PXE/SNP stop and Intel management coordination protocol, independent drain and interrupt silence evidence | MAC bits are snapshots. SWFLAG covers neither the entire PHY nor the shared root. |

If the owner must remain resident, leave the entire unit under its control. Delegating a domain under that authority would need separate qualification and approval. This code stops before any such grant. New interfaces are internal to the kernel and harness. No new public SDK, IPC or syscall contract.
