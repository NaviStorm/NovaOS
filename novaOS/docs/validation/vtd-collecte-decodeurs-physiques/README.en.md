# Passive VT-d decoder diagnostic candidate

**Engineering recommendation.** Submit one photograph-only boot per PC for separate approval. This generic x86_64 candidate reached its local halt on Q35. Physical ownership of the two MSI and four Dynabook DRHDs remains unresolved. Active physical Ethernet admission remains closed. [Français](README.md) · [Operator instructions](operateur.md) · [Reproduction](reproduire.md)

The archived regular file is `OS-archives/vtd-collecte-decodeurs-physiques/novaos-vtd-passif-4005560320.img`, relative to the project’s parent directory. Its complete length is 4,005,560,320 bytes and its SHA-256 is `f34db95b5f12cfc2575754a67d04a03c6bdf2c0786aec31b0d91667cd78a4025`. It contains primary and backup GPTs, the NOVAOS FAT32 ESP and the empty v2 NOVALOGS FAT32 volume. Accepted base f3669d42280613e19b313b598a8e494b43b144fc.

The final screen shows host PCI identity and revision, firmware-reported PCIEXBAR/MCHBAR, CAPID0_A and VTDD, engine and neighbouring window samples, EFI/PI inventory and exclusions. Each DRHD identifies the corresponding row of raw register samples. “actif” is the enable bit, “stable” means equal samples and “accord oui” means the enabled valid base matches DMAR. “ATTRIBUE” requires successful ownership, exclusions and register observation. Unread, unconfirmed and unstable samples remain distinct. A successful passive terminal verdict can coexist with all units refused. [Standard Q35 photograph](standard.png)

Only the existing temporary RO/NX/UC mapper can provide samples. It checks host profile, scope, fuse, live PCI windows, EFI/GCD, RMRR, RAM, APIC/HPET and CPU aliases. Values actually obtained survive a later refusal. After admission the reader observes VER, CAP, ECAP, GSTS, FSTS, RTADDR and the applicable IQA/IRTA registers. The root mode and presence of programmed structures may be shown. Table addresses remain private and no inherited DMA table is followed. Double sampling establishes stability only at the two observation points. [Register sources and admission policy](../vtd-decodeurs-natifs/README.en.md)

| Qualification | Observed result |
|---|---|
| Default Q35 boot, four xAPIC vCPUs | 4/4 online, no QR, zero active drivers, local halt. Host 8086:29c0 rev 00, EFI PCIEXBAR e0000001, MCHBAR zero. DRHD refused for lack of an independent decoder. |
| Second menu entry, two xAPIC vCPUs | 2/2 online. Vision decoded all 13 QR screenshots into 6,166 bytes with a verified digest. The final screen returned to the summary. [QR-mode photograph](qr.png) |
| Console | Automatic GOP resolution 2048 × 2048, 8 × 8 glyphs. Independent reconstruction from serial lines and reference glyphs matched all 4,194,304 pixels of each terminal photograph. |
| Confinement | Zero USB/SATA/NVMe writes. Stable block counters from nova_start to terminal halt. No traced PCI/VT-d writes, VT-d reads, xHCI commands, SATA or Ethernet events in that interval. Both network captures contain zero packets. All media hashes preserved. Firmware read 4,608 SATA bytes before kernel entry on each boot. |
| Inactive OVMF | One disposable store for the final campaign. All four trust databases were checked around both boots. The original hashes were verified after disposal. |
| Synthetic coverage | Native ARM64 Darwin and x86_64 under Rosetta each passed two presentation tests covering two/seven engines, missing/disabled/unstable values, acceptance/refusal, 14 MMIO tests and five register tests. The ABI still has 48 selectors. |
| Byte-for-byte reproduction | Separate loader/kernel build trees, identical PE, ELF, configuration and notices. A full comparison matched the exact archived disk to the virtual disk that booted. |

Secure Boot was inactive in this campaign. No physical boot, physical DMA guarantee, measured physical disk activity or Windows recovery result is claimed. The previously qualified positive mapper witness remains separate from the current standard Q35 refusal. [Measurements](qualification.json) · [Raw traces and QR pages](traces.zip)
