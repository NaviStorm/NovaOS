# Common Live USB candidate · pre-A8 qualification

**30 November 2026. The passive diagnostic completed on Q35. Both physical authorizations remain closed.** The two media sizes contain the same x86_64 kernel and userspace software. The laboratory admitted the unsigned first EFI by its Authenticode digest. Acceptance under the MSI and Dynabook factory policies is unknown. [Français](README.md) · [Passive application](../../ethernet-physique/admission-passive.md) · [Active network application](../../ethernet-physique/admission-reseau.md) · [Secure Boot decision](../../ethernet-physique/confiance-a8.md)

## Delivered artefacts

| Object | Size or scope | SHA-256 |
|---|---:|---|
| Reference raw image | 71,303,168 bytes | `e42c560e8a8ed844f6b1d842a8e485ff8687f79d5ee48cc68cccfc77f41c146e` |
| Kingston-sized raw image | 4,005,560,320 bytes | `134bcb6504d9fdb4bf31c9aead3d47928b5583258017d4e30d61fb6fa215c0e2` |
| EFI/BOOT/BOOTX64.EFI | Both ESPs | `61856c13511ddbe3e2d687274714daa44ccaa887436f962cc3855da0ed560f90` |
| NOVAOS.ELF | Kernel and embedded userspace | `cde0e615965e6c8945a0c63698bd0466dc66b47daeaa2fc72cf288b88328daf0` |
| PE Authenticode digest | Sole db addition | `5205b7ad84ca2abee2ffe007fc68c80e8fc95fa588530a3b03ba2069e1d2380c` |

The repository ships the small image compressed. The larger image booted under OVMF, was reconstructed from the published archive and matched the tested disk byte for byte. Its sparse file at `OS-archives/preparation-a8/novaos-a8-labo-4005560320.img` takes 8.61 MiB of allocated space. Retain it until a verified successor replaces it or the submission is withdrawn. Two independent builds produced identical small images. The rebuild from final broker sources matched all four ESP component hashes. The generator verifies both GPT copies, the backup header on the final sector, both FAT32 contents and 24 empty NOVALOGS slots. [Download](novaos-a8-labo-68mio.img.gz) · [Build hashes](construction.json) · [Evidence manifest](SHA256SUMS) · [Reproduction](../../ethernet-physique/reproduction-a8.md)

## Device management and containment

The removable USB EFI path starts Limine 10.8.5. The PE binds the configuration by BLAKE2b, and that configuration binds the entire kernel. Firmware PCI queries read identity, revision, class, bridge bus numbers and header type. The SMBIOS product name is optional. After ExitBootServices the kernel validates the RAM handoff, its provenance and BDFs. It reads ACPI, uses the 5U resolver and runs one userspace manager per candidate identity. The manager validates policy, Ed25519 manifests and packages, then compares the selected digest to the actual immutable ELF bytes. The kernel launches that same byte slice. Adding new driver files at runtime remains outside the embedded distribution’s capabilities. [Loader](../../../boot/preparation-a8/limine.patch) · [Kernel](../../../kernel/src/admission_a8.rs) · [Manager](../../../user/gestionnaire-4d/inventaire.rs)

| Function | Demonstrated | Physical limitation |
|---|---|---|
| Discovery and selection | Q35 enumerated eight functions, selected 82574L, rejected 82540EM, selected IOAPIC and reported an HPET conflict. Screen included the SMBIOS model, CPU, 252 MiB of usable RAM and one declared DRHD. | Handoff v1 fits 251 entries in a single page and refuses overflow. The 5U resolver keeps its laboratory bounds. An extensible multi-page format requires a versioned change. |
| Ring 3 | Independent GDB observation of CPL=3 and byte comparison of 146,852 bytes of manager code and 21,877 bytes of Intel driver code. Zero activations. The passive driver receives its identity and requires the IPC bootstrap request to be denied. | Only 82574L was present in the guest. Host tests exercise ALX B0 and I219 TGP identity and package checks. Execution on the two target controllers has yet to be verified. |
| CPU memory | Independent page walks checked 229 code pages, 1,245 constant pages, 18 data pages and one request page with WP/NXE enabled. | Early physical DMA protection remains unknown. |
| Native DMA preparation | The four-level legacy VT-d reader compares root, contexts, leaves, RID/DID, frames and directions with a separate ownership register. Extra mappings or table frames fail admission. Native replay of the archived 5K snapshot exercised three domains, four leaves, fourteen table pages and six negatives. | The provider must pin the tables, establish a complete inventory, exclude aliases and other writers, and serialize readback with publication. ATS/PASID, large pages and unrecognized formats are outside this profile. |
| Native IRQ routing | Eight historical Q35 6F.1 snapshots replayed on ARM64 and Rosetta. The verifier compares every supported IRTE to the admitted full RID, vector and destination APIC. It found the surviving route for both withdrawal orders. DMA access to the IRQ table, a changed source mask or a stale owner prevents publication. | Readback assumes the supervisor owns the frames and routing register. IRTE bytes alone cannot establish IEC completion, LAPIC purge or actual NIC interrupt delivery. |
| Revocation | The broker requires separate drain, IRQ purge and translation completion evidence bound to boot, incarnation, group, owner and epoch. Tests retain pinned frames after a stale, foreign, partial or contradictory result. | Physical producers of those confirmations, independent interrupt routing and PHY ownership/reset still require qualification. The production physical-domain entry refuses activation. GSTS and RTADDR in the integrated Live test were zero. |
| Display and termination | Independent 1280 × 800 framebuffer capture, all inventory and verdict glyphs matched serial output. Local HLT observed in both Secure Boot modes. | Unreadable output, firmware fallback, missing driver or an undocumented result require abandonment of the physical trial. GOP remains within the STANDARD profile. |

[Guest observations](admis.json) · [Raw pixels](admis-ecran.ppm.gz) · [Broker](../../../kernel/src/hardware/physical_dma.rs) · [VT-d table reader](../../../kernel/src/hardware/physical_dma/tables.rs) · [Host tests](aarch64-courtier.txt) · [Intel VT-d §9.9](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf) · [6F.1 Q35 capture](../nsh-novafs-6f1/report.en.md)

## Tests and exceptions

| Test | Result |
|---|---|
| Original 5O store | OVMF rejected the intact PE before entry, then tried the unbootable SATA witness. |
| Authorized 5O copy | Exactly one image digest added to db. 189 of 540,672 bytes changed. PK, KEK and dbx values, attributes and timestamps were identical. The archived original was rehashed. Disposable test stores were removed. |
| Altered PE on authorized copy | A distinct Authenticode digest, explicit rejection before its first instruction. No additional db entry. |
| Modified configuration or embedded driver | Limine stopped at the configuration digest or at the digest of the kernel containing the changed driver. On both host architectures the signed-catalog tests independently rejected modifications of the manifest, signature, package and payload. |
| Secure Boot off | Reduced-trust inventory completed, followed by an explicit refusal of the A8 Secure Boot profile and local halt. |
| SATA and Ethernet | Six SATA reads totaling 4,608 bytes before EFI entry. Counters remained constant through HLT and the disk content was unchanged. Each firmware rejection produced 58 reads totaling 46,592 bytes. Zero SATA writes and zero frames on either passive link. |
| Indirect effects | Two PCI command writes of the existing value 7 to xHCI occurred inside ExitBootServices. No traced writes after its successful return. A global zero-PCI-writes criterion fails. A physical exception requires a separate decision. |
| Regression | Replayed 14 historical Q35/ArmVirt VirtIO profiles and packet captures. Current host runs passed 11 driver and 12 EFI checks per architecture, plus three handoff and five broker cases. All nine ABI tests passed with 48 selectors. |

**Procedural deviation in a separate test.** An additional run of the legacy UDP Q35 launcher initialized an independent disposable store with test PK/KEK, a dummy dbx entry and its own loader digest. This exceeded the authorization for the A8 PE. The source store was separate from 5O, the output was temporary and its disappearance was verified. The original 5O archive still matches. This run is excluded from Secure Boot qualification. The reproduction procedure excludes that legacy Q35 launcher. The ArmVirt UDP functional test also completed. Each peer captured nine guest-transmitted and sixteen peer-transmitted frames. [ArmVirt counters](udp-arm.json) · [ArmVirt capture](udp-arm.pcap.gz) · [Q35 counters excluded from Secure Boot qualification](udp-q35.json) Neither PC was accessed. [Incident evidence](ecart-banc-udp.json) · [Prior network evidence](../ethernet-physique/README.en.md)

Factory-key admission, physical Ethernet, SATA DMA isolation and framebuffer ownership have no physical qualification in this delivery. The optional Windows query has not run on either PC. A positive display reports laboratory passive diagnostic completion. [Store diff](variables.json) · [Intact PE rejection](original.json) · [Altered PE](efi-altere.json) · [Altered driver](pilote-altere.json) · [Altered configuration](configuration.json) · [Exact capacity](capacite.json)

The private build directory occupied 2.05 GiB at cleanup. It was removed together with the last three working .fd copies after checking readers and the lock. Available disk space changed from 516.58 to 518.50 GiB. The archived 5O store, the evidence and the sparse Kingston candidate remain available. [Cleanup record](nettoyage.json)
