# From VC rejection to conditional DRHD reads

[Français](attribution.fr.md) · [Report](README.en.md) · [References](references.md) · [Catalogue](catalogue.md) · [37 functions](population.md)

## Observations and cause

The [physical register](../qualifications-demarrage.md) records four successful passive boots on the parent. Both blocking words have ID 0002 and version 1. The upper field points to another offset within the same function. The MSI 8086:1901 bridge reports `00:01.0 +100=14010002`. The Dynabook NVMe controller reports `58:00.0 +150=26010002`. The words at +140 and +260 remain unknown. Numbers here are hexadecimal.

The [parent reader](https://github.com/NaviStorm/NovaOS/blob/7d7e9ea8f082063edc24b8f81582d37e91229f7a/novaOS/boot/preparation-a8/ressources_natives.rs#L637) reaches its generic denial before inspecting VC. Commit `ade09eb5` introduced that wording in this file. This only dates the message. The [differential test](../../../boot/preparation-a8/comparer_vc.py) feeds identical pages to the two readers. The parent rejects all eight at the first VC header. The candidate traverses both consistent descriptions. For each identity it rejects an unreadable first payload word, an unknown successor and a collision. The [results](hotes-bar.json) explain the software refusal. Both physical payloads still need observation.

The Dynabook now has physical evidence for both EFI exclusions on I²C functions 8086:A0E8 and A0EA. Pages of 4 KiB at 603D16F000 and 603D16E000 remain excluded despite BAR0=4/0 and MSE=0. BME=1 is inherited. No loan, IRQ or Serial IO target access follows. The previous [BAR rules](../v025-bar-inactives/attribution.en.md) still apply.

## Reader sequence

1. The [common reader](../../../boot/preparation-a8/ressources_natives.rs) limits each function to 4 KiB. It reserves the header, immediate successor, bodies and tables at DWORD granularity. Backward links may reach a free interval. Cycles, overflow, misalignment, incompatible sizes and unknown versions stop admission. The occupancy map catches collisions even in non-monotonic lists. Full chain checks precede reading arbitration phases.
2. [VC and MFVC](../../../boot/preparation-a8/canaux.rs) v1 describe traffic arbitration. ID 2 is the ordinary form. ID 8 requires multifunction function zero. With MFVC any accompanying VC must use ID 9. The check joins functions of the same device on the current bus. Duplicate roles and inconsistent variants fail. Streamlined VC 0035 and unknown variants remain closed.
3. Three words at +4, +8 and +c describe port capabilities, control and status. EVCC yields one to eight 12-byte resource triplets starting at +10. Check the low priority group, supported clock, advertised mode, default channel, active IDs and traffic classes. Yes/no/? masks use **resource ordinals**. A reported pending negotiation or table load leaves local state uncertain. Even stable local enablement cannot prove end-to-end negotiation. The peer is untouched.
4. Table offsets use 16-byte units relative to the capability. Reserve the largest advertised mode even when deselected. Read only the selected mode after rechecking geometry. VC schedules have 32, 64 or 128 four-bit phases and require enabled low group IDs. Per-resource modes cover 32, 64, 128 (two forms) or 256 phases of 1, 2, 4 or 8 bits. Port and function selectors remain local data. No selector is dereferenced. An ambiguous all-ones word, an undocumented selector or an out-of-page table fails closed. Some valid configurations outside this profile can therefore be rejected.
5. Two passes compare sampled words. The [kernel](../../../kernel/src/memory/mmio_passif.rs) reserves a reusable scratch buffer for 1,024 offset/word pairs before mapping. After unmapping it retains relevant observations with checked allocation. Changes in links, geometry or sampled schedule words between inventories stop attribution. This detects sampled differences. Transient changes between equal samples remain possible. Stability grants no DMA authority.
6. [Adjacent structures](../../../boot/preparation-a8/extensions.rs) account for role, advertised logs, substate count or maximum link width as applicable. Valid or associated RCLD memory links require an aligned RCRB page. This adds an exclusion against ECAM, PCI resources, MCHBAR and DRHD. Configuration links grant no ownership. Neither link is followed. ReBAR, SR-IOV, DevIdle, partial MCFG, bridges, SPI, EFI and PI keep their own checks.
7. The [diagnostic](../../../kernel/src/admission_a8.rs) prints available port words and resource triplets before the photographic summary. On VC refusal it can show already sampled words only. Record these lines if available. Missing output never establishes a zero value.

## Replaying all 37 functions

The [replay](../../../boot/preparation-a8/rejeu_bar/populations.rs) combines historical projections with the [four new records](../../../boot/preparation-a8/rejeu_bar/bbc3949a.txt). QR data, EFI titles and Windows resources keep separate provenance. The positive case fills gaps synthetically, including topology details, ownership, memory maps, VC bodies and successors. The MSI RCLD link to the DMI neighbour and the Dynabook L1 successor are stimuli. Tests vary titles, VC payload and RCRB targets and reject changes or collisions.

| Simulated population | Functions | Complete QR prefixes | Exclusions | DRHD order | Verified removals |
|---|---:|---:|---:|---|---:|
| MSI | 16 | 10 | 22 | FED91000, FED90000 | 5,951 |
| Dynabook | 21 | 16 | 28 | FED91000, FED90000, FED84000, FED85000 | 12,643 |

Both hosts reach MCHBAR and its decoders and corroborate each unit against DMAR, default scope first. All six **injected** responses give VER=10, CAP=1234, ECAP=a, GSTS=0 and FSTS=0. The reader also checks for a root and, where applicable, queue and interrupt table bases. This case supplies a present root and zero IQA/IRTA bases. No inherited table walk takes place. The model checks every unmap and the absence of accesses to SPI and sentinel targets. Counts refer to this simulation. Q35 separately exercises RO/NX/UC mappings and denies admission because it lacks an independent decoder. Only new physical evidence can change the observed **0/6**.

## Issues during testing

Reserving the next header earlier moved detection of an SR-IOV collision. The diagnostic now preserves the overlap reason. One initial negative fixture selected an advertised 128-phase mode. It now selects an unadvertised 64-phase mode. Both corrections have permanent host coverage. Neither establishes a hardware fault.
