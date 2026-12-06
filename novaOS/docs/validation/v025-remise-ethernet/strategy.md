# Proposed Ethernet handoff decision

[Français](strategie.md) · [Measurements](physical.md) · [Linux](linux.en.md) · [First exchange contract](validation.md)

**Prioritize Dynabook.** Develop a same-boot platform handoff through verified teardown without a cable. Keep the MSI veto in parallel. First determine whether a cooperating owner or verifiable platform guarantee exists for FED91000. Without that evidence another set of identical photographs cannot unlock rights. This proposal awaits review. This report implements and authorizes no active transition.

## Dynabook · a parent window and two ownership questions

Intervals exclude the upper bound. The QR links three software observations. Their firmware sources need not be independent.

| Source | Finding |
|---|---|
| PI/GCD | [6A000000, 84420000), type 3 MMIO, holder 1, attribute 1 UC, capabilities C300000000026001 |
| Root bridge configuration | Exactly [6A000000, 84420000), zero translation |
| GetBarAttributes on 00:1f.6 and native PCI | BAR0 [84400000, 84420000), final 128 KiB of that window. CMD 0006, BME set, COMMAND does not mask INTx. PMCSR 2008 indicates D0. MSI control 0080, enable clear. No proof of IRQ silence. |

The [pre-EBS classifier](../../../boot/preparation-a8/ressources_mmio.h#L555) encodes an ImageHandle and no DeviceHandle here. It further examines MCH, individual pages and ECAM. This large ordinary window falls outside those checks. Value 1 proves neither contention nor failed LoadedImage lookup. The [page guard](../../../kernel/src/memory/mmio_passif.rs#L470) encounters the PI exclusion without applicable chipset title. The [reader](../../../kernel/src/memory/mac_passif.rs) also requires unique free UC coverage. Removing only the first rejection would be incorrect.

A parent allocation by the bridge producer would explain these values. [EDK II PciHostBridgeDxe](https://github.com/tianocore/edk2/blob/master/MdeModulePkg/Bus/Pci/PciHostBridgeDxe/PciHostBridge.c#L552) illustrates this handle pair. OEM identity remains unknown. See [PI GCD services](https://uefi.org/specs/PI/1.9/V2_Services_DXE_Services.html).

**Proposed subrange contract.** Before ExitBootServices, link ImageHandle to a verified boot image, its bridge management code and the HostBridgeResourceAllocation instance enumerating this unique RootBridge. Check parent path, open protocols and agents, PciIo function, BAR, translation, windows, reservations and persistent owners. Require explicit delegation of the subrange and exclusion of competing users including Runtime/SMM. A driver name or handle alone is insufficient. Bind a single-use record to this incarnation, the final valid EFI map and successful handoff. Invalidate on EBS retry. After EBS cross-check ECAM, D0, path and all exclusions without firmware callbacks.

Introduce distinct delegated subrange title in **both** page and coverage checks. Preserve the entire parent reservation against others. Require one chain per byte. Reject holes, even partially overlapping competing allocations, cache aliases, inconsistent translation or unknown ownership. Validate every page before any read. Limit the initial grant to existing permitted words on pages +0 and +5000, temporarily RO/NX/UC. This conveys no write or DMA authority.

## Unit and controller authority

FED91000 reports a root present, GSTS 40000000, RTPS=1 and TES=0. The other three units also have RTPS set. No inherited pointers were followed. FSTS was zero at sampling. Exported IQ and IR presence indicators are clear, which proves no purge. Bridge proof cannot establish root ownership. Identify a provider **while the previous owner can still respond**. Retain the kernel broker as arbiter with two Ring 3 family drivers.

1. **Prepare without grants.** Obtain a complete trusted plan bound to unit, boot, epoch and tables and pages of known provenance. Reconcile all 18 declared functions, aliases and the conservative set of 21. Preserve storage 58:00.0, RMRRs and declared IOAPIC 2 / HPET 0 sources 00f7 / 00f6. Verify actual routes separately. Ten functions in scope have BME set. Account for all sources including out-of-band management. A self-issued receipt from the observer is insufficient.
2. **Choose a single writer.** If an approved persistent owner can continuously prove effective translation, isolation and revocation, delegate a narrow domain under that owner without touching RTADDR. Otherwise require explicit release of the whole unit, no other writer, proven source stop and drain, preservation or safe transfer of each neighbour contract, no internal writes or global interruption. Prepare a closed replacement plan and invalidations offline. Forbid switching across any unprotected interval. If RTPS persists the current cold guard must still reject. A distinct transition for an identified, released root requires design, qualification and approval. **No compliant provider identified on this firmware.** Without cooperation or an equivalent verifiable OEM contract, stop before programming the root.
3. **Control MAC and PHY.** Require PXE/SNP consumers stopped and autonomous rearming excluded. Verify FWSM, MANC, management mode and PHY permission before requesting active control. Later, under bounded authorization, arbitrate SWFLAG with readback and release, distinguish DRV_LOAD from exclusivity, check MAC stop, PHY state and errata without global reset. No indirect PHY access today. A busy lock, unresolved agent or unverified shutdown blocks progress.
4. **Install only after proof and approval.** Default-deny domain, context and direction-limited ring pages, acknowledged invalidations, source-checked remapped IRQ without INTx fallback. Preserve exact neighbour rights. Delegate typed operations bound to SID, holder and epoch. No unrestricted BAR in Ring 3. The current binding requires prior closure. Both PCs have inherited BME set, so actual owner-mediated stop is indispensable.

## MSI · isolate the path or stop

ALX 03:00.0, BAR0 [DF100000, DF140000), CMD 0007. A113 at 00:1c.3, neighbouring A110, CAP 000F and CTL 0000. Generic upstream forwarding bit 0010 is absent. The [Linux difference](linux.en.md) suggests proof by port role. For requests and completions, establish revision-specific PCH, DMI, root and PEG routing, actual applicability of upstream forwarding, source validation, aliases and direct or translated paths. Require specifications and independent negative tests showing no bypass before recognizing equivalent separation. Simply reducing the mask to 000D or programming it is excluded. Current CTL fails even that value. No ACS write authorized.

No root observed on FED91000 gives no release of its 15 functions, nine with BME. Protect the conservative set of 16, storage 00:17.0, USB RMRR at 00:14.0 and IRQ sources f0f8 and 00f8. Keep the GM107 veto at 01:00.0. To exclude it from Ethernet admission, prove it cannot target protected pages, routes or registers or independently rearm. Otherwise control the whole group including proprietary effects. If neither is feasible, mark this topology ineligible. If separation becomes provable, apply the same handoff, ALX stop with idle checks and one high address window for descriptor rings. Never reset a neighbour.

## Next decision

First qualify parent/child title and single ownership offline using existing evidence. Inject owner substitution, EBS map change, late alias, third-party route, agent loss, interrupted switch and failed purge. Require zero writes before commitment. On uncertainty after commitment, block new commands, isolate and retain pages, vectors and tables in quarantine without blind restoration. Timeouts never substitute for acknowledgement.

**Continuation criterion.** Require two independent lab decisions. Proven parent ownership with an exclusive child BAR must allow only the specified reads. A loaded root with TES clear and no owner must still block every write even after the first proof succeeds. On a cooperating model then exercise delegation and revocation under neighbour load, comparing contexts, routes and counters before and after. A simulated provider cannot qualify OEM firmware.

Request hardware involvement only when it can supply or exercise the missing contract. Seek separate approval for any active operation, even without cable. Before transmission prove stop, capability withdrawal, stale token rejection, DMA/IRQ shutdown, posted write drain, context/IOTLB/IEC and applicable device cache invalidation, local purge and unaffected neighbours. Only then submit the [first measurable round trip](validation.md). Without a root provider or MSI separation, present a per-machine feasibility decision and avoid another observation-only candidate.
