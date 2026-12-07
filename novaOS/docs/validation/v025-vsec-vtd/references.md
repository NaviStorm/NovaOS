# Sources techniques · Technical sources

Les empreintes identifient les documents consultés. Seuls les faits d'interface sont repris. Lecture locale Linux en lecture seule. Aucune importation de code GPL ni redistribution des manuels ou firmwares. L'implémentation NovaOS reste sous MIT. [Notices de police](../../../licenses/Spleen.txt).

Digests identify the consulted documents. Only interface facts were used. Linux was consulted locally, read-only. No GPL code was imported. Manuals and firmware remain with their publishers. The NovaOS implementation remains MIT. See the font notices above.

## PCIe et PCH / PCIe and chipset

- [Intel 631119-007, vol. 1, p. 22](https://cdrdv2-public.intel.com/631119/631119-007.pdf#page=22), Device IDs, CNVi A0F0 D20:F3, 00/10/20. SHA-256 `6738b1f9190932411945df83951a64e11c1b0bdd9f3ca33f921df291972ef924`.
- [Intel 631120-002, vol. 2, §21.1.4 p. 832 et §§21.1.42–46 pp. 853–855](https://cdrdv2-public.intel.com/631120/631120-002.pdf#page=854), CNVI_WIFI BAR0, VSEC, SW LTR, DevIdle, POLS/POLV. SHA-256 `ea56d3cc61b1dbc481bdc3c13887134a0f641a6681fc276666cb903236ed30e9`. Certaines indications d'accès donnent D25:F0. La table d'identités, la fonction CNVi et les deux en-têtes observés concordent à D20:F3. Aucune lecture à D25:F0 n'en découle. Some access labels give D25:F0. The ID table, CNVi function and observed headers agree at D20:F3. This discrepancy grants no access at D25:F0.
- [PCI-SIG, Designated Vendor-Specific Extended Capability](https://pcisig.com/PCIExpress/ECN/Base/DesignatedVendor-SpecificExtendedCapability), distinction entre fournisseur de fonction et fournisseur désigné / distinction between function vendor and designated vendor. Publications Intel et PCI-SIG soumises aux droits des éditeurs / publisher terms apply.
- [Références précédentes / earlier sources](../v025-sriov-vtd/references.md), SR-IOV, VF BAR, PCIe, VT-d.

## Recoupement indépendant / Independent cross-check

Linux v7.4-rc2, `97d73c8251226cf27cc6656b4c542869bb8c69fa`.

- [pci_regs.h](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/include/uapi/linux/pci_regs.h#L1156), 1156–1161, 1349–1400, GPL-2.0 WITH Linux-syscall-note. Champs VSEC, DVSEC et localisateurs CXL / fields and CXL locators.
- [Intel vsec.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/platform/x86/intel/vsec.c), GPL-2.0. Contre-exemple de tables de découverte référençant des ressources. La seule marque Intel ne permet aucune admission / Intel discovery tables can reference resources, so vendor alone cannot establish safety.
- iwlwifi [pcie/drv.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/wireless/intel/iwlwifi/pcie/drv.c#L320) (320, 487, 905), [cfg/7000.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/wireless/intel/iwlwifi/cfg/7000.c), [cfg/22000.c](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/wireless/intel/iwlwifi/cfg/22000.c#L13) (13–21, 88, 116), GPL-2.0 OR BSD-3-Clause. Familles, transport et variantes RF / families, transport and RF variants. [Licences des binaires / binary terms](wifi.md).

FreeBSD releng/14.3, BSD-2-Clause. Les masques et la recherche par chaînage corroborent la structure générique. L'attribution spécifique reste fondée sur la documentation Intel. The masks and linked traversal cross-check generic layout. Intel documentation supplies the device-specific meaning.

- [pcireg.h](https://cgit.freebsd.org/src/tree/sys/dev/pci/pcireg.h?h=releng/14.3#n1082), 203, 1082–1087, SHA-256 `e807eb05747d6c47a5722ff7b2be385d09053b1d2a3acfc16af4a5ab08bd6507`.
- [pci.c](https://cgit.freebsd.org/src/tree/sys/dev/pci/pci.c?h=releng/14.3#n1600), 1600–1661, SHA-256 `7c25cf7b2d327f6431054ce9b0b321300d975b1e686bdb6df44cee0c568355b9`.
