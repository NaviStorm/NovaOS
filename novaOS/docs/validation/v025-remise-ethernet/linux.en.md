# Why Linux can take control

[Français](linux.md) · [Proposed decision](strategy.md) · [Measurements](physical.md)

Direct inspection of `/Volumes/LinuxSources/linux` at `97d73c8251226cf27cc6656b4c542869bb8c69fa`. [Local digests](linux.sha256) are relative to that root. This is a static analysis of conditional paths. No Linux trace on these PCs establishes actual options, final groups or register values after initialization. Linux GPL-2.0 with file-specific notices including ALX GPL-2.0 or later and incorporated notices, e1000e GPL-2.0. No code imported.

## From firmware to domain

1. Depending on configuration and command line, the EFI stub can request driver disconnection on non-VGA handles off bus zero, then clear bus mastering on bridges before the exit memory map. The first pass can therefore target ALX but skips TGP on bus zero. It transfers no VT-d root ownership. This broad action could affect Live consumers. Linux builds its own PCI resource tree from root windows, including ACPI, and BARs. Exclusive reservation arbitrates users known to the kernel. An autonomous agent may still be active.
2. DMAR supplies units and scopes by segment, bridge and function, with residual INCLUDE_ALL coverage. Linux associates devices, aliases and reserved regions including RMRRs. Default domains depend on policy and capabilities. One unit can serve multiple domains. [IOMMU groups](https://docs.kernel.org/driver-api/vfio.html) matter especially for delegation across trust boundaries. Native networking and graphics may share one trusted kernel. Reading the DRHD does not require decoding every VSEC.
3. IRQ setup can precede DMA translation. Linux may reset queued invalidation, handle faults and install its own interrupt table. Outside crash capture it can disable active inherited remapping. Crash capture has a separate import attempt. IOAPIC, HPET and MSI have different source rules including aliases or less precise checks. A DRHD alone cannot establish a route.
4. Per active unit Linux initializes invalidation, with register fallback on the DMA path when needed. **TES determines pre-existing translation.** Outside crash capture Linux normally disables existing translation. During capture with TES it attempts to copy tables and reserve in-use domain IDs. Failure can fall back to disabling translation and starting fresh. Ignored units and errata have separate handling. This recovery path provides no ordinary ownership transfer.
5. Linux prepares a root, orders writes, programs RTADDR and SRTP, waits for RTPS and invalidates required caches according to capabilities. It sets up fault handling, registers units and enables translation as needed. Dynabook showed **RTPS=1 and TES=0**. The normal Linux path can therefore install a new root without importing the old one. This policy difference explains the NovaOS block. It identifies no owner. On MSI zero TES and RTPS cannot establish exclusive ownership either. See [Intel VT-d registers](https://cdrdv2-public.intel.com/774206/vt-directed-io-spec%20.pdf#page=232).

## MSI and ALX B0

Linux follows DMA aliases and upstream bridges to recognized ACS separation, grouping inseparable functions. A110/A113 use DWORDs at +4 and +8 under Sunrise Point erratum 23. NovaOS already reads the correct offsets. The Linux quirk can enable advertised SV/RR/CR/UF and conditionally TB. Its check intersects required controls with advertised ones, retaining any EC requirement. Group request 001D and CAP 000F therefore require **000D**. Observed CTL 0000 fails this check too. Hypothetical CTL 000D would satisfy that port alone. Neither final grouping nor root routing follows. Do not import that reduced test into NovaOS.

E2400 selects ALX. Probe enables memory, negotiates DMA, reserves regions and enables bus mastering early. It maps, applies PCIe setup, resets PHY when needed, resets MAC and configures link. Stop masks interrupts, stops queues and engines and checks idle. Reset checks index and command completion. On open the descriptor rings must share address high bits. Linux settles IRQ setup before republishing pointers because MSI-X failure could otherwise program pointers twice. Link state governs MAC start. Local idle cannot establish fabric drain.

## Dynabook and Intel TGP

15FC selects TGP. Probe enables memory, negotiates DMA, claims memory BARs exclusively in Linux, enables bus mastering, maps, refines variants and resets. The profile supports possible AMT management. Open allocates TX/RX resources, signals software takeover through CTRL_EXT.DRV_LOAD on this path, resets, configures queues, requests interrupts and tests them according to mode. Close stops traffic and releases control according to management flags.

FWSM indicates management mode and PHY reset permission. SWFLAG serializes a critical section. DRV_LOAD informs firmware. None ensures lasting exclusivity. In reset_hw_ich8lan, failure to disable PCIe mastering can be logged without immediately stopping. The path masks interrupts, stops RX/TX, conditions PHY reset and can issue global reset even after SWFLAG acquisition fails. NovaOS must stop before this point on uncertainty. None of these MAC registers was read on the observed controller.

| Linux 7.4.0-rc2 · `drivers/` | Fonctions et lignes / Functions and lines |
|---|---|
| firmware/efi/libstub/{efi-stub-helper,pci}.c | efi_exit_boot_services 411, efi_pci_disable_bridge_busmaster 16–96 |
| acpi/pci_root.c, pci/pci.c | acpi_pci_root_create 1015, acpi_pci_probe_root_resources 892, pci_acpi_root_add_resources 930, __pci_request_region 3900, pci_request_selected_regions_exclusive 4010 |
| iommu/intel/dmar.c | dmar_table_init 844, dmar_dev_scope_init 804, dmar_find_matched_drhd_unit 700, demande ACS 1011, dmar_disable_qi 1722, dmar_enable_qi 1795 |
| iommu/intel/iommu.c | device_lookup_iommu 459, init_translation_status 227, intel_iommu_init_qi 1418, init_dmars 1749–1877, copy_translation_tables 1641, iommu_set_root_entry 691, intel_iommu_init 2692–2813, alias 1231, device_def_domain_type 1396, intel_iommu_get_resv_regions 3524 |
| iommu/intel/irq_remapping.c | set_ioapic_sid 297, set_hpet_sid 322, set_msi_sid 373, iommu_set_irq_remapping 458, intel_setup_irq_remapping 520–603, intel_prepare_irq_remapping 700, intel_enable_irq_remapping 797 |
| iommu/iommu.c, pci/pci.c, pci/quirks.c | REQ_ACS_FLAGS 1491, pci_device_group 1623, pci_enable_acs 1028, pci_acs_flags_enabled 3614, pci_acs_ctrl_enabled 4834, Sunrise Point 5072–5155, pci_quirk_enable_intel_spt_pch_acs 5550 |
| net/ethernet/atheros/alx/ | reg.h 40, main.c 2028, alx_probe 1714, __alx_open 1201, lien / link 1321, alx_halt 1121, hw.c alx_stop_mac 376, alx_reset_mac 401, alx_reset_phy 490, alx_reset_pcie 560, alx_start_mac 607 |
| net/ethernet/intel/e1000e/ | hw.h 96, netdev.c 8108, e1000_probe 7393–7715, e1000e_get_hw_control 2283, e1000_configure 3778, e1000e_down 4300, e1000e_open 4648, e1000e_close 4764, ich8lan.c e1000_pch_tgp_info 6164, SWFLAG 1883–1955, FWSM 1966–1995 et 2182, e1000_reset_hw_ich8lan 4834–4921 |
