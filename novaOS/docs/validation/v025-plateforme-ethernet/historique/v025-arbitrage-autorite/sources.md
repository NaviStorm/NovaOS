> [Original / original](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-arbitrage-autorite/sources.md). Archive documentaire. Commandes, empreintes et résultats se rapportent au dépôt source. Documentation snapshot. Commands, checksums and results refer to the source tree. A8 fermé / closed.

# Repères vérifiables · Reproducible references

[FR](comparaison.md) · [EN](comparison.md)

Linux 7.4.0-rc2 lu directement dans `/Volumes/LinuxSources/linux`, octets comparés au commit local. FreeBSD releng/14.3, OpenBSD, XNU et IOPCIFamily lus aux révisions ci-dessous. Liens vers les passages et SHA-256 du fichier entier. Pour reproduire, lire les octets Git du chemin à cette révision et calculer SHA-256 sans conversion de fins de ligne. Les empreintes identifient le contenu examiné, sans attester son déploiement.

Linux was read locally and compared byte for byte with the pinned local Git objects. Other sources were read at the revisions below. Follow the line links and hash the entire Git blob content without newline conversion. Digests identify the reviewed text and do not establish deployment.

Analyse indépendante, sans import de code. Respecter les notices par fichier (Linux GPL-2.0 et expressions SPDX propres, BSD selon fichier, Apple selon en-tête dont APSL). / Independent analysis with no code import. Retain file-specific licensing in any future review.

## torvalds/linux · `97d73c8251226cf27cc6656b4c542869bb8c69fa`

* **L1** `drivers/firmware/efi/libstub/pci.c` · efi_pci_disable_bridge_busmaster · [16-93](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/firmware/efi/libstub/pci.c#L16-L93)
  SHA-256 `fa5811fcea705687460f2b71d15e9996e83627022aec7539754b02a8b911bd30`
* **L2** `drivers/firmware/efi/libstub/efi-stub-helper.c` · efi_exit_boot_services · [27-27](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/firmware/efi/libstub/efi-stub-helper.c#L27-L27), [99-104](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/firmware/efi/libstub/efi-stub-helper.c#L99-L104), [391-460](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/firmware/efi/libstub/efi-stub-helper.c#L391-L460)
  SHA-256 `dcfe212d509da7fdb76ab50f63763f448bca50cbc77ea1e7a0abb4205bdb7d39`
* **L3** `drivers/iommu/intel/dmar.c` · dmar_table_init / dmar_find_matched_drhd_unit · [404-445](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/dmar.c#L404-L445), [700-737](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/dmar.c#L700-L737), [844-865](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/dmar.c#L844-L865)
  SHA-256 `746f201c326e77c1e424b9a896cba9ea6f8b7aad15d02741c1eb02ae729410da`
* **L4** `drivers/iommu/intel/iommu.c` · init_translation_status / iommu_set_root_entry / intel_iommu_init_qi / init_dmars / intel_iommu_get_resv_regions · [227-240](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.c#L227-L240), [691-731](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.c#L691-L731), [933-951](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.c#L933-L951), [1418-1450](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.c#L1418-L1450), [1749-1850](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.c#L1749-L1850), [2692-2815](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.c#L2692-L2815), [3524-3580](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.c#L3524-L3580)
  SHA-256 `22629d45af141827267e743019e497f4f4d4b85c214450ff9fe998ee04addcd5`
* **L4** `drivers/iommu/intel/iommu.h` · CAP / ECAP / drain · [157-181](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.h#L157-L181), [212-215](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.h#L212-L215), [1048-1053](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/iommu.h#L1048-L1053)
  SHA-256 `0cb9022296f65d704c5ac7ef566041184a94ba9fe00734d571c84016a096b0cf`
* **L5** `drivers/iommu/intel/irq_remapping.c` · intel_enable_irq_remapping / intel_irq_remapping_prepare_irte · [458-605](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/irq_remapping.c#L458-L605), [797-816](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/irq_remapping.c#L797-L816), [1346-1392](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/intel/irq_remapping.c#L1346-L1392)
  SHA-256 `3c87cfdc22c484bf49955309d56b621fa5721e12cb4eee94c86794aee63663a2`
* **L6** `drivers/iommu/iommu.c` · pci_device_group / iommu_setup_default_domain · [1200-1258](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/iommu.c#L1200-L1258), [1491-1685](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/iommu.c#L1491-L1685), [1837-1920](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/iommu.c#L1837-L1920), [3139-3229](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/iommu/iommu.c#L3139-L3229)
  SHA-256 `a9ec7594f5f82cb8d364abdbdb82d59d37f56ecf237a4309f6622ce7a17c1113`
* **L7** `drivers/pci/quirks.c` · pci_quirk_intel_spt_pch_acs · [5072-5155](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/quirks.c#L5072-L5155), [5550-5577](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/quirks.c#L5550-L5577)
  SHA-256 `9baee6d8404adab9922c977ff04c0ef428ee6c20cc90756dc75e817f1424cfe1`
* **L8** `drivers/net/ethernet/atheros/alx/main.c` · alx_probe · [1714-1820](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/atheros/alx/main.c#L1714-L1820)
  SHA-256 `e7ab9690b991cc458aa426a0a4fb4f1471e17092ccaf5c0f2f17ec983d3ce2bb`
* **L8** `drivers/net/ethernet/intel/e1000e/netdev.c` · e1000_probe · [7393-7460](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/intel/e1000e/netdev.c#L7393-L7460), [7706-7724](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/intel/e1000e/netdev.c#L7706-L7724)
  SHA-256 `4d2504899e51b26d3e84dd734367f822b6b928df5f6331172f578b69dcccba8c`

## freebsd/freebsd-src · `833d39bd2e38421a14ea489a956261a0fa993fbc`

* **F1** `stand/efi/loader/bootinfo.c` · efi_exit_boot_services (call) · [239-300](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/stand/efi/loader/bootinfo.c#L239-L300)
  SHA-256 `d37aceb53f51d242afdf42ab49807c70148efee06ce3fa584a04b03023450e5d`
* **F2** `sys/x86/iommu/intel_drv.c` · dmar_identify / dmar_attach / dmar_instantiate_rmrr_ctxs · [185-203](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_drv.c#L185-L203), [361-540](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_drv.c#L361-L540), [901-960](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_drv.c#L901-L960), [1068-1106](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_drv.c#L1068-L1106), [1310-1325](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_drv.c#L1310-L1325)
  SHA-256 `5dd917d736a5e5a2374d278b11472414e478e0bb16a113d154f068594ded1d01`
* **F3** `sys/x86/iommu/intel_utils.c` · dmar_load_root_entry_ptr / dmar_enable_translation · [259-288](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_utils.c#L259-L288), [359-455](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_utils.c#L359-L455)
  SHA-256 `f42e06c7216ae28f7676eeb494a0e11c1b6b5c52d52a7945721929aa5c8f27b3`
* **F4** `sys/x86/iommu/intel_ctx.c` · domain_init_rmrr / dmar_enable_translation (call) · [226-295](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_ctx.c#L226-L295), [504-625](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_ctx.c#L504-L625)
  SHA-256 `045fb95758447c7e542d484299cfe012a41848c7f6e887d1f77be1189de23f37`
* **F5** `sys/x86/iommu/intel_intrmap.c` · dmar_init_irt · [328-392](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/x86/iommu/intel_intrmap.c#L328-L392)
  SHA-256 `a57593b47f8ca0dd9fdf04adf934f02bc71f16d8e8a6026b713f248cd2c3443b`
* **F6** `sys/dev/iommu/busdma_iommu.c` · iommu_get_requester · [110-246](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/iommu/busdma_iommu.c#L110-L246)
  SHA-256 `7335ee757d2398355859660c16d1d079cefa27b632f52bc059fe097589fec491`
* **F7** `sys/dev/pci/pci.c` · pci_child_deleted / pcie_flr · [2989-2999](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/pci/pci.c#L2989-L2999), [5940-5959](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/pci/pci.c#L5940-L5959), [6733-6772](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/pci/pci.c#L6733-L6772)
  SHA-256 `7c25cf7b2d327f6431054ce9b0b321300d975b1e686bdb6df44cee0c568355b9`

## openbsd/src · `e5ea98c3775acd703ee2fc1a6c4f893b33edd69f`

* **O1** `sys/arch/amd64/stand/efiboot/efiboot.c` · ExitBootServices · [141-171](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/arch/amd64/stand/efiboot/efiboot.c#L141-L171)
  SHA-256 `fe8f27b7370f809e49f70e917c43e1703b7a97669498093d89cdd86a55d1cadc`
* **O2** `sys/arch/amd64/conf/GENERIC` · acpidmar0 · [48-52](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/arch/amd64/conf/GENERIC#L48-L52)
  SHA-256 `cb81e7f4a0d38e4ea9e88aafbb0a16cdd259cb10365dabd003402a7ac90feee3`
* **O3** `sys/dev/acpi/acpidmar.c` · domain_load_map / iommu_set_rtaddr / iommu_init / domain_lookup / acpidmar_rmrr · [781-807](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/dev/acpi/acpidmar.c#L781-L807), [1138-1158](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/dev/acpi/acpidmar.c#L1138-L1158), [1828-2020](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/dev/acpi/acpidmar.c#L1828-L2020), [2212-2258](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/dev/acpi/acpidmar.c#L2212-L2258), [2683-2730](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/dev/acpi/acpidmar.c#L2683-L2730), [2806-2825](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/dev/acpi/acpidmar.c#L2806-L2825), [3680-3713](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/dev/acpi/acpidmar.c#L3680-L3713)
  SHA-256 `e0051683030e42daba698fda178695abf9b41ba99201c5d3736c4e5e2b26179f`
* **O4** `sys/dev/pci/pci.c` · PCI_PMCSR_STATE_D3 · [752-800](https://github.com/openbsd/src/blob/e5ea98c3775acd703ee2fc1a6c4f893b33edd69f/sys/dev/pci/pci.c#L752-L800)
  SHA-256 `ae40d5e5cd709fdb00840ac0d89afdf7ffa61fd1589be205c318fb95623dc422`

## apple-oss-distributions/xnu · `f6217f891ac0bb64f3d375211650a4c1ff8ca1ea`

* **X1** `iokit/Kernel/IOMapper.cpp` · copyMapperForDevice · [144-214](https://github.com/apple-oss-distributions/xnu/blob/f6217f891ac0bb64f3d375211650a4c1ff8ca1ea/iokit/Kernel/IOMapper.cpp#L144-L214)
  SHA-256 `de81e9e4874a973888cedb64a3fde9abaa0b443c546d89df931e987b13179a3c`
* **X2** `iokit/Kernel/IODMACommand.cpp` · genIOVMSegments · [1272-1303](https://github.com/apple-oss-distributions/xnu/blob/f6217f891ac0bb64f3d375211650a4c1ff8ca1ea/iokit/Kernel/IODMACommand.cpp#L1272-L1303)
  SHA-256 `9ae5426721f4251fcca37a44cb99372e02a4a6c445bb7d2034f0a75e3721093b`

## apple-oss-distributions/IOPCIFamily · `4822b27a36e2de70e231ecf2bf3021384fab6ec2`

* **X3** `AppleVTD.cpp` · unit_quiesce / unit_enable / reserveRanges / initHardware / deviceMapperActivate · [255-374](https://github.com/apple-oss-distributions/IOPCIFamily/blob/4822b27a36e2de70e231ecf2bf3021384fab6ec2/AppleVTD.cpp#L255-L374), [1354-1400](https://github.com/apple-oss-distributions/IOPCIFamily/blob/4822b27a36e2de70e231ecf2bf3021384fab6ec2/AppleVTD.cpp#L1354-L1400), [1508-1553](https://github.com/apple-oss-distributions/IOPCIFamily/blob/4822b27a36e2de70e231ecf2bf3021384fab6ec2/AppleVTD.cpp#L1508-L1553), [1648-1656](https://github.com/apple-oss-distributions/IOPCIFamily/blob/4822b27a36e2de70e231ecf2bf3021384fab6ec2/AppleVTD.cpp#L1648-L1656), [1889-1906](https://github.com/apple-oss-distributions/IOPCIFamily/blob/4822b27a36e2de70e231ecf2bf3021384fab6ec2/AppleVTD.cpp#L1889-L1906), [2545-2599](https://github.com/apple-oss-distributions/IOPCIFamily/blob/4822b27a36e2de70e231ecf2bf3021384fab6ec2/AppleVTD.cpp#L2545-L2599)
  SHA-256 `376dd68d07231ee8dac31dfdf53bdd0c2570c40c707a8e8708cfdf5d0cbc4c55`

## Contrôles de l’étude · Study checks

Le 6 décembre 2026, contrôle des 24 fichiers ci-dessus, des bornes de lignes, des liens locaux et de la concordance des tableaux FR/EN avec les six enregistrements DRHD publiés. Pour reproduire le décodage, ouvrir [preuves-physiques.json](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-remise-ethernet/preuves-physiques.json), parcourir `machines → drhd` par machine et adresse, convertir CAP, ECAP et GSTS depuis l’hexadécimal et extraire chaque bit n par `(valeur >> n) & 1`. Aucune mesure nouvelle de PMEN. Les liens externes identifient les éditions consultées, sans garantie de disponibilité permanente.

On 6 December 2026 the 24 files, line bounds, local links and both language tables were checked against their respective sources. To reproduce the hardware decoding, open the linked JSON, walk each machine’s drhd entries by address, parse CAP, ECAP and GSTS as hexadecimal and extract bit n as above. No new PMEN measurement. External links identify editions without guaranteeing future availability.

Vérification du dossier depuis ce répertoire / Verify the report from this directory with `shasum -a 256 -c SHA256SUMS`. Cette vérification couvre les cinq documents uniquement. / This check covers the five documents only.
