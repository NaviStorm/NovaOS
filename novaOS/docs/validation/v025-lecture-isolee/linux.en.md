# Linux VT-d initialization on Skylake

[Results](README.en.md) · [Français](linux.md) · [Verified files, hashes and source lines](sources.md)

Linux can use Ethernet without interpreting a private GPU capability. Three separate questions matter. Which component can receive a CPU register read? Which remapper sees a device request? Which other requesters can bypass translation or present the same identity? Downstream decoding answers the first question. Lending pages and interrupts depends on the other two as well.

This reconstruction follows the local Linux 7.4-rc2 native x86 sources and the [MSI observations](../v025-confinement/physique.json). Without a Linux trace we cannot assert the boot options, actual groups, effective ACS writes or whether ALX even used translation. All line ranges refer to the [pinned revision](sources.md). Disabled options, faults, Xen or crash recovery can change the path.

## Order and prerequisites

```text
start_kernel
  setup_arch → mm_core_init → detect_intel_iommu → CAP / ECAP
  init_IRQ → timer / APIC → enable_IR_x2apic
                           ↳ IR ? dmar_table_init → IRTA → IRE
  PCI (subsys_initcall)
  pci_iommu_init (rootfs_initcall)
    → intel_iommu_init → dmar_table_init → dmar_dev_scope_init
    → init_dmars → iommu_device_register → domains → TE
  ALX → probe → open
```

1. **Early discovery.** `mm_core_init` and `arch_mm_preinit` reach `pci_iommu_alloc` and `detect_intel_iommu` (mm_init, init_64, pci-dma and intel/dmar 568–680, 881–1022). Locate ACPI DMAR, check lengths and DRHD entries. Temporarily map each nonzero reported base, read CAP/ECAP, reject a pair of all ones and unmap. Successful discovery installs the x86 hook. The DMAR firmware opt-out can rule out translation. ACS is requested conditionally. Boot settings, tboot and platform opt-in also affect the translation decision.
2. **Shared catalogue.** The first consumer, often interrupt remapping, calls `dmar_table_init` and the result is cached. Parsing distinguishes DRHD, RMRR, ATSR and related structures. `dmar_parse_one_drhd` records segment, base, encoded size and scopes, handles duplicates and orders catch-all units last. `alloc_iommu` and `map_iommu` claim the register range in the resource tree, map it, read capabilities, grow for invalidation or fault offsets if needed, check width and read version and state per unit (intel/dmar 408–455, 1039–1212). The reservation arbitrates known OS users. Linux takes the base from firmware without requiring a GPU VSEC model or independent MCHBAR decoder proof.
3. **Conditional early interrupt path.** x86 timer and APIC initialization reaches `enable_IR_x2apic`, then interrupt remapping preparation and enablement (apic, common irq_remapping 100–149 and Intel 458–603, 700–868). Check policy, errata, DMAR flags, IOAPIC/HPET scopes, IR capability, x2APIC opt-out and EIM. Fall back or fail as appropriate. Set up IR tables and IRQ domains, deal with inherited state, set up queued invalidation, install IRTA, invalidate and enable. Entry source or bus checks depend on type, aliases and policy (275–412, 1358–1408). IR may precede DMA translation. Either status bit alone leaves the other and table ownership unproven.
4. **PCI and scope resolution.** PCI enumeration may size or reassign BARs and prepares ACS. At pci-dma's `rootfs_initcall`, `intel_iommu_init` obtains the catalogue, resolves PCI/ACPI paths and tracks bus changes (`dmar_dev_scope_init`). `device_lookup_iommu` considers the real DMA requester, the PF for a VF's scope, a specific function or upstream bridge and finally the same segment's catch-all. Preserve the effective requester ID for programming. Policy can ignore empty specific units or graphics (intel/iommu 459–522, 1879, 2692–2822 and intel/dmar 215, 681, 804).
5. **Translation.** If enabled by policy, `init_dmars` prepares queued or register invalidation according to capabilities, constrains common features and handles inherited translation. Ordinary boots can turn translation off. A crash kernel may try to copy contexts and abandon recovery on error. Allocate roots, flush writes, install roots and invalidate. Set up page request queues where applicable and fault handling. Register units, probe and group clients, establish default domains and reserved regions, then enable necessary translations and retire PMR protection as applicable (intel/iommu 691, 953, 1749–1875, 2692–2822). Attachment may be deferred. Errors can disable remapping or halt a forced boot. These writes are outside NovaOS passive authority.
6. **Drivers.** Contexts cover requester IDs and aliases. The PCI network driver can claim resources, enable bus mastering and set up rings and interrupts on open (`alx_probe`, `alx_open`, `__alx_open`). This path has no functional dependency on Nouveau. [Earlier GM107, Nouveau and BSD review](../v025-confinement/isolation.en.md).

## Applying the rules to the MSI

The [private OEM DMAR inventory](../v025-geometrie-ecam/sources.md) records SHA-256 `9fe721e1eee06627f2d7aa39f14c756736d6c7d8f76399f017f26509e49664f2`. The addresses below are observations. Both bases are discovered at runtime. The [public test fixture](../../../tests/fixtures/hardware/README.md) uses synthetic addresses.

| Base | Scope selection | Additional NovaOS cross-check |
|---|---|---|
| FED90000 | Segment 0, explicit integrated graphics 00:02.0, distinct from the discrete GPU | GFXVTBAR, MCHBAR +5400 hex |
| FED91000 | Remaining segment 0 devices, including ALX 03:00.0, xHCI 00:14.0, SATA and NVIDIA 01:00.0, 15 observed functions | VTVC0BAR, MCHBAR +5410 hex |

RMRRs keep their own scopes. Linux builds the necessary direct reservations. Reading a DRHD follows no DMA root pointers and grants none of these ranges.

## ACS, aliases and devices without a driver

- Capability discovery and enablement are separate. `pci_acs_init`, `pci_enable_acs` and bus DMA configuration can prepare hardware before grouping, even before functional driver binding. Also consider restore and boot policy (pci.c 897, 1028, 1905, 3747, pci-driver.c 1732, IOMMU core 469). This tree has no acs.c.
- On **A110/A113** PCH ports 00:1c.0 and .3 the Sunrise Point workaround in quirks.c (5074–5154, 5317, 5550–5577, 5613 onward) uses two DWORDs. For a capability at +140 hex, CAP is at +144 and **CTL at +148**. Zero in the upper half at +146 cannot establish control. The latest physical record establishes CAP=000F. True CTL is missing. This quirk does not describe PEG 1901.
- If actual CTL is zero, advertised redirections are inactive. For Linux grouping the requested SV, RR, CR and UF (001D) are filtered by capabilities with special handling of EC, giving 000D required in this example. Zero fails. When enablement is requested the quirk may program supported bits including translation blocking depending on ATS and port trust. From zero, 000D or 000F can result if writes stick. Verify effective state. Options can alter policy. NovaOS writes nothing, grants no group boundary here and retains its own requirements including UF. PCH results cannot establish PEG isolation.
- `pci_device_group` walks upstream to sufficient ACS separation, checking aliases and inseparable sibling functions. `pci_for_each_dma_alias` covers actual identities, device quirks and bridge requester changes. Local peer forwarding can avoid the DRHD. Without separation, group linked requesters transitively. One DRHD may still serve several groups. Missing ACS on one link alone cannot determine the entire partition (common iommu.c 1491–1680, search.c 28, quirks.c 4440).
- The group's default domain depends on drivers, policy and capabilities. Strict translation, deferred invalidation, identity and reserved exceptions differ. Untrusted devices have further constraints. Exclusive VFIO ownership has its own protocol. A device without a graphics driver can already belong to a group. Unbound status proves neither a blocking domain nor a stopped master, masked interrupts or completed drain. The explicit Intel blocking domain removes translations and handles caches according to mode (core 282, 627, 1879, 1955, 3148, 3423, Intel 1154, 2861, 3262, 3368, 3524, 3578, 3625).

Linux relies on firmware assumptions and can take control of resources the passive profile must preserve. The [NovaOS change](proof.en.md) establishes which reads cannot reach the opaque endpoint. Transmission still needs its own proof.
