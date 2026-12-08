# PCI Ethernet driver families

The [common SR-IOV candidate](../validation/v025-sriov-vtd/README.en.md) remains passive. [Active tests](../validation/v025-sriov-vtd/ethernet.en.md) use a separate Q35 kernel. Both physical validations remain pending. Network A8 is closed.

Two VT-d domains operated simultaneously on Q35. The witness disk continued reading across 82574L withdrawal and reactivation. The common passive candidate reports inherited resources on both PC platforms. [Multi-domain qualification and A8 decision](../validation/vtd-multidomaines-physiques/README.en.md)

The native VT-d provider qualified the Ring 3 82574L on Q35. [Backend status, withdrawal and physical blockers](../validation/vtd-backend-production/README.en.md)

Earlier development candidate tested in both Secure Boot modes. [Operator procedures](admission-passive.md) · [Active network](admission-reseau.md) · [Evidence](../validation/a8-developpement-physique/README.en.md)

The generic x86_64 STANDARD image carries two Rust userspace drivers. It identifies an Ethernet function by PCI class, vendor, device and revision, displays the selected profile on the EFI console and leaves physical activation closed. Ethernet v1 traffic was exercised on QEMU’s Intel 82574L and with three separate profile models. Physical network testing requires a separate A8 decision. [Français](README.md) · [Results and image](../validation/ethernet-physique/README.en.md) · [A8 dossier](a8.en.md) · [References and licences](sources.md)

| Family | Reference PCI device IDs | Selectable device/revision pairs | Evidence |
|---|---:|---|---|
| ALX, vendor 1969 | 7 | E2200, E2400 and E2500, rev 0x10 | Synthetic E2400 exercises B0 |
| Intel e1000e, vendor 8086 | 113 | I219 LM/V generations 13, 14 and 15 in the TGP group, rev 0x20 | Synthetic I219-V13 exercises TGP |
| Same Intel driver | Included in 113 | 82574L rev 0x00 | Independent QEMU device and isolated Ethernet peer |

All ten device/revision pairs have signed-manifest selection tests. The other 110 products remain reference entries. An unknown revision, Wi-Fi class or unidentified controller cannot obtain a runnable device profile. Board-specific errata require evidence before hardware admission. No model-specific build or laptop identifier is used. [Full inventory](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/perimetre.csv) · [Profiles](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/profils.csv) · [Catalogue test](../../boot/diagnostic-5w/tests/ethernet_pci.rs)

## From discovery to frames

1. EFI extracts the revision from the existing PCI class DWORD. It checks the signed manifests and ELF packages against the lab policy. A cryptographic failure halts the diagnostic with refusal 6.
2. In the guest fixture, the launcher delegates four derived IPC handles to the driver. The application and Ethernet port retain the Ethernet v1 contract. Negotiated PUT/TAKE or DATA transfers CPU copies. The session binds boot, port, owner, incarnation, channel and epoch. [Ethernet v1](../architecture-ethernet/phase3.md)
3. The broker owns the interrupt route and hardware resources. It independently checks the domain, function, BAR range, bus mastering, PHY ownership and each proposed operation. Two PHY ID samples must match the admitted identity. Profiles accept exclusive INTx or remapped MSI. MSI-X requires separate table/PBA authority. CPU delivery and device INTx line transitions require separate evidence.
4. Each model configures one 256-entry TX ring and one 256-entry RX ring. The lab port grants eight credits, admits unicast frames up to 1,514 bytes and uses 2 KiB buffers. Source MAC, destination MAC and EtherType are validated both ways. A 64-bit sequence and expected descriptor writeback govern credit return. An IRQ alone cannot return a credit.
5. The broker owns the mappings, DMA barriers, descriptor submission and device access. An IOVA geometry check in the ELF cannot establish IOMMU state. On close the driver stops admitting submissions, requests masking and queue stop, and reports exposure. Reuse requires completed drain and invalidation. Uncertain pages remain quarantined. [Driver](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/lib.rs) · [Driver/broker boundary](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/mediateur.rs)

## Controller differences

| Operation | ALX B0 | Intel TGP and 82574L |
|---|---|---|
| Station and link | BAR0 0x1488/0x148c, two BMSR reads and PSSR 0x11 | RAL/RAH 0x5400/0x5404, RAH valid bit, BMSR and STATUS |
| PHY | Clause 22 via MDIO 0x1414 at slow startup clock | MDIC 0x20. TGP uses standard HV page 0 at PHY address 2 and 82574L uses address 1 |
| Negotiation | Preserve advertised modes and propose a BMCR restart. Wait for a bounded link update if negotiation is incomplete. | Same contract. Gigabit requires full duplex. The broker wait is limited to one second and IPC exchanges have their own deadline. |
| Descriptors | TPD/RFD read, RRD written, bases and sizes from 0x1540 and doorbells 0x15f2/0x15e0. Strip the FCS counted in RRD. | Legacy TX at 0x3800, extended RX at 0x2800 and hardware FCS stripping. The two descriptor pages are separate from payloads and require read/write. |
| DMA | 259 pages including 128 TX read-only and 128 RX write-only. Rings share the high 32 address bits. A 2 KiB RX alignment avoids offset 0xfc0. | 258 pages including 128 TX read-only and 128 RX write-only. Bidirectional permissions are confined to the two descriptor pages. |
| Interrupts and stop | ISR/IMR at 0x1600/0x1604. Write-one-to-clear for admitted causes. Killer B0 has an INTX_DISABLE quirk. | Read ICR at 0xc0 to acknowledge, use IMS 0xd0 and IMC 0xd8. On 82574L, TXQE may accompany TXDW. Descriptor Done and validated writeback govern credit return. |
| Ownership and reset | Four queue/MAC busy indicators at 0x1410 gate reset preparation. The physical effects on MAC/DMA, PHY and out-of-band management remain unresolved. | TGP needs an identified owner in addition to SWFLAG and the FFLT_DBG clock check. PCH ring state matters before reset. A local MAC reset was exercised on QEMU 82574L. Physical reset remains refused for TGP and B0. |

Analogue settings, NVM/eFuse, ASPM, power transitions and firmware sharing are outside this delegation. Elapsed time, an empty queue, cleared BME or completed local reset cannot demonstrate completion of PCIe transactions. The kernel retains its 48 ABI selectors and storage grants. The earlier E2400 5A/5B fixture remains available. [Variant checks](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/ethernet-pci/variante.rs) · [Historical broker contract](../killer-e2400-5c/courtier.md)

## Outstanding work for ordinary networks

| Area | Available | Physical-network prerequisite |
|---|---|---|
| Addresses, prefixes, routes | Static configuration and leases within the lab envelope | Authorize per interface, prefix and principal. Validate default gateways and revalidate live sockets on atomic configuration changes. |
| ARP and NDP | Direct peer and gateway lookup in the isolated lab | Admit new neighbours under policy, qualify expiration, spoofing controls, IPv4 address conflict detection and IPv6 DAD. |
| IPv6 announcements | IA_NA and IA_PD in DHCPv6 | Qualify Router Advertisement, router selection and SLAAC separately. |
| DHCP | Lease acquisition, renewal and expiry on Q35 and ArmVirt | Verify the authorized broadcast/multicast envelope and interoperability with independent standard servers. |
| DNS | UDP A/AAAA, cache and server changes. A truncated answer produces an error. | Qualify TCP fallback and policy updates on server change. |
| Driver integration | Private Ethernet v1 test frames at EtherType 0x88b5 on QEMU 82574L. IP exercised separately on VirtIO-net. | Integrate the native broker with the manager and exercise the complete IP path for each family. |

[Network configuration](../architecture-ethernet/reseau-configurable.en.md) · [DHCP and DNS](../architecture-ethernet/dhcp-dns.en.md)

[Final passive candidate and xHCI write attribution](../validation/a8-diagnostic-final/README.en.md)
