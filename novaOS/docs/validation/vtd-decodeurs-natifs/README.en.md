# VT-d aperture ownership after ExitBootServices

**Engineering decision proposed on 2 December 2026.** Accept passive decoder discovery for the studied Skylake-H and Tiger Lake-U host bridge profiles, with synthetic coverage of their routing decisions. The available physical evidence establishes ownership for **0/2 MSI DRHDs and 0/4 Dynabook DRHDs**. Both captures lack live engine base registers. Keep physical Ethernet admission, xHCI handoff and native NOVALOGS writes closed. [Français](README.md) · [Register catalogue and primary sources](sources.md) · [Measurements](mesures.json) · [Hardware inventory](inventaires.json) · [Reproduction](reproduire.md)

## Admission contract

Previously a narrow EFI/GCD allocation matching the DMAR pages could authorize observation. These records establish allocation and declared use and can share one firmware producer. Current admission requires a live engine-specific decoder, a matching hardware scope and a usable CPU resource. The historical FlatView witness uses a separate build option that conflicts at build time with the native USB diagnostic. [Kernel admission](../../../kernel/src/memory/mmio_passif.rs) · [Family profiles](../../../boot/preparation-a8/decodeurs.rs)

1. Validate the entire DMAR, device scopes and reserved regions against PCI topology. For each candidate require a unique declaration of its segment-zero 4 KiB page, an enabled PCIEXBAR consistent with MCFG, and matching ECAM identity, host class, revision and bridge registers. The exposed MCFG bus interval bounds the accessible part of PCIEXBAR.
2. Check CAPID0_A.VTDD, MCHBAR geometry and the EP/DMI windows. Reconcile pre-EBS PCI BAR and bridge resources with live configuration across **all 256 conventional device/function positions** of the root bus. A bridge window that could decode the target, an active ROM, a missing neighbour inventory or an unsupported extended decoder prevents a positive decision.
3. Read the relevant 64-bit MCH registers twice. Require one enabled, stable, aligned base in bits 38:12 and the expected device, root port or default scope. Check EDRAM, GDXC or REGBAR neighbours. Repeat bridge, decoder and neighbour checks around observation. Unknown geometry fails closed.
4. Require complete PI inventory and full-page coverage by eligible EFI UC MMIO or a suitable platform GCD resource. Compare EFI, PI, Limine, RAM, runtime regions, PCI BARs, bridge windows, ECAM, MCH, RMRR, HPET/APIC and existing CPU aliases. An uncovered hole supplies no authority.
5. On the BSP alone install a transient supervisor, read-only, non-executable UC leaf. Check its descriptor, issue aligned volatile reads, remove the mapping and invalidate the virtual address. The STANDARD profile assumes a faithful firmware handoff and stable hardware during the short observation. Sampling cannot attest an adversarial SMM transition between reads. No DMA, IRQ or write capability is issued.

The report separates MGAW and the SAGAW mask, translation capabilities SMTS/FLTS/SLTS, the root-table mode, and advertised versus enabled QI and IR. Root, queue and interrupt table registers are observed for presence. Effective domain membership, page owners, outstanding transactions and invalidation completion are still unknown. No pointer is followed and no W1C status is acknowledged. [Bounded reader](../../../kernel/src/hardware/physical_dma/lecture.rs)

## Evidence for each physical unit

The final column gives a computed address of a register to observe on a separately authorized passive boot. The DRHD address itself comes from the independently checksum-verified Windows ACPI table. Matching the two inventory sources identifies the same host bridge and revision across distinct boot epochs. [Offline replay](../../../tests/vtd_natif/rejouer_decodeurs.py)

| Host bridge | Declared DRHD | Scope | Expected register and computed address |
|---|---|---|---|
| MSI 8086:1910 rev 07 | fed90000 | endpoint 00:02.0 | GFXVTBAR +5400h at fed15400 |
| MSI | fed91000 | default and interrupt sources | VTVC0BAR +5410h at fed15410 |
| Dynabook 8086:9a14 rev 01 | fed90000 | endpoint 00:02.0 | GFXVTBAR +5400h at fedc5400 |
| Dynabook | fed84000 | subtree 00:07.0 | iTBT0 +7888h at fedc7888 |
| Dynabook | fed85000 | subtree 00:07.1 | iTBT1 +7890h at fedc7890 |
| Dynabook | fed91000 | default and interrupt sources | VTVC0BAR +5410h at fedc5410 |

MSI optical coverage is 17/25 pages and 8,160/12,000 bytes, with PCIEXBAR/MCHBAR e0000001/fed10001. Dynabook coverage is 23/30 and 11,040/14,266 bytes, with c0000001/fedc0001. MCFG covers buses 0–255 and 0–88 respectively. No live VT BAR value was captured for any of the six units. A future passive measurement would tie CAPID0_A, both or all seven engine registers, neighbouring decoders, full PCI/GCD exclusions and per-page decisions to one boot. Recollecting Windows DMAR alone would leave the gap open. The MSI xHCI RMRR and the boot controller identity on the Dynabook are separate handoff questions. Both default units also cover internal storage and Ethernet.

## Qualification

| Evidence | Outcome |
|---|---|
| Standard Q35, QEMU 11.1.4, inactive OVMF | Four diagnostic boots reached the terminal verdict. QMP observed an active PCIEXBAR, zero MCHBAR and, when present, a 560-byte VT-d device. The external reads occurred before the guest interval, with the CPU stopped. Zero guest VT-d reads in all four cases. A missing IOMMU produced an unresolved DRHD. Separate cases covered downstream NVMe and interrupt remapping. |
| Separate laboratory PE and ELF | On a fifth boot the harness verified the sole FlatView decoder on the supplied page before the first CPU instruction. With interrupt remapping offered the guest read VER, CAP, ECAP, GSTS, FSTS, RTADDR, IQA and IRTA. All eight values matched QMP and the trace confirmed widths and offsets. VER=10h, MGAW=48, SAGAW=06h, QI and IR supported and inactive. No inherited domain was attributed. |
| Independent CPU page check | During the witness read and at the terminal point, capture CR3, CR0.WP, EFER.NXE, IA32_PAT and the full reachable CPU page tables from ordinary model RAM. Walk every present entry, including large pages. Exactly one virtual address reached the register page during the read and none at termination. The supervisor RO/NX leaf selected UC in PAT. Two xHCI leaves and final removal were checked separately on the standard diagnostic. |
| Media and register effects | The virtual USB, SATA and NVMe witnesses retained their full digests on all five boots. Zero additional block I/O between kernel entry and terminal halt. Firmware had already read 4,608 SATA bytes at kernel entry. No VT-d writes or xHCI commands during the guest interval. The four standard diagnostics reached their QR fallback. |
| Host model | Two and seven engines, addresses above 4 GiB, swapped scopes, unstable, missing, misaligned and duplicate registers, unknown revisions, disabled capability, partial/contradictory reservations, RAM, BARs, RMRRs and aliases. Executed on native Darwin ARM64 and x86_64 under Rosetta. Physical Intel silicon remains unmeasured. |
| Historical evidence | Revalidated eight earlier xHCI runs including media removal, reconnection, cloning and changed LUN. SMP/SMT, xAPIC/x2APIC, ArmVirt GICv2, multi-domain VT-d, Ring 3 Ethernet/82574L ICMPv4, nsh, netctl, NOVALOGS 6C/v2 retain their historical scope. The current runs also exercise the console and optical fallback. The ABI registry retains 48 selectors. [Previous evidence](../mmio-vtd-remise-usb/README.en.md) |

During the first attempt the host observer looked up the ECAM container name in the flattened QEMU map. The decoded region is named `pcie-mmcfg-mmio`. That attempt stopped at kernel entry and the temporary store was checked and removed. Published traces cover the final binaries after the observer correction and ACPI checks. Actual QEMU emulation of a Skylake/Tiger Lake System Agent was outside the measured profiles. [Trace and CPU tables](q35.zip) · [Verifier counterexamples](../../../boot/novalogs/usb/test_temoin_aperture.py)
