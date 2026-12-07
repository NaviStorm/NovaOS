# Passive Q35 diagnostic and physical admission decision

**30 November 2026. Both passive and active-network A8 gates remain closed.** The exact Kingston image reached local HLT with Secure Boot enabled under OVMF. The firmware admitted the first EFI by its Authenticode digest. The diagnostic identified one Ring 3 driver and denied activation. A distribution signature accepted by the MSI and Dynabook remains outstanding. [Français](README.md) · [Operator procedure](../../ethernet-physique/admission-passive.md) · [OEM trust](../../ethernet-physique/confiance-a8.md)

## Candidate

The image comes from integrated revision `5879dc09b7844eecaacf4886bc1d34745e4e9045`. The repository’s sibling archive holds `OS-archives/preparation-a8/novaos-a8-labo-4005560320.img`. The image is 4,005,560,320 bytes and its full SHA-256 is `134bcb6504d9fdb4bf31c9aead3d47928b5583258017d4e30d61fb6fa215c0e2`. First PE SHA-256 is `61856c13511ddbe3e2d687274714daa44ccaa887436f962cc3855da0ed560f90`. The admitted Authenticode SHA-256 is `5205b7ad84ca2abee2ffe007fc68c80e8fc95fa588530a3b03ba2069e1d2380c`. Kernel SHA-256 is `cde0e615965e6c8945a0c63698bd0466dc66b47daeaa2fc72cf288b88328daf0`. The new run checked the whole image, both GPTs, the NOVAOS and NOVALOGS FAT32 volumes, the PE and all 24 empty log slots. Reproducible-build evidence from the original candidate still applies. [Builds](../preparation-a8/construction.json) · [Geometry](../preparation-a8/capacite.json)

## ExitBootServices and PCI writes

The observer stopped at instruction one of the first EFI at `0x11a41000`, at ExitBootServices `0x13eec96e`, and at its successful return to Limine `0x11a1ca3a`. It examined 104 EFI debug-image records and compared executable code in RAM with modules extracted from the measured OVMF binary. The firmware xHCI driver registers a callback for the EFI exit boot services event. It cancels periodic polling, stops the controller and calls EFI PCI I/O Attributes(Set) to restore saved attributes `0x4700`. Breakpoints hit XhciDxe RVAs `0x2e30` and `0x2eac`. The EDK II sources explain the sequence. Module hashes and live instruction matching identify the actual binary. [Module identities](modules.json) · [EDK II xHCI](https://github.com/tianocore/edk2/blob/edk2-stable202408/MdeModulePkg/Bus/Pci/XhciDxe/Xhci.c) · [EDK II PCI](https://github.com/tianocore/edk2/blob/edk2-stable202408/MdeModulePkg/Bus/Pci/PciBusDxe/PciIo.c)

| PciBusDxe operation | Independent observation |
|---|---|
| Enable at RVA `0x7313`, mask `0x4700` | One 16-bit write to COMMAND at offset 4 of `0000:00:02.0`. Before, written and read back = `7 / 7 / 7`. |
| Disable at RVA `0x733a`, mask `0xa000` | A second write to ECAM `0xe0010004`, with the same width and values. |

For each call, GDB bracketed the Pci.Write instruction at RVA `0x3f1` and its return at `0x3f6`. The PCI device trace recorded one event per interval. I/O, memory decoding and bus mastering remained enabled throughout those samples. The firmware driver restores its saved state. Suppressing the redundant cycles would entail changing the measured firmware. Both cycles occur before return to the loader and kernel entry. The observed trace classes contain no additional events through HLT. Other controller registers, internal firmware effects and OEM behavior are outside that measurement. No interrupts or callbacks were masked. **The zero-PCI-write condition failed.** Any future exception requires an explicit MOE decision specifying issuer, timing, register, width, value and independent observation for that firmware. [Runtime evidence](nominal.json) · [Device trace](nominal-transactions.log.gz)

## Firmware variables and negative controls

An earlier Q35 network launcher indirectly provisioned lab keys while setting up a separate networking campaign. The guard now checks direct store constructors and the two Q35 networking entry points. A private single-use approval binds profile, inputs, destination, database scope and expiry. Missing, mismatched and replayed approvals are refused before creation. This procedural control assumes a trusted host account and tools. The original 5O store was read only. The in-memory construction adds the one approved hash to db, with 189 different bytes across a 540,672-byte bank. Checks cover full values, namespaces, attributes and metadata for PK, KEK, db and dbx, plus SecureBootEnable and CustomMode. Both QEMU file descriptors refer to the same private inode. [Incident](../preparation-a8/ecart-banc-udp.json) · [Store diff](admission.json) · [Final custody](nettoyage-magasin.json)

| Scenario | Result and scope |
|---|---|
| Read-only flash | Entry was not reached within 35 seconds. A separate 8-second sample found SMM active, an empty serial log and zero observed SATA reads. This timeout cannot establish image rejection. [Counterexamples](contre-exemples.json) |
| First writable descriptor configuration | QEMU also needed a read-only descriptor and stopped before the vCPU started. The file hash remained identical. [Checks](refus-descripteur.json) |
| Full candidate with ordinary firmware variables writable | All protected databases matched before and after the boot. Six SATA reads totaling 4,608 bytes had occurred by EFI entry. Counters stayed flat through HLT. Zero SATA writes and two Ethernet captures with zero frames. The pixels matched the previously decoded screen byte for byte. [Measurements](nominal.json) |
| One-bit substitution on the compact image | Different Authenticode hash. Firmware rejected the PE before entry with Access Denied, then searched for another boot option. **58 SATA reads, 46,592 bytes, zero writes.** All four databases still matched. [Rejection](refus-pe.json) |

The previous original-store rejection, altered configuration and altered embedded driver were checked offline for the same candidate. Current serial output identifies the Ring 3 manager and driver. Independent CPL3 sampling with 146,852 and 21,877 matched executable bytes came from the earlier boot of the identical guest. [CPL3](../preparation-a8/admis.json) · [Original rejection](../preparation-a8/original.json) · [Configuration](../preparation-a8/configuration.json) · [Driver](../preparation-a8/pilote-altere.json)

## Confinement and regressions

| Evidence | Claim supported |
|---|---|
| Passive Q35 boot | One reported DRHD and a candidate unit shared with storage. Effective rights unknown. The earlier capture of this profile had GSTS and RTADDR equal to zero. Zero driver activations. Pre-load physical DMA protection and physical draining remain unverified. |
| Darwin ARM64 and Rosetta x86_64 | Broker readers checked three contexts, four leaves and fourteen table pages. Ten negative domain cases including duplicate RID, shared DID, missing requester and cross-domain frame alias. Eight IRTE snapshots cover both release orders. Lifecycle tests retain pages until DMA draining, invalidation and IRQ purging are separately confirmed. [ARM64](courtier-arm64.txt) · [x86_64](courtier-x86_64.txt) |
| Fresh ArmVirt isolated network boot | 20 guest frames and 32 peer frames. Independent ARP, NDP, IPv4 and IPv6 capture checks. The storage witness matched and no domains remained. [Run](armvirt.json) · [Capture](armvirt.pcap.gz) |
| Q35 transmitting network profile | Existing 82574L and UDP captures and driver scenarios were checked offline. The historical transmitting launcher requires a separate store. The new Q35 live measurement covers the passive profile. [PCI verifier](../../../tests/ethernet_pci/preuves.py) · [UDP evidence](../preparation-a8/udp-q35.json) |
| Host safeguards and ABI | Ten guard/store tests, including 24 database mutations, and nine ABI registry tests. All 48 selectors retained. Final descriptor checks were exercised on dummy files after the authorized store was removed. |

**MOE recommendation.** Retain this candidate for laboratory use. A passive decision per PC still needs an accepted and revocable OEM chain, acceptance of firmware effects and fallback, independent storage observation if zero physical writes must be proved, and a prepared Windows return and BitLocker recovery path. Active networking also needs coverage of all requester groups and aliases, storage separation, page and IRQ ownership, drainage, confirmed invalidations and quarantine on uncertainty. [Operator record](../../ethernet-physique/admission-passive.md) · [Active network criteria](../../ethernet-physique/admission-reseau.md) · [Reproduction](reproduction.md)

Cleanup removed 26.36 MiB allocated in OS-build. APFS free space went from 517.74 to 517.77 GiB. The shared QEMU lock was released. [Measurement](cloture.json)
