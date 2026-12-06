# NovaOS v0.25.0 · Ethernet controller handoff

[Français](README.md) · [Per-machine rights](rights.md) · [Decision and protocol](validation.md) · [Reproduction](reproduire.md) · [Digests](SHA256SUMS)

**6 December 2026 · [Six physical passive passes](physical.md), 53 of 53 QR symbols.** Merge awaits engineering approval. Both physical activations remain denied. A8 stays closed. See [proposed handoff](strategy.md) and [Linux comparison](linux.en.md). Lab results below date from 5 December.

## Common image

Sources `3bb2224364962c7f1a8d4582821b1b1966d9cd10` based on `f4b80d766885fc37239760a6b58a28ffde3c5816`. Evidence is in the documentation commit. Two builds, full comparison of boot files and images, private archive read back. [Build manifest](construction.json).

* Relative path from the repository root `../OS-archives/v025-remise-ethernet/novaos-passif.img`
* Exactly 4,005,560,320 bytes
* SHA-256 `2ad2632e149232cf88723e0bd3e1388b7161437a272aba1d23af9283ff9dde7f`

## Executed path and limits

The Live kernel selects the PCI profile and inspects inherited state. Only when all ownership and exclusion checks agree does it read the allowed MAC words twice through temporary RO/NX/UC CPU mappings. Otherwise it records the denial. The [private QR extension](catalogue.md) carries the result without writing to the stick. No active Ethernet driver, arbitrary Ring 3 MMIO, additional DMA loan, IRQ route or root replacement on either PC.

The kernel broker has a bounded volatile register binding for ALX/TGP with page, identity, token and state checks. Tests exercised stop with the port closed, failures and quarantine on test memory. Writing requires prior exclusive handoff. This candidate has no OEM provider of such proof and no authorized physical caller. Draining an active physical engine, end-to-end purge and safe page reuse remain unproven.

**Defect fixed during this lot.** An overlapping PI descriptor shorter than a page escaped the coverage test. The [synthetic counterexample](contre-exemple-pi.txt) overlaps 256 bytes at BAR0+5800h. The permanent test now requires denial at the first ambiguous intersection before any BAR read, including on another page.

## Decisions from earlier hardware evidence

[R05 replay](relecture.json) checked four streams, 51 pages and two SHA-256 verified reports against all six units. Type 17 additions in this replay are synthetic. Historical observations convey no authority across boots.

| Computer | Blocker and evidence required |
|---|---|
| Dynabook, I219-V13 | FED91000 has RTPS=1 and TES=0. Owner unknown. Preserve all 18 declared functions including storage, ten with BME set, reservations and IRQ routes. Establish uninterrupted authority in this boot or a proven exclusive cold handoff. Prove MAC/PHY control and exclude management rearming. A free SWFLAG alone is insufficient. |
| MSI, E2400 | ACS CAP=000F and CTL=0000. Required bit 0010 would still be missing if all advertised controls were active. Aliases and peer traffic can join neighbours. Keep the GM107 veto. This path cannot activate safely without independent separation or control over the whole group while preserving other consumers. |

The [cumulative conditions](validation.md) include proof of teardown without transmission, stale-token rejection, invalidations and quarantine on uncertainty. The proposed future test would measure exactly one NV25 request and one reply on a dedicated cable with independent capture, guest digests and final checks of neighbours and storage. This image cannot enable that test.

## Results

| Scope | Evidence and limits |
|---|---|
| [Host tests](tests-hotes.txt) | Darwin ARM64 and Rosetta x86_64. Per architecture, 39 guard tests, 22 driver tests, 31 path tests, 24 handoff tests and 9 optical tests. Also 25 Python oracle tests. All 48 ABI selectors preserved. [Stack](pile.txt). |
| [Passive Q35](qualification.json) | Ten boots of this image across three menu modes and 1/2/4/6/8 vCPUs, including sparse APIC IDs and fragmented memory. Zero divergent pixels, 738 removals per case. Reassembled QR payloads, expected DRHD denial on this profile. No write or FLUSH delta on USB, SATA or NVMe during measurement. An eleventh boot reproduced R02 on the old control. |
| [HHDM](comparaison.json) and [R05](horloge.txt) | Three HHDM boots. The old copy misses the final entry at 4 GiB. Both corrected variants include it. Synthetic R05 clock replayed on both host ISAs. Old expiry at removal 4,379, corrected completion at 4,999. No new MSI timing measurement. |
| ArmVirt GICv2 | AArch64 kernel, full rendezvous at 1/2/4/8 vCPUs. This test excludes the x86 OEM path. |
| [Targeted](acteurs-cibles.json) and [final](acteurs.json) Ring 3 | Matching driver hashes. Each run exercised three profiles over two paths, 288 frames per case, eight rejections and CPU resource return. Model devices. |
| [Isolated active Q35](ethernet.zip) | 13 emulated 82574L cases with a distinct lab kernel, all checked with `--exiger-reseau`. Packet loss, driver loss, DMA, unexpected IRQ, revocation, quarantine, multiple domains and protected target denials. [Measurements](mesures-reseau.json) and [verification](verification.txt). |
| [NOVALOGS](novalogs-relecture.txt) | Offline replay of eight historical boots. USB transport unchanged and outside scope. No fresh export boot or physical write. |

In the 157,244 ms extended run, 642 frames went to the guest. Of 1,511 transmissions, 1,507 were delivered and four deliberately dropped. Captures measured recovery at 2,863,831 and 2,675,387 µs. These timings apply to the lab. Evidence includes [traces](traces.zip), per-boot PK, KEK, db and dbx checks, inactive copy removal and original store digests. No physical test or OEM change. See [references](references.md).
