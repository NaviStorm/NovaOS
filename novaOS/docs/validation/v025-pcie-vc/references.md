# Sources et portée · Sources and scope

[Table des capacités / Capability table](capacites.md) · [Analyse FR](attribution.fr.md) · [English analysis](attribution.en.md)

## Registre et versions · Registry and revisions

* PCI-SIG, [Code and ID Assignment 1.12](https://pcisig.com/sites/default/files/files/PCI_Code-ID_r_1_12__v9_Jan_2020.pdf#page=25), table 3-1. Identités 0000–002e, y compris CAC retiré, réservation AMD et Shadow Functions. IDs 0000–002e, including retired CAC, AMD reservation and Shadow Functions.
* La fiche [révision 1.20](https://pcisig.com/specification/pci-code-and-id-assignment-specification-revision-120) est publique. Le fichier exige une connexion membre. Aucun accord accepté pour la MOA. The listing is public. Its download requires member access. No agreement was accepted on the owner's behalf.
* [PCI Express Base](https://pcisig.com/specification-overview/pci-express-base), éd. 4.0 v1.0, §§7.9.1–2, 7.9.8–10, 7.6.2 et chapitre 9. Les tables 7-132/133 donnent quatre bits par phase VC. Les sections suivantes définissent les arbitrages de port et de fonction. Voir aussi LNR et la déclaration RCLD. The VC schedule uses four bits per phase. Port and function schedules have a separately encoded width. See also LNR and the RCLD declaration.
* PCI-SIG, [Base 6.0, édition publique du 16 décembre 2021](https://courses.cs.washington.edu/courses/cse470/26sp/readings/PCI%20Express%20Base%20Specification%20Revision%206.0.pdf#page=1184), en-têtes et versions recoupés par page / header cross-check by page.

| Pages | Identifiants dans le même ordre / IDs in page order |
|---|---|
| 1029, 1034, 1039, 1046, 1056, 1062, 1080, 1084 | 0019, 0025, 0026, 002a, 0031, 0032, 0027, 000d |
| 1091, 1102, 1104, 1112 | 0004, 0018, 001e (v1/v2), 0001 (v1/v2/v3) |
| 1137, 1144, 1146, 1149, 1152, 1167, 1172 | 0015, 0024, 000e, 001b, 0021, 0033, 0034 |
| 1184, 1196, 1206, 1209, 1211, 1213 | 0002/0009, 0008, 0003, 000b, 0023, 000a |
| 1217, 1222, 1228, 1232, 1237–1238, 1242, 1248 | 0005, 0006, 0007 (v1/v2), 0012, 0016, 0017, 001d |
| 1261, 1266, 1269, 1277, 1283, 1289, 1295–1296, 1301, 1304, 1316, 1452 | 001f, 0022, 0028, 0029, 002b, 002c, 002e, 002d, 0030, 0000 (champ libre / any nibble), 0010 |

Les pages visent l'édition indiquée, sans garantie sur les versions ultérieures. [Base 6.2](https://pcisig.com/PCIExpress/Specs/Base/_6.2), sommaire §§7.9.29–30, sépare SVC et MRBL. Le texte de leurs champs de version n'a pas été vérifié. Voir aussi [l'ECN Scalable I/O Virtualization](https://pcisig.com/PCIExpress/ECN/Base/ScalableIOVirtualization).

Page numbers apply to this edition only. The 6.2 contents separate SVC and MRBL. Their version fields remain unverified. The Scalable I/O Virtualization ECN is a separate specification.

## Comparaisons techniques · Technical cross-checks

* Intel [500 Series PCH, vol. 2, 631120-002](https://cdrdv2-public.intel.com/631120/631120-002.pdf#page=532), §34.1. Comparaison du contrôle et de la négociation des canaux. Les offsets internes du PCH ne sont jamais transposés à un pont ou NVMe. Channel control and negotiation comparison only. No chipset offsets are assumed for a bridge or NVMe device.
* Linux 7.4-rc2, arbre local lu sans modification. [Définitions](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/include/uapi/linux/pci_regs.h#L726) (GPL-2.0 WITH Linux-syscall-note), [vc.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/vc.c#L174) (GPL-2.0), [doe.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/doe.c#L555). La sauvegarde Linux dépend aussi de LPEVCC. Ici la lecture porte sur les phases sélectionnées selon la norme, avec réservation de l'étendue maximale annoncée. DOE v2 est aussi identifié par le traitement Linux de la découverte à partir de la version d'en-tête. Read-only comparison. Linux save sizing also uses LPEVCC. NovaOS bounds the largest advertised layout and reads the selected schedule per specification. DOE v2 also has implementation evidence from the Linux discovery path.
* FreeBSD, [pcireg.h](https://github.com/freebsd/freebsd-src/blob/665afd2a9d6469ce692de4018c7c015a194c201d/sys/dev/pci/pcireg.h#L170), BSD-2-Clause. Trois identifiants VC selon la présence de MFVC / three identifiers depending on MFVC presence.
* pciutils, [lib/header.h](https://github.com/pciutils/pciutils/blob/eaa39959ed20ee565a76167edb733ed00dd33224/lib/header.h#L261), GPL-2.0-or-later. Complément 002f–003a, valeur d'implémentation indépendante du registre normatif / supplemental implementation evidence for 002f–003a.
* TianoCore EDK II, [en-têtes IndustryStandard](https://github.com/tianocore/edk2/tree/7835e5802a2a70984333c054002e449bfd1f0a0d/MdePkg/Include/IndustryStandard), BSD-2-Clause-Patent. PciExpress50.h lignes 22 et 138, PciExpress60.h lignes 20 et 29, PciExpress70.h ligne 20. Recoupement 002a, 002b, 0031, 002f et 0039 v1 / cross-check of those five v1 headers.
* [BAR, ACPI, PI et SPI](../v025-bar-inactives/references.md) · [Police Spleen / Spleen font](../../../licenses/Spleen.txt).

Les documents restent soumis aux droits de leurs éditeurs. Seuls des faits techniques et des références sont consignés. Analyse et tests Rust propres à NovaOS sous MIT, sans code tiers importé.

Publisher terms apply to the documents. The catalogue records technical facts and references. The NovaOS parser and tests are original MIT code. No third-party implementation was imported.
