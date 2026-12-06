# Controller ownership and broker limits

Analysis before the hardware results. [Real type 17 reports](physical.md) and the [handoff strategy](strategy.md) supplement the simulations below.

[Français](droits.md) · [Replay](relecture.json) · [Six units, CAP and ECAP](../v025-prise-ethernet/unites.json) · [Sources](references.md)

## What the hardware evidence establishes

Both R05 byte streams are historical. The [reader](../../../tests/ethernet_pci/rejouer_remise.py) reconstructs both encodings for each machine, compares the bytes and expected SHA-256 values and checks all six sets of registers. The offline type 17 append is synthetic. Only a new boot can supply the new fields. FED91000 denotes two different units on two separate machines. Their ownership decisions are independent.

| R05 observation | Dynabook TECRA A50-J | MSI GE62 6QC |
|---|---|---|
| Ethernet | 00:1f.6, 8086:15fc rev 20, TGP | 03:00.0, 1969:e0a1 rev 10, ALX B0 |
| Inherited COMMAND | 0006, BME set | 0007, BME and I/O set |
| Declared FED91000 functions | 18 including storage 58:00.0 | 15 including storage 00:17.0 |
| Functions with BME set in that set | 10 | 9 |
| Ethernet GSTS | 40000000 | 00000000 |
| Permission to program the root or grant DMA and IRQ | None | None |

BME describes inherited permission. It does not measure traffic. Declared functions alone cannot bound aliases or peer paths. Zero FSTS proves no drain.

## Dynabook

All four samples have RTPS set and TES clear. A root was loaded. Disabled translation reveals neither its owner nor table ownership and gives no authority to replace RTADDR. FED90000 (VER 40) remains outside the active legacy profile. Observing FED91000 (VER 10) permits no writes to the other three units.

An identified owner could remain the sole writer and supply a verified domain. Alternatively it could hand off the whole scope in a proven cold state. NovaOS has no hot import protocol with that owner. A passive read, ExitBootServices, elapsed time, disabling TE alone and a record from a prior boot cannot transfer ownership.

Cold handoff requires an identified platform producer **before** the old owner disappears. Maintain verifiable continuity within this boot, bound to the unit, holder and epoch. Freeze submissions, delegation, reprogramming and topology. Account for every SID, alias, firmware exception, RMRR, context, pending invalidation, IOAPIC source, MSI/MSI-X route and destination. Preserve every other consumer under that authority or refuse if continuity is impossible. The owner must close and drain all sources it can legally transfer, retire queues, account for posted writes and pending interrupts, and exclude SMM or management rearming. Never force cold state to satisfy the test.

The [guard](../../../boot/diagnostic-5u/garde.rs) checks new units twice in opposite order, bracketed by GSTS/FSTS. It requires the expected profile, QI and IR capabilities before optional registers, compatible protected memory state when applicable, and zero root, queue head, tail, address and IRTA words. The existing active path checks at initial takeover and again before publishing the root. An already owned NovaOS unit uses its own table checks. The diagnostic follows no inherited pointers. Persistent RTPS or any unknown consumer blocks cold handoff. Cooperation from the owner or another demonstrable platform transfer is then indispensable.

For TGP, D0 PMCSR, FWSM, MANC, STATUS, IMS, RCTL, TCTL, EXTCNF_CTRL and FFLT_DBG can reveal blockers. SWFLAG cannot exclude AMT/ME or prove lasting PHY ownership. The missing owner must exclude concurrent MAC, MDIO, PHY, management and wake access. PHY identity, rings, pending transactions and revision errata need authorized checks. No speculative reset, NVM access, MDIO command or destructive acknowledgement. A sample with no management indicator is insufficient.

## MSI

The bus register at 00:1c.3 (A113) places bus 03 downstream. Intel's split layout puts CAP at +4 and CTL at +8. Words at 144h and 148h give 000F and 0000. No reported control is active. Even the counterfactual CTL 000F lacks upstream forwarding bit 0010 required by the current 001D separation profile. This mask is a profile condition. Wider silicon capabilities remain unproven.

The [transitive closure](../../../boot/preparation-a8/perimetre.rs) retains siblings, bridge paths and known aliases. A cut additionally requires independent evidence for exhaustive aliases, translations, stable routes and no root bypass. An alias rejoins otherwise separate sets. The Live supplies no such cuts. The conservative group covers visible functions and may cross DMAR scope. Unknown dependencies remain blockers.

The GM107 VSEC at 01:00.0 stays opaque. Isolated CPU reads on two DRHDs grant no GPU activity. A different DID cannot filter direct traffic upstream of the IOMMU. Standalone NIC isolation cannot be established from this evidence. Either prove independent exclusion on this topology or account for the entire inseparable group under exclusive custody including GPU, storage, USB, routes, aliases, windows and engines. If neither preserves protected neighbours this configuration must remain denied. No ACS writes or assumption of an idle GPU.

## Connected operations

* The Live selects by class, identity and revision. Drivers stay in Ring 3 and remain stopped. The [reader](../../../kernel/src/memory/mac_passif.rs) can read actual BAR0 words through temporary RO/NX/UC CPU windows. This requires a stable ECAM chain, memory decode, D0, complete inventory without veto, direct CPU title without ambiguous translation, exclusions, free UC PI coverage and matching passes. Complex routing or an unknown owner blocks access. No MSI BAR access under veto. Available PCI findings remain exportable.
* [Profiles](../../../user/ethernet-pci/lecture_bornee.rs) fix all offsets. Only ALX +1000h and TGP +0/+5000h pages are needed. The initial check counted only PI spans enclosing the page. The [counterexample](../../../boot/preparation-a8/parcours_natif_tests.rs) added a conflicting 256-byte fragment at BAR+5800h. The probe still reported stable reads. The fix counts every intersection and refuses before the first BAR read. Tests inspect the actual pages touched.
* The [private broker](../../../kernel/src/hardware/physical_dma/port_oem.rs) and [kernel binding](../../../kernel/src/hardware/physical_dma/natif.rs) address volatile registers on previously assigned supervisor leaves. Under the unit lock the binding requires the current token, a single SID, no loan, live context or active route for the target, verified tables and exact UC physical-to-virtual correspondence on every page. The internal unsafe contract explicitly requires platform custody. **The Live has no authorized hardware caller.** Ring 3 receives no arbitrary address, mask or offset.
* The closed exercise requires BME and I/O clear, INTx masked, MSI/MSI-X disabled and engines initially idle. ALX preserves COMMAND, masks MAC interrupts and stops queues and MAC. TGP constrains SWFLAG acquisition and return, masks through IMC, checks IMS and stops RX then TX. Masked operations preserve unrelated bits. The historical model keeps its synthetic INTx transition separate. Inconsistency after engagement leaves the target quarantined. This exercise grants no TX authority and frees no page.
* Ownership evidence, stopping a genuinely active engine, external drain, end-to-end purge and physical revocation with safe reuse remain outstanding. The model exercises refusals and transitions in RAM. The emulated 82574L exercises a separate active lab path. Neither supplies OEM rights.

[Decision gates and first link](validation.md)
