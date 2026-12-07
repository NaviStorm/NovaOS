# Windows hardware inventory for the MSI and Dynabook

The project owner confirmed on December 1, 2026 that earlier Windows inventories included no binary ACPI capture. The same standalone script prepares the first acquisition on the GE62 6QC and TECRA A50-J. A physical acquisition requires owner approval. Active Ethernet A8 remains closed. [Script](../../boot/preparation-a8/novaos-inventaire-materiel.ps1) · [French operating procedure and test report](inventaire-materiel-windows.md)

## Run after approval

Copy the single PS1 into a private, local Downloads folder. Open that folder in Explorer and enter `powershell.exe -NoProfile` in the address bar. In Windows PowerShell 5.1 x64 run the following. A policy refusal should be referred to the owner.

```powershell
$script = '.\novaos-inventaire-materiel.ps1'
$expected = '53ea3fb7087bd3a4c2c4b683b0768d5aac5e6e031b3d99a5783a57f401371b07'
if ((Get-FileHash -LiteralPath $script -Algorithm SHA256).Hash -ne $expected) { throw 'Unexpected script digest' }
& "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -File $script
```

If the local default policy is `Restricted`, the owner may approve the hash-verified copy for this invocation only. After checking the digest above, use the same command with `-ExecutionPolicy RemoteSigned` before `-File`. Use a locally transferred copy. A file marked as downloaded from the Internet still requires a trusted signature. This setting expires with the child process. Group policy takes precedence.

Downloads receives a single verified ZIP named with the model, UTC timestamp and a random collision suffix. The console prints its name and SHA-256. The archive contains a text summary, a JSON inventory, the accepted ACPI binaries and a SHA-256 manifest. Keep the hardware archive private. There are no downloads or uploads.

## Evidence and limits

- ACPI checks include a unique signature in the firmware enumeration, stable size, declared length, checksum and record boundaries. DMAR remapping units, regions and scopes, MCFG bus windows, MADT processor and interrupt records, and the HPET address are decoded. Unsupported DMAR or MADT records yield a partial decode. Invalid tables are reported, including the digest if available. The read limit is 1 MiB per table or enumeration.
- PCI functions use inventory-local node IDs, including unknown devices. Parent links, vendor/device/subsystem/revision, corroborated PCI locations, driver versions and OS-visible allocations are exported. Unavailable properties remain unknown. NDIS identifies Wi-Fi, while local PnP data identifies Bluetooth radios, hubs and composite parents. The inventory excludes peripheral serials, MACs, IPs, SSIDs, paired devices, account and computer names, and keys. Firmware-provided model data and binary ACPI tables remain private.
- Windows supplies active core groups, affinity masks and SMT flags. Firmware supplies APIC identifiers. The report distinguishes boot type, BIOS release, Secure Boot, a DMA capability reported by Windows and firmware DMAR declarations. Effective per-device mappings, pre-boot DMA protection, hidden functions, bridge bus limits, and the Windows-thread-to-APIC mapping remain unverified. Device enumeration spans an interval and can change during hot-plug.
- Darwin ARM64, local PowerShell 7.7.0. All **37** synthetic checks passed, including C# declaration compilation, malformed inputs, topology, privacy and a single verified ZIP. Independent Python 3.15.2 checks passed for CRCs, SHA-256, ACPI sizes and checksums, topology and privacy sentinels. Windows PowerShell 5.1 x64 and the physical providers on both PCs await operator validation. Reproduction instructions and sources are in the French report.
