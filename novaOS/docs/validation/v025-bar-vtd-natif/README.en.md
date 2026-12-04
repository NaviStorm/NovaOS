# NovaOS v0.25.0 · Native BAR attribution and passive VT-d reads

[Français](README.md) · [All 37 functions and provenance](population.md) · [Replay](reproduire.md) · [Digests](SHA256SUMS)

**Recommendation, 4 December 2026.** Retain the candidate for passive validation. Keep the branch open. The six successful unit reads are simulations. Neither PC has validated this binary. The new active network path still needs laboratory qualification. Physical network gate A8 remains closed.

| Delivery | Value |
|---|---|
| Parent and candidate sources | `274f685d355df05b049acda218f7fb688557c4cf` → `a4a9094a6086d0369de7c32775207c762195e954` |
| Existing branch | `codex/v025-ethernet-physique-integre`. No integration into `main` (`590cf1f995b1af25fe8664a7c5055890a8f94371`) |
| Private x86_64 image relative to the repository parent | `OS-archives/v025-bar-vtd-natif/novaos-passif.img` |
| Length and full SHA-256 | 4,005,560,320 bytes, `dce5dc0ee6d942842de2b1609fdb1db7822fd22ac038eff879d1191deba56c17` |
| Identity | Two byte-identical builds, four matching boot files, another comparison against final sources, full digest read back from the archive. [Manifest](qualification.json) |

### Physical record and cause

The [permanent register](../qualifications-demarrage.md) records STANDARD and QR on the Dynabook with the earlier `3a2e7e5e…` image. Both showed host 8086:9A14 rev 01, PCIEXBAR C0000001, MCHBAR FEDC0001, stable CAPID0_A F2006410 (VTDD clear), EPBAR FEDA1001 and DMIBAR FEDA0001. Segment zero covered buses 0–88 within a 256 MiB aperture. EFI, PI and root routing agreed. The 21/21 count described the EFI handoff. PI was complete. There were 28 PCI and 42 PI exclusions, three platform resources, 18 assigned resources, one unresolved envelope, 92 EFI descriptors and one RMRR. Native enumeration stopped after 17 verified removals with none uncertain, 0/4 DRHD admitted, no active drivers and no observed R02. Media checks and Windows return were unreported. The MSI availability exception permits development. Both machines and MOE approval are required for integration.

On the parent, one [return site](https://github.com/NaviStorm/NovaOS/blob/274f685d355df05b049acda218f7fb688557c4cf/novaOS/boot/preparation-a8/ressources_natives.rs#L339-L348) emits `type BAR ambigu`. The common message dates to `c2516cc627ba27321fd425f25b2cfc1d3397be32`. Three branches can reach it for a nonzero memory word.

| Condition | Synthetic stimulus | Current rejection for an advertised function |
|---|---|---|
| Reserved type, bits 2..1 equal 11 | +10 = 00000006 | Reserved memory type |
| Missing upper slot for a 64-bit pair | +24 = 00000004 for type 0, same rule at +14 on a bridge | Upper word outside header |
| Legacy below-1-MiB encoding outside its range | +18 = 00100002 | Invalid address range |

The [parent path](https://github.com/NaviStorm/NovaOS/blob/274f685d355df05b049acda218f7fb688557c4cf/novaOS/kernel/src/memory/mmio_passif.rs#L425-L460) runs through `recenser → explorer_plan → explorer → decouvrir → page_chipset → observer_liens → lire_une`. Either sample can fail. The closure records the position even on failure and propagates the error before the next page. The first rejection context survives. **For this specific message, 0000:00:00.1 identifies the page being decoded.** A later whole-population error can leave the last page as context alone.

The apparent identity and header passed initial checks. Existence of a device there, the offending word, its index, the sample and the underlying silicon response remain unknown. No alias has been demonstrated. Earlier QR fragments from both hosts show zero at +0C of 00:00.0, six zero BAR words and no sibling in the inventories.

The established software fault was unconditional probing of 256 functions per bus before identity reconciliation. The [differential test](../../../boot/preparation-a8/comparer_bar.py) compiles both revisions with identical inputs. In all three cases the parent reads .1 and rejects regardless of the multifunction bit. The candidate skips .1 for a single-function slot and rejects each encoding specifically if multiple functions are advertised. This proves a conditional software mechanism. The original register value and electrical cause remain unresolved.

### Reader contract

* Under conventional addressing, check identity, class, format and stability. When function zero is stably single-function, reject contradictory EFI siblings and omit unadvertised functions. Preserve holes and upper functions if zero is absent or multiple functions are possible. Reject unsupported active ARI forwarding. Require final population agreement.
* Type 0 exposes up to six BAR words, type 1 two. Bridge bus numbers and windows have their own formats. Reject CardBus and unknown headers. Descending PCIe links are supported, loops and overlaps rejected.
* Zero alone proves neither implementation nor length and confers no title. An outstanding EFI claim or typed memory BAR without a base blocks progress. Port I/O is separate. Disabled decoding does not free an exclusion by assumption. Reject enabled ROM. Never size a BAR by writing it.
* Key a 64-bit pair by its low word. Check type, width, size, alignment, bus/CPU translation, ownership and overlap. Windows and fixed resources preserve exclusions without granting general access. Match normalized offsets. Archived EFI query ordinals can differ from DWORD indices after a pair.
* Read ReBAR v1 without resizing. Check entry count, bounds, unique memory low-word index, advertised current size and agreement with EFI. Extended sizes beyond the first 28 bitmap bits require a documented decoder and tests. Reject them until then.
* The first census failure blocks subsequent admission for the boot. Report segment, BDF, last identity or link, and for a localized register its index or window, offset, identity, header, command, available raw words, EFI claim or ReBAR control and failing rule. Capture context during the read. Leave unavailable fields unknown. [Reader](../../../boot/preparation-a8/ressources_natives.rs) · [tests](../../../boot/preparation-a8/rejeu_bar/refus.rs) · [display](../../../kernel/src/admission_a8.rs).

Interface references include [UEFI 2.10 chapter 14](https://uefi.org/sites/default/files/resources/UEFI_Spec_2_10_Aug29.pdf#page=698), [EDK II PciIoGetBarAttributes](https://github.com/tianocore/edk2/blob/master/MdeModulePkg/Bus/Pci/PciBusDxe/PciIo.c) and [PCI-SIG expanded sizes](https://pcisig.com/PCIExpress/ECN/Base/ExpandedResizableBARs). The local Linux 7.4.0-rc2 reference, `drivers/pci/probe.c` lines 2828–2836 and 2875–2908, distinguishes ARI and conventional single functions. Read-only reference. No GPL code imported.

### From inventory to DRHD

The [MSI](../../../boot/preparation-a8/rejeu_bar/msi.pci) and [Dynabook](../../../boot/preparation-a8/rejeu_bar/dynabook.pci) projections retain factual fields. Originals stay private. The [extractor](../../../boot/preparation-a8/projeter_pci.py) checks member digests, DMAR/MCFG and QR prefix reconstruction. The 30 and 25 Windows resources including ports provide cross-checks only. The Dynabook card reader illustrates why Windows cannot supply EFI ownership. Its Windows base is 843FF000 and the QR shows 84300000.

| Source or result | MSI | Dynabook |
|---|---:|---:|
| Identities and classes | 16 | 21 |
| Complete 64-byte headers in older QR | 10 | 16 |
| Partial header | 00:1c.3, 4 words | 00:1f.0, 5 words |
| Usable EFI memory records | 12 | 14 |
| Simulated PCI exclusions | 22 | 28 |
| Verified simulated RO/NX/UC removals on the positive path | 5,951 | 12,643 |
| Simulated DRHD reads | 2/2 | 4/4 |

[Full population replay](../../../boot/preparation-a8/rejeu_bar/populations.rs) calls the kernel reader on in-memory pages. It prevents overwriting QR words. Missing fields use explicit stimuli or zero. Capabilities, windows, normalized claims, partial EFI/PI maps, DRAM limits, decoders and registers are constructed for testing. SPI command 0402 and BAR0 FE010000 come from an earlier reading. This cannot reconstruct all 92 descriptors, 42 PI exclusions or the unresolved Dynabook envelope. The earlier MSI report listed 23 exclusions. The missing owner is unknown. Matching the Dynabook count of 28 cannot establish range identity.

Ethernet assignment determines the first unit. All units participate in collision checks. After title reconciliation, ECAM, MCHBAR and stable decoder checks, the simulations reach FED91000 (VTVC0) then FED90000 (graphics). The Dynabook also reaches FED84000 and FED85000 (iTBT). Each read checks individual address agreement, exclusions, stability and removal. Injected values in hex are VER 10, CAP 1234, ECAP A, GSTS and FSTS zero. Root, queue and interrupt remapping state is limited to applicable registers. No inherited pointer traversal, VT-d changes, DMA loans, xHCI takeover, SPI access or NOVALOGS export.

Tests prohibit the SPI page and the 167 MiB from C5900000 inclusive to D0000000 exclusive outside the 89 MCFG buses. They alter each non-root claim in turn. Restoring the word in the same boot cannot clear the first rejection. Fragmented resources, bridges, non-monotonic capabilities, collisions and uncertain removals were retested. All positive reads depend on the supplied stimuli.

### Candidate qualification

| Executed check | Result |
|---|---|
| Q35 STANDARD and QR | 9/9 passive verdicts. STANDARD with 4, 1, 6 and 8 CPUs, QR with 2, plus both entries under fragmented and high memory. xAPIC, x2APIC with eight CPUs, sparse IDs 0/2/4/6 and 0/1/2/4/5/6 |
| Q35 inventory | 9 functions, six single-function slots. 738 verified removals per boot versus 780 previously, avoiding 42 sibling reads. No uncertain removal. Expected rejection because an independent VT-d decoder is absent |
| Media and network | USB/SATA/NVMe block counters unchanged in the measured interval, witnesses checked, two empty Ethernet captures per case, zero active drivers. Physical firmware behavior remains unknown |
| Display and QR | Spleen pixels matched. Three reconstructions of 13 pages and 6,166 bytes each. [STANDARD](standard.png) · [QR](qr.png) · [high memory](qr_haut.png) |
| R02 | Reproduced Occupied control. [Missing](hhdm-ancienne.png) at FFFF800100000000 with 180 of 181 entries copied after allocation. Fixed and compact loaders copied 181/181 and covered 4 GiB. [Comparison](comparaison.json) |
| ArmVirt/GICv2 | 1/2/4/8 CPUs, four complete rendezvous. ARM kernel regression coverage only |
| Darwin ARM64 native and x86_64 Rosetta | Memory, handoff, register, traversal, EFI, display and network suites. 48 selectors checked. [Logs and captures](traces.zip) · [results](hotes-bar.json) |
| Q35 Ring 3 actors without a NIC | [Six successes and eight rejections](acteurs.json) on the CPU model, including release and invalidation of derived rights |

The shared lock covered disposable inactive variable stores, one per campaign and profile. PK, KEK, db and dbx were compared around boots. Copies were removed and originals checked. An initial CPU-model attempt stopped before store access because the additional local sandbox blocked the load check via `ps`. The NIC-free model completed under the normal lock. Extra restrictions for the active bench now start after that check. Their independent preflight rejects IP sockets and permits the Unix channel.

### Experimental PCI Ethernet port

The 82574L laboratory profile reuses the service and codecs. One listener dispatches authorized tuples to separate streams with independent deadlines, a 120 s quiet period and distinct handles. The test grants two children across three tuples without ABI changes. The third SYN is denied at capacity and admitted after release. IPv6 payloads vary without rebuilding. Both DHCP server identities share the peer MAC. Switching requires T2, source/identifier agreement and preservation of address and prefix. Valid advertisements bound a SLAAC address and a gateway route, including a probe, second advertisement, off-prefix exchange and withdrawal. One peer models these roles. There is no router authentication, general discovery or LAN-wide DAD proof. References include [DHCPv4](https://www.rfc-editor.org/rfc/rfc2131.html), [DHCPv6](https://www.rfc-editor.org/rfc/rfc9915.html), [ND](https://www.rfc-editor.org/rfc/rfc4861.html) and [SLAAC](https://www.rfc-editor.org/rfc/rfc4862.html).

The [producer](../../../user/ethernet-pci/producteur.rs) joins two idle sample pairs and a checked MSI route under one ALX B0 or Intel TGP lease. Missing evidence, identity changes and inconsistent observations prevent handoff. Exclusive ownership is still needed to exclude changes that revert between reads. Simulated sources only. No qualified physical authority.

* **New host runs.** Three seeds per ISA, identical digests. Each seed exercised 723 outbound and 628 inbound in-memory frames, two simulated DHCP silences and two simulated TCP losses, 96 IPv4 and 504 IPv6 turns across four inbound connections including overlap, progress during losses, recovery and expiry. Simulated RA/TCP time was 159,650 ms. A repeated SYN-ACK while its ACK was still queued exposed a peer error. Only an exact duplicate with its response still pending is counted without replaying content. The [permanent test](../../../tests/vtd_natif/modele_flux.py) uses pipes and separate clocks. It excludes wall time, hardware and full guest IPC.
* **Historical evidence replayed.** The [930 frames](../v025-geometrie-ecam/ethernet.zip) remain intact. Both captures, three actual link drops, a 2,439 ms retry, 124,031 ms quiet period, 142,270 ms run, DMA domains, IRQ, revocation and quarantine were checked against that archive. The new filter accepts all 930 frames in their direction and rejects the opposite direction on both ISAs.
* **Outstanding.** The active bench kernel builds. Automatic review denied the emulated Ethernet campaign twice, including the confined variant, interpreting the passive mandate as insufficient for that run. It requires explicit confirmation after rejection. No new active capture. Wall-clock stability, extended guest SDK/IPC, actual loss regression and active DMA/IRQ confinement of this revision remain open. `--exiger-reseau` correctly fails here. The historical scenario remains mandatory in the next authorized run.

### Remaining physical validation

Once passive testing is authorized, verify the source digest, identify the USB medium and photograph STANDARD and QR on both PCs. Record the entry, first obstacle, BDF, offset, raw words, claims, geometry, DRHD, removals and verdict. Record omitted checks including medium read-back and Windows return. No physical run was performed here.

If 00:00.0 remains single-function with no EFI sibling, .1 should be skipped. A new BAR rejection on an advertised function should name the failing rule. Check trailing functions missing from QR, bridge windows, the excluded SPI resource, PI/EFI agreement and DRAM limits first. Then verify active decoders and each VT-d status independently. Require zero drivers, zero uncertain removals and a passive stop on both entries. A localized rejection photograph is useful. DRHD admission requires complete evidence and stable reads. A passive verdict never authorizes networking.
