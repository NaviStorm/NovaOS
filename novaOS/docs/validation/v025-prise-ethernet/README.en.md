# NovaOS v0.25.0 · Ethernet custody and teardown

[Français](README.md) · [Per-controller rights](rights.md) · [Proposed first exchange](premier-echange.md) · [Reproduction](reproduire.md) · [Digests](SHA256SUMS)

**A8 closed. Neither PC has permission to transmit.** The manager checks shared scope, final bus admission and return. Isolated drivers exercise acquisition and shutdown against a model. Only the emulated 82574L exercised actual device transfers in a VM. No physical transmission, physical device write or merge into main.

Tested source `2307d09eae04ddf72c088a7e68754e51490bcb6f`. The passive x86_64 image at `OS-archives/v025-prise-ethernet/novaos-passif.img` contains 4,005,560,320 bytes. Two builds compared byte for byte. Archived copy read back. Full SHA-256 `62f6a8ee7a571d38c8508b6246d63b48861ced55038faeca9c8d7bfd155c7d1c`. All three modes on both PCs still require validation before merging. The six physical R05 successes apply to the earlier image.

## Changes

* Installation binds each unit to its own capabilities, PCI identities and DMA/IRQ sources. Shared scope drift blocks continued reliance on that evidence. Cold admission remains restrictive around bridges and firmware reservations. Under lock, the last Q35 BME check verifies token, domain, tables and interrupt route. Uncertainty prevents ordinary return.
* Family and revision selection remain in user space. The [broker](../../../user/ethernet-pci/prise.rs) checks ownership around engagement. An unchanged ALX value could falsely confirm acquisition. Both sides now require the masked transition. The driver chooses neither the register nor the pages.
* Teardown mistook replenished receives for lost loans. After stopping, the driver returns absolute counters. The manager independently checks its ledger, revocation and invalidations. Mismatch requires quarantine. See [custody and loss tests](../../../tests/ethernet_pci/test_prise.rs) and [scope tests](../../../boot/diagnostic-5u/garde.rs). All 48 selectors remain unchanged.

## Qualification

| Execution | Result and scope |
|---|---|
| [Hosts](tests-hotes.txt) | Darwin native ARM64 and Rosetta x86_64 each passed 38 VT-d and 17 driver tests. The bench passed 25 Python checks and a separate PCAP comparator test on synthetic frames. During development the expected MSI graphics fixture result at 39 bits was corrected without changing the hardware criterion. |
| [Q35 Ring 3](acteurs.json) | Historical probe identified in the trace with this revision’s driver executables. Three profiles × two transports, 288 model frames each. Eight expected denials with rights closed. CPU copies cannot measure PHY link or device drain. |
| [Passive Q35 and ArmVirt](qualification.json) | Ten passive Q35 verdicts with 738 withdrawals each. STANDARD, compressed and raw QR, high and fragmented memory, dense and sparse APIC IDs, 1/2/4/6/8 CPUs across cases. Additional R02 control. ArmVirt/GICv2 completed rendezvous at 1/2/4/8 CPUs, covering boot only. |
| [HHDM](comparaison.json), [stack](pile.txt), [R05](horloge.txt) | Three HHDM variants rerun. Deterministic R05 replay on both host ISAs reproduced the old refusal then completed 4,999 withdrawals with a simulated clock. Three historical kernel runs and [R05 photographs](../v025-r05-msi/physical.md) remain previous evidence. |
| [Q35 Ethernet](ethernet.zip) | 13 isolated scenarios verified with `--exiger-reseau`. ICMP, UDP, MSI-X, two workloads, multi-ICMP, shared fault, DMA fault, unexpected interrupt, driver loss and SATA/NVMe/xHCI refusals. Checks cover teardown, reuse or retention and witnesses as applicable. No new protocol. |
| [NOVALOGS](novalogs-relecture.txt) | Offline replay of eight archived v2 boots, BOT commands, integrity and QR fallback. No new receipt, active USB boot or physical grant. |

The [verifier](verification.txt) reconciles emitted and delivered captures. The [extended workload](mesures-reseau.json) took 157,295 ms for 2,153 frames, including 642 towards the guest and 1,511 sent. The peer received 1,507 after four injected drops. IPv4 and IPv6 resumed after 2,858 and 2,659 ms respectively. The current shorter run had 931 frames, the replayed reference 930. Timings include deliberate waits and cannot predict physical throughput.

The separate active kernel was rebuilt and compared after stripping symbols as for boot. SHA-256 `0215ae94e75b2ef2983e08958855106c863e7418177e57b5c63fe46cb43eca86`. Sent and delivered captures are separate for the instrumented workloads. The campaigns used the shared lock and inactive firmware copies. See [traces](traces.zip) and individual manifests. Trust stores checked, originals intact, temporary copies removed. Private originals stay outside public evidence.

## Critical path

1. Obtain verifiable handoff covering all of FED91000. Resolve the inherited root, management agent and PHY on Dynabook. On MSI, exclude P2P bypass despite disabled ACS and the GM107 veto, or establish custody over the entire group. The [six observations](unites.json) prove neither condition. Both devices already had BME set.
2. Connect this authority and bounded register operations to the ALX/TGP hardware broker. The current provider is a model. Demonstrate stop, interrupt withdrawal and retention on uncertainty before considering transmission. Neither a lab profile nor a DMAR address proves custody.
3. Submit handoff and first exchange to MOE review. The procedure requires an independent capture, fresh challenge, counters in both directions and teardown evidence. No active test while either prerequisite is missing.
