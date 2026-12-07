# NovaOS v0.25.0 · Common passive hardware candidate

[Français](README.md) · [USB preparation and operator card](operateur.md) · [Reproduction](reproduire.md) · [Evidence digests](SHA256SUMS)

**7 December 2026. [Six successful passive boots and 53 verified QR frames](physical.md).** [Replay the evidence](relecture-physique.md). Integration awaits MOE approval. Physical A8 remains closed.

## Preparation on 6 December 2026

No USB media written, no physical boot, no merge. Kernel, loader and drivers unchanged.

| Identity | Value |
|---|---|
| Source | `abd6ed0639f36eca99e6272cb21b9a8ff5b7a616` on `codex/v025-ethernet-physique-integre` |
| Private archive relative to OS | `../OS-archives/v025-courtier-passif/novaos-passif.img` |
| Logical size | 4,005,560,320 bytes |
| Whole-image SHA-256 | `965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b` |
| Targets | Same x86_64 UEFI image for MSI GE62 6QC and Dynabook TECRA A50-J |

Keep this image as the reference for all six boots. At archival the sparse file used 34,592 allocated 512-byte blocks, potentially shared. Remove only after a validated replacement and dependency checks. Evidence and recipe are public.

## Fresh checks

- Local and remote source matched at start. NovaOS outside documentation is unchanged from qualified code `4cd3817e`. Two complete builds in separate directories, byte comparison, matching whole-image digests and independent archive readback. See [build evidence](construction.json) and [image verification](controle.json).
- Both GPT copies, FAT32 ESP, EFI, kernel, menu, notices and eight empty NOVALOGS slots verified. All entries pin the same ELF by BLAKE2b. Loader configuration is bound. OEM signing remains unverified.
- The two unstripped working ELFs match each other. Their SHA-256 differs from the [earlier stack record](../v025-courtier-ethernet/pile.txt), so the initial text comparison failed. The earlier intermediate was cleaned and the precise cause is unknown. The measured prologue still uses 49,368 bytes excluding saved registers. This is a local check only. Independently stripping each ELF again yields exactly the previously qualified deployed kernel, SHA-256 `02c0b1d1f8e024de9828598a9f8e2951bebde501254f54966c9ec51d18608a21`. The entire image also matches.
- 75 tests passed on each Darwin target, native arm64 and x86_64 under Rosetta. R05 watchdog (1), inherited memory (1), handoff and exclusions (25), MMIO (16), native path (32). Both PEG replays match the control with DMA/IRQ/USB vetoes and twelve expected refusals. Two additional offline first-exchange verifier tests passed. ABI generator checked, 48 selectors.

## Critical regressions replayed offline

[Previous qualification](../v025-courtier-ethernet/qualification.md) covers the identical passive image, menu, architecture and restrictions. All 39 digests were checked. Trace, HHDM and mandatory network verifiers ran offline. No fresh VM or firmware copy.

| Area | Evidence and scope |
|---|---|
| Passive Q35 | Ten PASSIF OK outcomes. STANDARD, QR and raw QR, xAPIC/x2APIC, 1/2/4/6/8 CPUs including IDs 0/2/4/6. Full online masks before parking, stage 5 without error and at least two local IRQs. No missing rendezvous counter inferred. |
| Memory and refusal | Expected R02 on the old fragmented control. Corrected cases pass, high translation at 4 GiB and three archived HHDM boots. RO/NX/UC attributes and terminal removal recomputed from page entries and PAT on the instrumented STANDARD case. Zero uncertain withdrawals in all ten cases. |
| R05 | Progress and failure test rerun on hosts. [Historical clock](../v025-courtier-ethernet/horloge.txt) matches the fix control, simulated old failure at withdrawal 4,379 and corrected completion at 4,999. No physical timing claim. |
| Storage and network | Zero writes and flushes on three Q35 witnesses. Passive Ethernet captures contain only PCAP headers. Thirteen archived active Ethernet scenarios use a separate Q35 binary excluded from the image. |
| Other checks | QR reconstruction and pixel evidence verified. Four archived ArmVirt/GICv2 rendezvous checked for shared code. This image targets x86_64 only. |

## Security boundary

The [menu](../../../boot/preparation-a8/candidat.py) enters passive diagnostics. Embedded Ring 3 driver packages identify devices. Zero active Ethernet drivers, no new DMA or IRQ loan, no replacement of OEM roots. The [Q35 takeover path](../../../kernel/src/main.rs) requires an absent build feature. [Optical output](../../../kernel/src/admission_a8.rs) stays in RAM. Despite the USB observation dependency name, the Q35 export feature is absent. No native writes to NOVALOGS or internal disks. GM107 veto retained.

Virtual evidence cannot establish physical firmware behaviour, continuous DMA protection, takeover of an unknown root or OEM Secure Boot compatibility. No physical run, cable test, UEFI change, exhaustive stress test or repeated passive campaign. These limits describe the 6 December lab work. The following day’s physical report covers both laptops in passive mode.
