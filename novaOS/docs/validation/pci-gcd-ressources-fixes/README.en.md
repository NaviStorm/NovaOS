# Fixed PCI resources and the firmware GCD map

**One passive x86_64 candidate for the GE62 6QC and TECRA A50-J.** The standard diagnostic and optional QR collector share a **4,005,560,320-byte** image. Full SHA-256 `7f6044f8459e74228869566c5a9ebcbaced6ee708c18f0a2e0567514971b1114`. The retained file is `OS-archives/pci-gcd-ressources-fixes/novaos-passif-4005560320-7f6044f8.img` beside the repository. A disk reconstructed from the four staged boot files was compared byte for byte with the disk used in Q35. [French report](README.md) · [Measurements](qualification.json) · [Evidence checksums](SHA256SUMS)

## Physical observations and their scope

The owner confirmed terminal completion and zero active drivers on **8d458527** for all four combinations of computer and boot entry. MSI reported 33 EFI descriptors, global GCD check 3 and two denied DRHD units. Dynabook reported a single End Tag for SPI BAR0 and four denied units. The initiating cause of the original physical R02 remains undetermined. This candidate was exercised in the lab. [Physical register](../qualifications-demarrage.md) · [Previous R02 evidence](../correction-r02-inventaire-pci/README.en.md)

## MSI — the indirect call that was refused

The observed host bridge was 8086:1910 revision 07, PCIEXBAR `E0000001`, MCHBAR `FED10001`. Reaching check 3 means the loader found one DXE table under its PI GUID and accepted the readable extent, signature, size and header CRC. It refused the address of `GetMemorySpaceMap` **before the call**. NovaOS had initialized the displayed status to zero. The old photograph omitted the entry address, EFI type and attributes. A descriptor count cannot distinguish the possible underlying causes.

The candidate reports table and entry addresses, the failing predicate, EFI type and raw attributes. It checks a current memory map, valid descriptor geometry and unique coverage of the entry by a Boot Services Code or Runtime Services Code page with RP and XP clear. Reason 17 means null, 18 outside the map, 19 invalid descriptor geometry, 20 multiple coverage, 21 unsupported memory type, 22 RP, and 23 XP. Geometry failure can concern a descriptor elsewhere in the map. Type `ffffffff` means that no type was observed. These checks rely on firmware declarations under STANDARD.

The PI alternative uses the independently checked entry of `GetMemorySpaceDescriptor` in the same validated table. It walks contiguous intervals from zero to the CPUID physical address limit with bounded storage, then compares a second full walk, including owners and attributes. Gaps, errors, changes and early end retain the refusal. Local reason 24 indicates failure to establish a complete stable walk. The result passes through the usual PI exclusion checks. The UEFI Loaded Image Protocol describes an image’s base, size and code memory type. Mere inclusion in that range cannot establish the function identity or effective execution permissions. Q35/EDK II provided an admissible global service in this run. MSI’s service layout remains to be measured. [DXE table](https://uefi.org/specs/PI/1.8/V2_UEFI_System_Table.html) · [GCD services §§7.2.4.5 and 7.2.4.8](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) · [UEFI Loaded Image](https://uefi.org/specs/UEFI/2.10/09_Protocols_EFI_Loaded_Image.html)

## Dynabook — independent bounds for the integrated SPI controller

The host bridge was 8086:9A14 revision 01, PCIEXBAR `C0000001`, MCHBAR `FEDC0001`. EFI returned bytes `79 00` for BAR0 at 00:1f.5 while PCI configuration reported `FE010000`. The list ends before any memory descriptor. Intel documents the 8086:A0A4 integrated SPI controller of the on-package 500-series PCH at D31:F5, class 0C8000, with published revisions 00/10/20. The Dynabook Windows inventory records 20. The hardware specification fixes BAR0 at 4 KiB, 32-bit memory, and defines Memory Space Enable in the command register. Windows reported FE010000–FE010FFF at a different time. [Intel device and revision table](https://edc.intel.com/content/www/xl/es/design/ipla/software-development-platforms/client/platforms/tiger-lake-mobile-y/intel-500-series-chipset-family-on-package-platform-controller-hub-datasheet-v/007/device-and-revision-id-table/) · [Intel 631120-002 §§7.1.2, 7.1.5 and 7.1.7](https://cdrdv2-public.intel.com/631120/631120-002.pdf) · [Hardware inventory](../../../tests/fixtures/hardware/dynabook-tecra-a50-j/inventaire.json)

The profile checks identity, class, revision, header and BDF on the discovered root. Two configuration reads must agree on identity, class/revision, command and BAR. Only a valid initial End Tag can substitute this independent evidence for a missing memory descriptor. A conflicting EFI descriptor fails. Admission requires a programmed, aligned 32-bit memory BAR and a consistent host translation fully covered by a produced root window. No machine-specific address supplies missing evidence. The prefetch bit grants no rights. The photograph includes raw BAR, command, MSE and CPU address. With either MSE value the page stays excluded. MSE reports the PCI decode setting. The candidate does not probe the device to test that setting.

The mapper applies the exclusion before allowing ECAM, MCHBAR, DRHD or a normalized xHCI window. It also excludes both legacy BIOS segments and every upper BIOS decode mirror covered by the chipset’s BIOS Decode Enable register, regardless of its settings. Tests cover interval edges and adjacent pages. The loader only reads SPI PCI configuration. It does not access SPI MMIO, BDE or flash.

## Partial inventory and interpretation of the photograph

The private handoff reports enumerated identities, fully processed functions, bounded PCI exclusions, assigned resources and envelopes whose owners remain indeterminate. Counts describe the visited portion. If a resource has unknown extent or translation, the rest of the walk remains unknown. Observations from a failed walk survive for display but supply no MMIO ranges to the mapper. A proven exclusion with known bounds can coexist with further checks of disjoint resources. Each DRHD has its own decoder, DMAR and exclusion decision.

Commit `54de8e43ee099cc20fdbe6fc5f7854439fec94b6` introduced the two rejection paths. Git history alone cannot date the first OEM failure. Host fixtures replay global check 3 with a valid DXE table and a synthetic XP entry, and the reported End Tag paired with a programmed SPI BAR. XP illustrates one possible MSI outcome. Q35 does not emulate the Dynabook PCH.

## Fresh qualification

| Check | Result and boundary |
|---|---|
| Q35, both entries, SMP and APIC | Seven candidate boots reached the passive terminal verdict. Coverage included 1/2/4/6/8 vCPUs and xAPIC/x2APIC. Both entries passed with injected fragmentation and APIC IDs 0/2/4/6. The older kernel reproduced `Occupied` and R02 with the same 4,224-byte split. |
| Console and QR | Seven comparisons against the 8×8 font, zero pixel differences. Each of the two QR runs yielded 13 optically decoded pages, reconstructing a 6,166-byte report. |
| CPU mappings and media | On the standard boot the observer checked all four page-table levels, CR0.WP, EFER.NXE and PAT at the two passive xHCI reads. Pages were read-only, supervisor-only, NX and UC, and unmapped at the verdict. QMP and USB/SATA/NVMe hashes confirmed zero writes during the observed boots and no further block I/O between kernel entry and the verdict. Earlier firmware SATA reads were visible. Ethernet captures contained no frames. |
| ArmVirt/GICv2 | A dedicated AArch64 virtual CD exercised 1/2/4/8 vCPUs. The test matched the compiled and emulated GIC, checked task progress, rendezvous and AP parking. Both architectures’ original variable stores retained their hashes and temporary copies were removed. |
| Host tests and ABI | EFI C fixtures and 30 Rust tests passed on Darwin ARM64 and x86_64 under Rosetta. Checks include absent routes, unknown revision, changing BAR, disabled MSE, unstable or incomplete GCD maps, page boundaries and conflicts. The ABI generator passed and the selector count was 48. |
| Historical limitation | Limine previously exhausted its allocator at 192 MiB before kernel entry. This case was not rerun and remains open. |

The reproduction script accepts a fresh directory under `OS-build/novalogs-usb-physique`, the absolute path to the qualified Limine 10.8.5 source archive and the absolute path to the lab Python. It checks disk headroom before building and uses the existing locked VM harnesses. [Qualification script](../../../boot/preparation-a8/qualifier-pci-gcd.sh) · [Prerequisites](../vtd-collecte-decodeurs-physiques/reproduire.md) · [Standard screen](standard.png) · [Fragmented QR boot](qr_fragment.png)

**Next measurement requires MOE approval.** Verify the full media digest and photograph both entries on each computer. On MSI retain the DXE addresses, descriptor type, attributes, local reason or successful per-address walk. On Dynabook retain raw BAR0, command, translation and exclusion, or the specific failed predicate. Record the individual DRHD lines, first blocker, active driver count and terminal verdict. Physical results are required before merge. Physical network A8 remains closed.

Supply both absolute dependency paths when running the script. Its preflight allows 10 GiB of working space above the 30 GiB internal reserve. Disk reproducibility was measured from the same staged boot files. Two ArmVirt builds during development yielded different ELF bytes, so the final CD and all four topologies were run with the actual ELF identified in the evidence.

```sh
sh novaOS/boot/preparation-a8/qualifier-pci-gcd.sh \
  "$PWD/../OS-build/novalogs-usb-physique/rejeu-pci-gcd" "$LIMINE_ARCHIVE" "$LAB"
D=novaOS/docs/validation/pci-gcd-ressources-fixes
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/boot/preparation-a8/verifier_photo.py "$D" \
  "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
```

**Retention.** The image whose name contains `7f6044f8` occupies 16.48 MiB of APFS allocation. Retain it for physical review until an approved replacement is available. The file without the digest suffix in the same private directory is an intermediate from this campaign (digest beginning `0dcd7bb0`, 16.48 MiB allocated). Automatic archive review declined to overwrite it. Only the digest-suffixed file is submitted. The intermediate can be removed upon explicit approval.
