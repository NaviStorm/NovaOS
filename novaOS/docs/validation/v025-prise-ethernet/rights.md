# Ethernet custody and rights · v0.25.0

[Français](droits.md) · [All six register sets and hashes](unites.json) · [Previous physical validation](../v025-r05-msi/physical.md)

The two STANDARD records belong to the previous `e4b568fc` image. The [projection](projection.py) checks both hashes, identity, revision and declared scope. A DMAR scope count alone cannot establish an isolation group. Register values below are hexadecimal.

| Target | Unit | Functions | VER | CAP | ECAP | GSTS | Decision |
|---|---|---:|---|---|---|---|---|
| MSI integrated graphics | FED90000 | 1 | 10 | 1C0000C40660462 | 7E3FF0505E | 0 | Outside Ethernet path |
| MSI ALX B0 | FED91000 | 15 | 10 | D2008C40660462 | F050DA | 0 | No group custody |
| Dynabook integrated graphics | FED90000 | 1 | 40 | 1C0000C40660462 | 29A00F0505E | 40000000 | Outside active legacy profile |
| Dynabook ports 07.0 and 07.1 | FED84000 and FED85000 | 1 each | 10 | D2008C40660462 | F050DA | 40000000 | Outside Ethernet path |
| Dynabook TGP | FED91000 | 18 | 10 | D2008C40660462 | F050DA | 40000000 | Inherited root |

FSTS sampled zero throughout. Both Ethernet units advertise 39-bit MGAW, four-level walks, queued invalidation, both drains, interrupt remapping and extended destinations. A capability cannot certify completion.

* **MSI** `03:00.0 1969:e0a1 rev 10`, COMMAND 0007. I/O, memory decode and BME were inherited. Entry requires a prior handoff with I/O and BME closed. Even with clear GSTS the bridge paths (ACS CAP 000F, CTL 0000), aliases, RMRRs, GM107 and storage/USB neighbours need coverage. Keep the VSEC veto. Independently exclude bypass paths or control the entire inseparable group.
* **Dynabook** `00:1f.6 8086:15fc rev 20`, COMMAND 0006. All four units have RTPS set and TES clear. Never walk, overwrite or disable an inherited root. Require the owner to stop submissions, drain and hand off FED91000 sources, including firmware reservations and interrupt routes. Prove management exclusion and PHY custody independently of SWFLAG.

## Executed mechanisms

1. The [VT-d authority](../../../kernel/src/hardware/physical_dma/natif.rs) still requires exclusive platform custody, proven bridges and aliases, and drained sources. It freezes the sorted [scope](../../../boot/diagnostic-5u/garde.rs) of functions, owners, classes and interrupt sources. An affected bridge or reservation blocks a new root. A second domain may share a matching root with its own DID. Invalid requests confer no rights. Live OEM root takeover is unsupported.
2. Pinned configuration views are bound to PCI identities and revisions. The kernel checks VER/CAP/ECAP before the first root write and around table verification. A common mismatch detected there latches the unit unavailable even if the original values return. The provider must exclude concurrent reconfiguration and hotplug. Sampling cannot exclude an invisible change and reversal.
3. Immediately before normal emulated 82574L TX bus mastering, the kernel checks token, RID, borrowed pages, tables, DID and IRTE under the unit lock. Two COMMAND reads must agree. Only BME changes here. State is read back. Dedicated fault injections remain Q35-only. Withdrawal checks closed BME after drain, context removal, invalidations and hardware completion before reuse. Uncertainty pins frames. Software denial alone cannot prove physical shutdown.
4. The [driver and broker](../../../user/ethernet-pci/prise.rs) use two Ring 3 executables and family/revision selection. The manager independently checks identity, custody, domain, masking, purge, PHY and MAC idle. Under exclusion it compares, changes and reads back only ALX INTX_DISABLE or TGP SWFLAG. The private channel carries no arbitrary physical address. The legacy interrupt path must already be neutralised. The driver previously accepted an ALX 0002 → 0002 non-transition. Both ends now reject it. Custody is checked again after the two IPC observations before the first ring base.
5. Continuous RX replenishment previously looked like a lost loan even after normal shutdown. After stop and two samples, private message 19 version 1 carries two absolute LE64 counters. The driver consumes its port and may veto. The manager independently matches the FIFO range, checks other loans, revocation, invalidations, incarnation and sequence before restoring the single guarded bit. Matching modulo 256 is insufficient. Channel loss or an unknown reply requires retention. Corroboration allows a separate reclamation decision and frees no pages itself. Conservative withdrawal and the 82574L protocol remain. Update both private ALX/TGP endpoints together.

## Authority boundary

| Scope | Granted | Denied or missing |
|---|---|---|
| Passive image on both PCs | Conditional temporary RO/NX/UC CPU diagnostics | No active driver, new BME, DMA, IRQ, reset, media writes or OEM takeover |
| ALX/TGP guest executables | Test IPC, CPU copies and descriptors against a separate model | No evidence of physical bus traffic, PHY link, interrupt delivery or drain. Custody provider simulated |
| Active Q35 82574L | Instrumented kernel broker, leased virtual pages and interrupts, isolated peer | No raw Ring 3 hardware access. No inference for other MACs |
| ArmVirt/GICv2 | Boot regression coverage | No physical PCI Ethernet or VT-d qualification |

An OEM hardware evidence provider and a live ALX/TGP register broker connection remain missing. The live network portal specialises in 82574L. The Ring 3 model cannot act as production authority. A8 remains closed.

Local Linux 7.4.0-rc2, GPL-2.0, `drivers/net/ethernet/intel/e1000e/ich8lan.c` (SWFLAG acquire/release, lines 1877–1960) and `drivers/pci/quirks.c` (MSI/INTx quirk family, lines 3186–3217) inform local transitions. NovaOS independently enforces ownership. No GPL code copied. See [VFIO group boundaries](https://docs.kernel.org/driver-api/vfio.html) and [project references](../v025-r05-msi/references.md).
