# Private Windows evidence

The 1 December 2026 search of the local OS-archives directory found three generic release images with empty NOVALOGS slots and two network executable archives. No physical DMAR binary or complete PCI topology for either PC was recovered. Historical campaign records and earlier machine names were checked. Encrypted external archives were not opened.

| Computer | Available evidence | Missing to replay the decision |
|---|---|---|
| MSI GE62 6QC, E16J5IMS.11D | The Windows 5D summary reported valid DMAR, MCFG and APIC tables, two DRHDs, one ECAM window and one IOAPIC. Its candidate default unit U2 covered the E2400 at 03:00.0 and SATA, with no matching RMRR/ATSR in that analysis. | Raw tables, segment, bridges and bus ranges, xHCI scope, aliases and complete PCI paths. |
| Dynabook TECRA A50-J | I219-V13 at 00:1f.6. The earlier EFI inventory counted 21 PCI functions and reported VT-d refusal Table. | Raw DMAR and MCFG, DRHD scopes, RMRRs, segments and complete network/USB/storage hierarchy. The old message carries no byte offset. |

First look for an existing private NovaOS-ACPI-* directory in the original operator’s LOCALAPPDATA, including DMAR.bin, MCFG.bin, APIC.bin, local.json and synthese-moe.json. Check sizes and SHA-256 values offline. The old PnP summary selects Killer and SATA and cannot identify the Intel NIC on the Dynabook. The French companion contains the exact PowerShell commands for both PCs. [Commands and Microsoft references](collectes.md)

The historical ACPI script has SHA-256 `bcd868f7c00f1c1c5c36fae3e4f98453ee8269c74fa18d2b198f9efc493b3d81`. The new topology script was reviewed on macOS and has not been run on Windows in this campaign.

A separate owner decision is required for new physical collection. In a single Windows x64 PowerShell 5.1 session, run the existing ACPI collector and the PCI topology companion against its newly created private directory. Keep the existing execution policy. The latter records present PCI functions, parents, bus/device/function, location paths, hardware IDs, machine model, BIOS and hashes of available tables. It creates a new report and refuses overwrite. Keep instance IDs and private reports locally. Record errors, absent, malformed or duplicate tables and unavailable fields. Never combine observations from different boots as a single capture.

Check ACPI signature, length and checksum, then resolve MCFG segments, PCI bridges and DRHD/RMRR paths. PnP may omit segment or primary/secondary/subordinate bus registers. PCIROOT UID and the largest observed child bus cannot establish these fields. A future separately authorized passive EFI run can complement them. Windows data cannot establish DMA or IRQ isolation at the later NovaOS boot.
