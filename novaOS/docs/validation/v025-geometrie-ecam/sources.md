# Sources et géométrie vérifiable / Sources and verifiable geometry

[Rapport français](README.md) · [English report](README.en.md) · [Reproduction / Replay](reproduire.md)

## Tables d’origine / Original tables

Les deux archives Windows du 1er décembre ont passé la vérification CRC. Pour chaque table, vérifier la signature, la longueur ACPI exacte, puis la somme des octets modulo 256 égale à zéro. Les deux MCFG font 60 octets. À l’offset 44, décoder la base sur 64 bits, le segment sur 16 bits, les deux bornes inclusives sur 8 bits puis le champ réservé nul sur 32 bits, en petit-boutiste. Les empreintes portent sur les fichiers binaires extraits. Seuls les faits utiles sont publiés. Les tables décrivent le démarrage Windows observé. Relire celles de chaque nouveau démarrage.

Both Windows archives from 1 December passed CRC verification. Check signature, exact ACPI length and zero byte sum modulo 256. Each 60-byte MCFG has one little-endian record at offset 44 (base u64, segment u16, inclusive bounds u8, u8, zero reserved u32). Digests identify extracted files. Only the relevant facts are published. These tables describe the observed Windows boots. Read the current tables again on each boot.

| Machine | Table | SHA-256 | Observation |
|---|---|---|---|
| TECRA A50-J | MCFG | `346dbebb2ba8962f4fee6b2f3e2c456e094cb837f1df07e274268669eb56237d` | 0000, C0000000, 0–88 |
| TECRA A50-J | DMAR | `c16000efc2ce07d70e3084b9cf63fc9687827bb4f8f607de2659d8c983ef9ccb` | FED91000, FED90000, FED84000, FED85000 |
| GE62 6QC | MCFG | `33f2f6bddab5500c4e868be7101d48c55b5865644906703de2725f75b188964c` | 0000, E0000000, 0–255 |
| GE62 6QC | DMAR | `9fe721e1eee06627f2d7aa39f14c756736d6c7d8f76399f017f26509e49664f2` | FED90000, FED91000 |

## Décisions techniques / Engineering decisions

| Référence / Reference | Usage français | English use |
|---|---|---|
| [Intel Rocket Lake, 636761, §3.1.17, pp. 66–67](https://www.avxperten.dk/files/85193/11th%20generation%20intel%C2%AE%20core%E2%84%A2%20processors%20datasheet-92784-19339387.pdf#page=66), [références par famille / family references](../vtd-decodeurs-natifs/sources.md) | Activation, longueur et alignement du décodeur. Le bit d’activation ne délègue aucun droit. | Enable, size and alignment of the decoder. Enablement grants no authority. |
| [Intel Tiger Lake, 631121, p. 28](https://cdrdv2-public.intel.com/631121/631121_TGL%20Datasheet%20Volume1of2%20rev012_PUBLIC.pdf#page=28), [Intel VT-d](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf) | Distinguer traduction DMA, remappage des interruptions et registres passifs. | Distinguish DMA translation, interrupt remapping and passive registers. |
| coreboot GPL, [PCIEXBAR +60h et longueurs](https://github.com/coreboot/coreboot/blob/516f426e33ebf99107c263813959c95a64b5bb12/src/soc/intel/common/block/include/intelblocks/systemagent.h#L19), [décodage](https://github.com/coreboot/coreboot/blob/516f426e33ebf99107c263813959c95a64b5bb12/src/soc/intel/common/block/systemagent/systemagent.c#L359), [registres Tiger Lake](https://github.com/coreboot/coreboot/blob/516f426e33ebf99107c263813959c95a64b5bb12/src/soc/intel/tigerlake/include/soc/systemagent.h#L22), [production DMAR](https://github.com/coreboot/coreboot/blob/516f426e33ebf99107c263813959c95a64b5bb12/src/soc/intel/tigerlake/acpi.c#L228) | Recouper le sous-ensemble des longueurs admises, les lectures 64 bits des décodeurs et leurs portées. | Cross-check supported size encodings, 64-bit decoder reads and scopes. |
| [PCI Express, table 7-1, ECN RID](https://pcisig.com/sites/default/files/specification_documents/ECN-alt-rid-interpretation-070604.pdf#page=20) | Adressage ECAM, 4 Kio par fonction, 1 Mio par bus. | ECAM addressing, 4 KiB per function, 1 MiB per bus. |
| [ACPI 6.6, §5](https://uefi.org/specs/ACPI/6.6/05_ACPI_Software_Programming_Model.html), [PCI-SIG, PCI Firmware 3.2, ECN plages multiples / multiple ranges, §§4.1.2–4](https://pcisig.com/PCIFirmware/ECN/Firmware/EnablingMultipleBaseAddressesperPCISegmentGroup) | ACPI encadre les tables. PCI Firmware définit la géométrie MCFG. Calcul au bus absolu et vérification de chaque intervalle du segment. | ACPI supplies table framing. PCI Firmware specifies MCFG geometry. Use absolute bus numbers and validate each interval within its segment. |
| [Linux PCI et ACPI](https://docs.kernel.org/PCI/acpi-info.html), arbre local 7.4.0-rc2, GPL-2.0, `Documentation/PCI/acpi-info.rst` l. 96, `arch/x86/pci/mmconfig-shared.c` l. 90–91, `mmconfig_64.c` l. 24 et 105–110, `drivers/pci/ecam.c` l. 171 | Distinguer description MCFG et réservation. Le décalage initial s’applique une seule fois, même si le premier bus diffère de zéro. | Separate description from reservation. Apply the starting bus offset exactly once, even with a nonzero first bus. |
| FreeBSD, BSD-2-Clause, [pci_cfgreg.c l. 89–96 et 281](https://github.com/freebsd/freebsd-src/blob/c24e475dec9b7e15dabd2176d994d6bd9c8d4aff/sys/amd64/pci/pci_cfgreg.c#L89), [pci_host_generic_acpi.c l. 231–273](https://github.com/freebsd/freebsd-src/blob/c24e475dec9b7e15dabd2176d994d6bd9c8d4aff/sys/dev/pci/pci_host_generic_acpi.c#L231) | Rechercher la fenêtre par domaine et bornes de bus. Recouper le décalage du premier bus. | Look up by domain and bus limits. Cross-check the first bus offset. |
| [Travaux PCIe, PI et SPI / Previous PCIe, PI and SPI analysis](../v025-ecam-pcie/sources.md) | Conserver les contrôles de route, d’exclusion et de stabilité indépendants. | Retain independent routing, exclusion and stability checks. |

**Rectification de provenance.** Le PDF du lien historique « Volume 2 » du catalogue des décodeurs porte sur sa couverture le numéro **636761**, Rocket Lake, mai 2021. Il illustre le principe de PCIEXBAR. Il ne justifie aucune permission propre à Tiger Lake. Le volume Tiger Lake 631122 intégral n’a pas été vérifié ici. Pour ce profil, les sources du System Agent ci-dessus, les observations du pont et les tables locales permettent de recouper la géométrie. Les registres effectivement programmés doivent encore concorder à chaque démarrage. Le dossier historique et ses empreintes restent intacts.

**Source correction.** The historical decoder catalogue’s “Volume 2” link identifies **636761**, Rocket Lake, May 2021 on its cover. It illustrates PCIEXBAR and grants no Tiger Lake permission. The complete Tiger Lake volume 631122 was not verified here. The System Agent sources above, observed host bridge and local tables support the geometry cross-check. Live registers must still agree on each boot. Historical evidence and hashes are unchanged.

Le parcours reste propre à NovaOS MIT. Sources Linux consultées en lecture seule. Aucun code tiers importé. Aucune règle ne dépend du constructeur du PC.

Independent MIT NovaOS implementation. Linux sources were read only. No third-party code was imported. No rule depends on the PC vendor.
