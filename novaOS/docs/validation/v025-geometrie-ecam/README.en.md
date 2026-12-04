# NovaOS v0.25.0 · ECAM geometry and VT-d qualification

4 December 2026 · [Français](README.md) · [Sources and provenance](sources.md) · [Replay](reproduire.md) · [Digests](SHA256SUMS)

**Proposed decision.** Once authorised, run both passive entries, STANDARD and QR, on each PC. Wait for all four results and engineering approval before integration. **Physical network A8 remains closed.** The model reproduces the refusal caused by the MCFG length and verifies the fix. The next obstacle on each PC still requires measurement.

## Shared x86_64 image

| Item | Value |
|---|---|
| Candidate sources | `5ad1f524c83a9cfaa519e1286aae7fc4f0242b2e`, based on `35f5155e67b4aaf8cafcc6b280d8259fbd6787c6` |
| Private file relative to the repository parent | `OS-archives/v025-geometrie-ecam/novaos-passif-4005560320-3a2e7e5e.img` |
| Logical size | 4,005,560,320 bytes |
| Full SHA-256 | `3a2e7e5eb9ca0aa728c43f55965a0e8580a9d6885ea697a2e52f28b4d54ffa79` |
| Reproduction | Both builds produced identical copies of all four boot files. The full images matched byte for byte. The archived image was hashed again. [Details](qualification.json) |

Retain this deliverable until superseded and validated on both PCs. Initial APFS allocation was 16,352 KiB. Published evidence supports offline replay. The separate active network lab kernel has a different digest and is excluded from the image.

## Refusal and fix

The [physical register](../qualifications-demarrage.md) records both successful Dynabook boots of the previous image `f84e5830`. EFI enumerated 21 functions but the diagnostic stopped before its first unmap. The root route was corroborated while the PI owner remained unknown. The MSI was unavailable. The exception permits development only. The [Intel source correction](sources.md) distinguishes the Rocket Lake document from the Tiger Lake profile.

Commit `60af5dbc240e71d27a2d8e49dcfebde817f85c98` introduced an equality test in `Observation::route_ecam`. For a single entry starting at zero, it required `(last_bus + 1) << 20` to equal the size of PCIEXBAR. Native enumeration also required a single entry. This conflated reserved space and published buses. Q35 and the recorded MSI geometry cover all 256 buses and therefore mask this error.

On the Dynabook, the [verified Windows table](sources.md) describes buses 0–88. Observed register `C0000001` decodes 256 MiB at `C0000000`. The 89 MiB candidate interval ends immediately before `C5900000`. Its last possible page starts at `C58FF000`. The remaining 167 MiB up to `D0000000` stay excluded and inaccessible.

The [paired experiment](comparaison-ecam.txt) compiles both readers against the same reduced fixture, varying only the last bus. The old reader reaches four units at 255 and reproduces the observed refusal with zero unmaps at 88. The new reader reaches four units in both cases. Its 2,426 simulated unmaps include one extra bridge probe. This isolates the cause of the message. Injected maps and MMIO values cannot predict subsequent hardware results.

### From advertised buses to permitted reads

1. **Decoder capacity.** Check enablement, size, alignment and end. Keep the entire aperture excluded, including gaps and the unadvertised tail.
2. **Reservation.** Check EFI, PI, PCI and platform resources, Limine memory, RAM, ACPI, RMRRs and neighbouring windows. The corroborated PI route in the fixture also requires the complete reservation, exact EFI MMIO range without virtual alias and compatible attributes. An unknown owner alone fails.
3. **Description.** The [plan](../../../boot/preparation-a8/geometrie_ecam.rs) treats each segment and interval independently. MCFG specifies a bus-zero base. Compute `base + (bus << 20) + (devfn << 12)` even for nonzero starts. Check bounds before reading. Reject inversion, overflow, contradictory segments, physical overlap and duplicate bus assignments. Gaps stay inaccessible.
4. **Reachability.** The [walker](../../../boot/preparation-a8/ressources_natives.rs) needs separately proven roots. It follows bounded bridges and checks identities, population and stability. An advertised bus can be unreachable. Tests cover multiple segments and bases, two roots, a nonzero start and the MSI non-monotonic PCIe chains. They exercise all 256 bus numbers in three segments at both function extremes.
5. **CPU attribution.** The [reader](../../../kernel/src/memory/mmio_passif.rs) checks the host bridge, decoded memory, MCHBAR and neighbours, stable decoders, competing BARs and DMAR scopes. Internal SPI behind DMI remains excluded. The model checks that its page is never read. Contradictions block dependent operations.
6. **Rights.** One temporary BSP page, read-only, non-executable, uncached. Check translation and removal. Uncertain withdrawal stops further reads and retains quarantine. The candidate grants no DMA or IRQ lease, activates no driver, writes no NOVALOGS data and performs no xHCI takeover.

Plan storage scales with entries. The upstream ACPI parser retains its 32-entry early-boot resource guard and refuses larger tables. Raising it needs memory budgeting and larger table tests. The Intel profile recognises 64, 128 and 256 MiB below the 39-bit limit. It produces a root proof for segment 0, bus 0. Multiple roots and independent decoders are exercised in the model. The kernel refuses an additional root without its own producer. No rule selects a PC model.

## Reaching VT-d registers

Try the Ethernet unit first while retaining every exclusion. Recheck decoders before and after each individual read. The [bounded reader](../../../kernel/src/hardware/physical_dma/lecture.rs) samples VER, CAP, ECAP, GSTS and FSTS twice without acknowledging faults. RTADDR, IQA when QI is present and IRTA when IR is present stay opaque. Only presence and applicable mode are used. No inherited DMA pointer is followed.

| Declared address | Source and scope to corroborate at the next boot |
|---|---|
| FED91000 | VTVC0BAR, default unit including Ethernet on both PCs |
| FED90000 | GFXVTBAR, graphics function 00:02.0 on both PCs |
| FED84000 | iTBT0, Dynabook 00:07.0 subtree |
| FED85000 | iTBT1, Dynabook 00:07.1 subtree |

**Model only.** The [native path test](../../../boot/preparation-a8/parcours_natif_tests.rs) reaches 4/4 with 2,425 simulated unmaps and 2/2 with 1,337. It checks order, register values, forbidden addresses, decoder change and stop after uncertain withdrawal. Collisions in the last decoder page remain fatal even beyond the last bus. The separate 21- and 16-function topology replays retain their alias-based activation refusal. These tests use different inputs and address different questions.

| [Gate](../../../AGENTS.md#niveaux-dadmission-des-pilotes) | Physical status and laboratory scope |
|---|---|
| 1 Discovery | Historical identities and tables. Confirm current population. |
| 2 CPU attribution | Geometry fixed. Each live aperture still requires corroboration. |
| 3 Passive reads | Positive register tests simulated. Passive Q35 refuses its DRHD without an independent decoder. |
| 4 DMA | Active lab domains and withdrawal only. Physical aliases, permissions and drain remain unproven. |
| 5 IRQ | Lab remapping and injected fault. Physical routing, masking and purge remain open. |
| 6 Exclusive handoff | Model checks lease and PHY evidence. Physical ownership and inherited transactions unknown. |
| 7 Activation | Isolated lab only. Denied on the shared image. |

## Regressions rerun

| Check | Current result |
|---|---|
| [Passive Q35](qualification.json) | 9/9 verdicts, 1/2/4/6/8 CPUs, xAPIC and eight-way x2APIC, sparse IDs at four and six, STANDARD and QR, fragmented and high allocations. Nine functions. 780 checked unmaps per boot, 7,020 total, none uncertain. Independent CPU page-table sampling covers instrumented STANDARD. |
| [R02 and HHDM](comparaison.json) | The fragmented control reproduces Occupied. The high control [reproduces Missing](hhdm-ancienne.png) at `ffff800100000000`. After an EFI split the old loader copies 180 of 181 entries and drops RAM starting at 4 GiB. Both corrected variants copy 181/181. Boundary translation verified. Both delivered entries pass. |
| Console and [traces](traces.zip) | [STANDARD](standard.png) and [QR](qr.png). Zero differing pixels across nine 2048 × 2048 final screens. Host Spleen and pagination tests cover nine sizes including 1920 × 1080 and two colour orders. Three complete optical reconstructions of 13 pages and 6,166 bytes each. Digests vary with the memory map. |
| Passive media | Counters unchanged between observation boundaries, zero bytes written, SATA and NVMe sentinels intact, entire USB image compared. Firmware had already read 4,608 SATA bytes at the first STANDARD boundary. Both Ethernet captures are empty. No inference about physical PC I/O. |
| ArmVirt and hosts | GICv2 at 1/2/4/8 CPUs, four complete rendezvous. EFI, MMIO, PCIe, host actor and protocol tests on native Darwin ARM64 and x86_64 under Rosetta. All 48 ABI selectors unchanged. No new public interface. |
| Variables and lock | Serial campaigns under the shared lock. One inactive copy per campaign and profile. PK, KEK, db and dbx checked on each run, originals verified and copies removed, including preliminary runs. No active Secure Boot run or OEM changes. |

## PCI Ethernet in the isolated lab

The lab 82574L kernel distinguishes TX and RX completions. Losing a transmitted frame leaves the offered receive buffer with the device. The Ring 3 driver returns credit after completion and matching interrupt. The service handles two application channels, incoming traffic and timers independently. Segment order depends on applications and the peer clock. Addresses, peer and quotas remain lab-specific. No external network connection.

- [Two captures and logs](ethernet.zip). One incarnation, 930 frames over 142.270 seconds between first and last peer events. 611 guest transmissions, 319 returns. The receiver gets 608 transmissions. The link discards transmissions 7, 8 and 25 before processing, two renewals and the first IPv4 TCP data. Replay compares bytes and order separately per direction. It rejects 319 individual reply mutations and one substitution shared by both witnesses.
- DHCPv4 and DHCPv6 succeed at T1, lose the next renewal and complete T2 about 8 seconds after the first successful renewal. IPv4 broadcasts DHCPREQUEST with ciaddr. IPv6 sends Rebind without a server identifier. Only the delegated server can reply. An IPC failure is distinct from link silence. Deadlines start at transmission. Resolution is denied after expiry.
- Separate Ring 3 IPv4 client and IPv6 server. IPv6 makes progress during IPv4 loss. Retransmission after 2.439 seconds. One listener accepts again after 124.031 seconds, with an early probe and timed waits in between. Three connections of 96 rounds of 48 bytes deliver 13,824 useful bytes each way. The extra socket beyond quota is refused. Orderly shutdown and process exit. One child at a time per listener in this profile. The independent test peer knows expected messages. General load, failover to unknown servers and permanent production service remain unqualified.
- Twelve positive or negative Q35 profiles. The long run records 1,148 MSI remappings, eight pages returned to CPU use and final FSTS zero. ICMP, UDP, MSI-X, coexistence and single-domain failure replayed. The separate delegated read-only test storage continues to progress. DMA fault, unexpected IRQ and lost driver prevent reuse. Refusals for AHCI, NVMe and xHCI without handoff. Driver, service and applications remain separate.
- [ALX B0 and Intel TGP producers](acteurs.json). On host, removing each item of evidence or changing the lease or PHY at the final check causes refusal. The Ring 3 probe combines its historical kernel with candidate drivers, six model runs of 288 frames and eight revocation faults. No physical ALX or TGP measurement.

The [final check](oracles.txt) passes 16 Python tests. Two checks added after the original 14 reject geometry missing from one boot and replacement of the destination capture by pre-loss transmissions, among other cases. Historical 178-frame evidence still passes its own profile and fails the new requirement as expected.

[Preliminary discrepancies](preliminaires.json). Tests corrected an empty registry fixture and a DHCP response with the wrong gateway. The first network trial requested 60,000 ticks beyond the 15,000 IPC bound. The first client exited with code 3 and the probe timed out. Waits are now bounded and repeated, the port closes before waiting for expiry and the observer detects failed processes. The next trial lacked a post-loss capture. Only the final dual-capture campaign supports the measurements above.

## Next passive hardware criteria

After authorisation verify the source digest and dedicated medium identity. Use the same image and both entries on each PC. Photograph the summary. Record entry, bridge, geometry, first exclusion and range, last function if available, each DRHD result, unmaps and terminal verdict. Retain useful QR data on refusal. Record omitted checks, optional readback and Windows return. No hardware boot was performed for this delivery.

Expect 89 of 256 buses on the Dynabook and 256 of 256 on the MSI if their MCFG tables are unchanged. Require no R02, zero uncertain withdrawals, zero active drivers, a passive terminal verdict and individual reasons for any refusals. Clearing the original message alone cannot qualify VT-d. A contradiction, out-of-scope access or missing verdict stops the affected qualification. Physical MSI validation, actual register access and gates 4–7 remain open.
