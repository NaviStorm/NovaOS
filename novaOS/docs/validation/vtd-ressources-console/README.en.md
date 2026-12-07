# PCI resource attribution and the passive console · NovaOS v0.25.0

**MOE decision requested, 2 December 2026.** The same new passive candidate can record the first failing firmware operation and the raw host bridge readings on both PCs. A separate operator test is needed on each. The Q35 candidate demonstrated post-ExitBootServices (EBS) ECAM reads, checked against QMP. The physical Ethernet activation gate remains closed. Effective, isolated Ethernet on both PCs remains a release requirement. [Français](README.md) · [Physical observations](../qualifications-demarrage.md) · [Reproduction and operator card](reproduire.md)

## What the two machines established

The MOA used source image SHA-256 `6bdb117dafd0018bf9360e2a94dcea44380ba32ad7dfa801c38a942b1a60fd10`. Both PCs reached the passive OK verdict with zero active Ethernet drivers. Their PCIe capability readings came from firmware before EBS. The historical diagnostic displayed “PCI inventory incomplete” and “PCIEXBAR unavailable” on both PCs. Its output did not record the failing service, descriptor or bridge register. The first failing operation on each machine remains unknown.

| Observation | MSI GE62 6QC | Dynabook TECRA A50-J |
|---|---|---|
| CPU and memory | 4/4 xAPIC, stage 5, 0 errors, 2 local interrupts, 200 µs capture, 16,185 MiB usable | 8/8 x2APIC, stage 5, 0 errors, 2 local interrupts, 207 µs capture, 24,056 MiB usable |
| ACPI and PCI | Two RMRRs. DRHD FED90000 and FED91000 unattributed. ALX B0. HPET/PCI conflict | One RMRR. DRHD FED90000, FED84000, FED85000 and FED91000 unattributed. e1000e TGP |
| ACS and extended capabilities | ACS absent on 00:01.0, 000f/0000 on 00:1c.0 and .3, absent on the observed network functions | ACS 001f/0000 on 00:07.0, .1, 00:1c.0 and 00:1d.0. Firmware now decodes the first two bridges |
| MCFG from the existing ACPI inventory, checksum verified | Segment 0, E0000000, buses 0–255 | Segment 0, C0000000, buses 0–88 |

Replay on both Darwin host architectures found 16 PCI functions on MSI and 21 on Dynabook. Both hypothetical bridge-window completions still reject the isolation group for aliasing. [Verified MCFG geometry](mcfg.json) · [Replay results](rejeu-topologies.txt)

ATS/PRI/PASID capability and enable bits were 0/0 on the reported functions. Physical post-EBS ECAM reads, VT-d aperture ownership, initial DMA isolation and internal disk I/O remain unmeasured.

**Three distinct findings.** The previous loader issued a single all-or-nothing resource handoff. Failure of any PCI resource query also suppressed the bridge reading. A new failure-injection test confirms that the bridge evidence now survives a descriptor failure while the kernel still denies MMIO. The previous loader also confused a BAR’s PCI configuration DWORD offset with its PCI I/O protocol index. A 64-bit BAR occupies two DWORDs. The C fixture exercises a 64-bit BAR followed by a 32-bit memory BAR and an I/O BAR, checks the indices and extents and rejects a conflicting base. Finally, the old MCFG equality check would reject all three supported decoder sizes for the Dynabook’s 89 advertised buses. The matcher now requires containment and rejects conflicting or overlapping MCFG entries. Only the advertised buses may be read. The MSI’s 256 buses fit one supported geometry. Both physical bridge register values and the historical first failure still require evidence. [EFI fixtures](../../../boot/preparation-a8/test_ressources_efi.c) · [MCFG tests](../../../boot/preparation-a8/mmio_tests.rs)

## Acquisition and mapping

After GOP mode selection and before EBS, Limine records PCI I/O handles, root bridge resources, PCI bridge windows, memory BARs, active option-ROM status and the available DXE global coherency domain description. The versioned private handoff has a 136-byte header, proportional storage and a 1 MiB budget. The kernel retains support for the older handoff. Twenty stages identify completion, missing protocols, failing operations, descriptors, windows, BARs, active ROMs, the GCD map and budget exhaustion. Initial enumeration, identity or PCI-budget failures report a short reason. For subsequent resource stages, data include segment/BDF, detail, the firmware status where captured and a descriptor-specific reason. A BAR detail includes its index and offset. A partial snapshot grants no MMIO authority.

The host bridge profile determines the register offsets. For 8086:29c0/1910/9a14 the loader reads both halves of PCIEXBAR at 60h/64h twice. Skylake and Tiger Lake also supply MCHBAR at 48h/4Ch. Checks cover enable, supported 256/128/64 MiB encodings, width, alignment, stability, segment and MCFG range. Unsupported encodings fail closed. No BAR sizing writes, PCIEXBAR programming or physical VT-d writes are performed. The post-EBS kernel requires an exclusive, non-conflicting aperture and maps it UC, supervisor, read-only and NX.

The ordinary Q35 candidate read ECAM for RIDs 0010 and 0018, cross-checked against independent QMP observations. It refused VT-d reads at FED90000 because PI did not establish ownership. A **separate laboratory witness binary** used QEMU’s independently observed pre-CPU FlatView extent. Its VER was 10h, CAP 80d2008c222f0686h, ECAP f42h, GSTS and FSTS zero. RTADDR and IQA were unprogrammed and IRTA inapplicable. The physical candidate contains no witness aperture.

Linux v7.4-rc2 was read locally at `97d73c8251226cf27cc6656b4c542869bb8c69fa`. See `drivers/pci/probe.c:pci_read_bases` line 325 and `arch/x86/pci/mmconfig-shared.c:pci_mmcfg_intel_945` line 146. The latter is chipset-specific. FreeBSD releng/14.3 and EDK II stable202411 distinguish BAR registers from their assigned resources. NovaOS uses its own passive collector. [FreeBSD PCI](https://cgit.freebsd.org/src/tree/sys/dev/pci/pci.c?h=releng/14.3) · [UEFI PCI I/O](https://uefi.org/specs/UEFI/2.10/14_Protocols_PCI_Bus_Support.html) · [ACPI descriptors](https://uefi.org/specs/ACPI/6.6/06_Device_Configuration.html) · [EDK II enumeration](https://github.com/tianocore/edk2/blob/edk2-stable202411/MdeModulePkg/Bus/Pci/PciBusDxe/PciEnumeratorSupport.c) · [Intel and BSD references](../vtd-mmio-physique/comparaison.md)

## Console and measurements

The loader enumerates GOP modes per handle. It checks active EDID blocks and first tries the preferred detailed timing when offered. Subsequent choices are the explicit request, largest compatible pixel area, original mode and other usable modes. It checks the selected mode again, including format, pitch, span and overflow. Firmware mode selection may affect display hardware. Physical DMA ownership of the framebuffer remains unknown in STANDARD. [UEFI GOP and EDID](https://uefi.org/specs/UEFI/2.10/12_Protocols_Console_Support.html)

The reusable framebuffer console offers 8 × 8 and 8 × 16 glyphs. It wraps UTF-8 at character boundaries, renders printable ASCII and Latin-1, substitutes unsupported glyphs, and retains text in a bounded RAM journal. One row holds the verdict and page number. Scrolling and previous/next pages were tested in memory. The passive image has no keyboard authority. Quota exhaustion produces a visible **REFUS RAM** state.

| Width × height | 8 × 8 columns × rows, footer included | Evidence |
|---|---:|---|
| 640 × 480 | 80 × 60 | Q35 VGA, synthetic |
| 800 × 600 | 100 × 75 | Q35 VGA, synthetic |
| 1024 × 768 | 128 × 96 | Q35 VGA, synthetic |
| 1280 × 720 | 160 × 90 | Q35 VGA, synthetic |
| 1366 × 768 | 170 × 96 | Q35 bochs-display, synthetic. VGA discrepancy retained |
| 1920 × 1080 | 240 × 135 | Q35 VGA, synthetic |
| 2560 × 1440 | 320 × 180 | Q35 VGA, synthetic |
| 3840 × 2160 | 480 × 270 | Synthetic. Absent from the 30 VGA modes. Q35 fallback to 2048 × 2048 verified |
| 643 × 485 | 80 × 60 | Synthetic, incomplete edge cells |

**38 of 39 captures matched, with 81,946,960 independently checked pixels in matching captures.** All 30 advertised VGA modes were requested. At 1366 × 768 the VGA guest was given that width while QMP returned 1360 × 768 and 68,865 mismatching pixels. At the same requested size bochs-display produced 1,049,088 matching pixels. Its raw QMP RGB24 dump has two zero padding bytes per row, verified separately. In automatic mode this bench presents no preferred EDID timing and the candidate chooses 2048 × 2048. [1920 × 1080 screen](q35-1920x1080.png) · [Per-run measurements](mesures.json) · [Raw captures and controls](preuves.zip)

Q35 used 1,994–2,149 bytes of journal text, with 2,048 or 4,096 bytes allocated against a 131,072-byte ceiling. This measures the journal separately from framebuffer storage. The synthetic matrix covered nine geometries, RGB and BGR, two hosts, seven extra pixels per scanline, guard words, accented text, long reports, navigation, font changes and exhaustion. Full rendering/verification sequences took 866–21,555 µs on native Darwin ARM64 and 477–12,442 µs under Rosetta. These include the test checks and page redraws. [Renderer tests](../../../tests/console_rapport/tests.rs)

## Qualification scope

The new Q35 candidate reached HLT with 1/2/4/6/8 vCPUs, xAPIC/x2APIC, discontinuous IDs 0,1,2,4,5,6, IRQ0 masked, the Ring 3 manager, empty network captures and unchanged SATA counters during the diagnostic. Six SATA reads preceded EFI entry. No subsequent SATA operations occurred through halt. Two identical xHCI configuration writes occurred inside EBS. The monitored interval contained no SetVariable call. Darwin ARM64 and x86_64 each passed eight MMIO tests, eight handoff tests, eight GOP/EDID scenarios and EFI resource assertions. The AArch64 kernel built and the 48 ABI selectors were verified. ArmVirt GICv2, multi-domain isolation, SMT, individual withdrawal and frame return retain their historical evidence. [SMP and GICv2](../correction-regression-dynabook/README.en.md) · [Multi-domain evidence](../vtd-multidomaines-physiques/README.en.md)

Two historical 82574L sessions were verified from PCAP and console evidence, including ICMPv4 RX 1/TX 1, link state, real nsh, netctl port and a refused configuration change. ARP, NDP, IPv6, UDP and TCP on this specific port remain unqualified. Physical admission still requires independent RID/alias and ACS group evidence, resolving the MSI HPET conflict, ownership/arbitration of BAR and PHY, individual reset, RX/TX drain, interrupts, revocation and continuity of neighbouring devices. ALX and e1000e remain in Ring 3.

The common **4,005,560,320-byte** image has SHA-256 **`5abd30d5642146e9cebed5d372f562ec8c47e6257ad88d8cac5eb892e4497046`**. Independent builds matched. Reconstruction from the compact distribution matched the tested image byte for byte. All 84 firmware-store openings, including development runs, used one inactive 5M copy. The archive records per-boot trust checks, the final deletion of the copy, the integrity of the originals and shared-lock release.
