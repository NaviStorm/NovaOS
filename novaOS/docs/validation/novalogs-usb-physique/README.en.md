# NOVALOGS v2 on the native USB path

**Decision proposed on 2 December 2026: keep physical writes closed.** All four Q35 boots reached the passive verdict and QR fallback without a lab signer. The guest identified the controller used by its loader. After an independent observer removed the boot device, the guest still saw exactly the same EFI origin record. Successful publication of all five files remains qualified under the instrumented v2 profile at `1589ea903fdec7956c46e34623ef1ab607980abc`. [Français](README.md) · [Evidence](q35.zip) · [Reproduction and sources](reproduire.md) · [Historical v2 report](../novalogs-export-natif/qualification-v2.en.md)

## What the loader and kernel measure

Limine starts from the partition handle for the loaded image and the whole-disk handle resolved by the Live loader. It follows the ACPI root and PCI path to the device's PCI I/O handle, checks the xHCI class, location and HD/GPT node, and reads the partition and disk geometry from their Block I/O interfaces. The new collector issues no block I/O or reset. Its 184-byte record contains the USB route, the LUN if explicitly present, geometry and controller observations. The kernel copies the record twice through its existing protected memory reader, checks lengths, and matches the BDF, PCI ID and revision to a unique function. The record and inventory both originate from firmware. QMP supplies a separate observation of the controller's BDF. [EFI collector](../../../boot/novalogs/usb/origine.h) · [Kernel decoder](../../../boot/novalogs/usb/origine.rs)

Reads through PCI I/O use only the selected handle’s BAR0 after resource normalization and overlap checks. The code checks memory decoding, register bounds and the extended capability chain. It reads USBCMD, USBSTS and any Legacy Support/SMI registers, leaving ownership bits, W1C bits and doorbells unchanged. More than 1,024 extended capability headers exhausts the pre-OS observation budget and makes this field unavailable. Up to six USB nodes describe a route through the USB hierarchy. Their port numbers are relative to each parent. A missing LUN node is reported as unknown. [Register reader](../../../boot/novalogs/usb/observation.h)

## Results on Q35

QEMU 11.1.4, inactive OVMF, 384 MiB of RAM, one xAPIC vCPU, a writable 68 MiB USB medium and separate writable 4 MiB SATA and NVMe witnesses. The native kernel build excludes the 6C/Q35 authority. The external process observed the VM and injected the disconnect. It supplied neither signatures nor guest admission decisions.

| Boot | Independent observation | Guest decision |
|---|---|---|
| Single medium | QMP showed 0000:00:02.0 and port 1. EFI recorded route (0,0), 139,264 sectors of 512 bytes, and ESP 2048+67584. | A DRHD was declared. Its MMIO range could not be independently attributed through the platform initialization interfaces. Refusal and 13 QR pages. |
| Clone | Identical media on ports 1 and 2. Firmware loaded the first. Both complete digests were preserved. | Same EFI origin and refusal. Zero bytes written to either disk. |
| Disconnect | QMP removed the stick at kernel entry after EBS. The USB device count fell to zero. | Same EFI origin as when the stick was present. No new transfer or write lease. |
| No VT-d unit | Q35 started without an Intel IOMMU device. | Unresolved DRHD, refusal, QR and terminal verdict. |

EFI observed xHCI 1.0, eight ports, RUN=1, HALT=0, two extended capabilities and no Legacy Support capability. QEMU then recorded an xHCI stop before `nova_start`. A stop does not identify page owners or the last event consumed by firmware. The single-medium boot included 282 BOT submissions and 862 doorbell writes before kernel entry. The kernel-to-verdict interval contained zero BOT submissions, doorbell writes, xHCI resets or stops, traced IDE commands and traced VT-d writes. Block counters remained stable and full-media SHA-256 checks passed. Firmware had already read 4,608 bytes on SATA at kernel entry. All four boots used one inactive OVMF working copy. Trust databases were checked before and after each boot, the copy was removed and the originals rechecked. An earlier attempt ended before guest execution. QEMU needed a read-only descriptor for the same writable backing file. The replacement copy for the four boots was explicitly approved.

The RAM console used 2,572 of 4,096 bytes with DMAR and 2,077 bytes without it. Kernel entry to terminal took 26.697–26.708 seconds including QR display and observation. Native unsupervised write throughput remains unmeasured. Tested 71,303,168-byte virtual image SHA-256: `d62a4f3a63687d196addbd89def422618df3661027880600395bdf455aa61848`. The gates for producing a 4,005,560,320-byte Kingston candidate remain closed.

## File layout, ownership and durability

The no-std Rust validator accepts an EFI record and a sector reader that already holds a read lease. It checks the protective MBR, both GPT headers and CRCs, both entry arrays, ESP identity and bounds, both complete NOVALOGS FATs, boot and FSInfo sectors and backups, directories and all five cluster chains in every BOOT slot. Its references derive from the existing v2 generator. It scans every sector of a prospective empty slot, skips a previously touched slot, and stops on a read error. The qualified layout uses 512-byte sectors. Its result describes five extents without granting permission to write them. The refusing kernel made no USB read to feed this library. [Validator](../../../boot/novalogs/usb/disposition.rs) · [Profile generator](../../../boot/novalogs/usb/profil.py)

Checking the first empty slot on the actual lab file took 3,366 sector reads. One host test took 25.966 ms on Darwin ARM64 and 39.005 ms under Rosetta. The validator streams SHA-256 over sectors without heap allocations. The Kingston geometry test used generated records in memory.

| Property | Evidence and scope |
|---|---|
| Boot origin, refusal, QR and protected disks | Four current boots, independent QMP and USB/IDE traces, whole-device digests. |
| Firmware handoff and pending DMA | Pre-EBS RUN/HALT and a subsequent observer-recorded stop. The native side lacks a provable ledger of the rings, outstanding TRBs, event cycle state and draining or revocation acknowledgements. |
| MMIO attribution and VT-d | Two guest refusal reasons. Host tests exercise changed resources, synthetic legacy/SMI state, malformed or out-of-BAR capability chains. The guest did not open an incorrect DMA domain. |
| GPT, FAT, occupied/partial slots, bounds | Rust tests on two geometries, I/O errors, second FAT, last sector of the marker and all eight slots occupied. Six independent mutations on the lab file. |
| Out-of-bounds requests, FLUSH/readback faults, interruption and revocation | Host producer/guardian tests. The signed v2 campaign remains the positive reference for WRITE(10), SYNCHRONIZE CACHE(10), READ(10), verification of four payloads and publication of SHA256SUMS last. The new native path issued none of those commands. |
| Ring 3 service, IRQs, invalidation and release | No native physical xHCI data path was admitted. No pages were mapped or lent in these four guests. Quarantine of an uncertain transfer and revocation of a live physical lease remain unqualified. |

The target device manager identifies an interface and LUN. The kernel retains the MMIO mappings, VT-d domain, interrupts and revocation. An isolated driver receives only its own rings and buffers. The broker receives the five extents. The logging service receives file roles. BOT must verify tags, residue and status. SYNCHRONIZE CACHE must use IMMED=0, followed by verified readback. A failed flush prevents marker publication. Losing the response to a marker command makes the outcome indeterminate and prevents slot reuse. Successful readback alone cannot demonstrate flash persistence after power loss. A physical Ring 3 xHCI driver is not launched by this release.

## Physical evidence and remaining prerequisites

Private archive CRCs, six member digests, ACPI signatures, lengths and checksums were verified locally. Windows resource assignments are observations from Windows. The local script can reproduce their exact ranges without publishing OEM inventory contents. [Public inventory](../../../tests/fixtures/hardware/README.md) · [DMAR assignments](../ethernet-vtd-physique/README.md) · [Local inventory reader](../../../boot/novalogs/usb/inventaires.py)

| Machine | xHCI functions | Isolation evidence |
|---|---|---|
| MSI GE62 6QC | 00:14.0, 8086:A12F rev. 31h. One 64 KiB Windows memory range and one IRQ resource. | Default U2 covers SATA at 00:17.0, Ethernet and Wi-Fi. An RMRR includes xHCI. The preceding physical diagnostic could read 0/2 DRHD units. |
| Dynabook TECRA A50-J | 00:0d.0 8086:9A13 rev. 01h and 00:14.0 8086:A0ED rev. 20h. One 64 KiB range and one IRQ resource each. 00:0d.2 is class 0c0340. | Default U4 also covers NVMe 58:00.0, Ethernet and Wi-Fi. The RMRR targets the iGPU. The preceding diagnostic could read 0/4 units. The function serving the boot port is unknown. |

Active domain IDs, requester aliases, MSI/MSI-X routing, IRTEs and ownership of pages at EBS remain undetermined. Earlier video captured 17/25 MSI and 23/30 Dynabook pages. Existing PCI descriptor corrections remain in place. [Descriptor replay](../vtd-correction-descripteurs-reels/README.md)

**Passive acquisition for a separate MOE decision.** On the same boot capture the loaded-image path, BDF, port and interface at every hub, explicit LUN if available, geometry, translated BAR0 and exclusions, GCD/ECAM and DRHD resource declarations, xHCI Legacy/SMI state, RUN/HALT and neighbouring devices. Preserve QR and the refusal reason when an aperture is unresolved. Before granting a lease the native authority will also need continuous observation of port, reset and media/LUN events from boot, ring ownership, control of the VT-d group, and acknowledged draining and revocation. A serial, GUID, signature over a snapshot, two consistent register reads or a separate Windows inventory cannot establish the missing interval.

## Regression evidence

The 48 ABI selectors were checked. ArmVirt GICv2, SMP/SMT, x2APIC, multidomain VT-d, the Ring 3 Ethernet drivers, 82574L ICMPv4, nsh and netctl retain their historical qualification scopes. The four new boots used one xAPIC CPU and did not activate networking. Physical network A8 remains closed.

All 18 v2 evidence digests passed. The 28 archived 6C boots were verified. The unchanged macOS reader recovered the five historical files from eight recorded chunks in BOOT0001, checking the final marker, all five sizes and digests, and **11,548 logical bytes**. Rebuilding the initial historical medium from an extraction of `1589ea90` gave `df63314a8af86fcc38f43c5208cbff88835e7e99c7b6676962a33be42a6e9257`. The archive expects `a4fac80fe582fa03aca297258e08340f3ee31c232d87878dca4802ca73686964`. The full-image verifier rejected the substitution. Full replay of the eight v2 boots therefore remains historical evidence. The exact cause of the rebuild difference is open. [Full-image verifier](../../../boot/novalogs/verifier_natif.py) · [Logical-file verification](../../../boot/novalogs/usb/preuves.py)

### Decoder scope

The profile accepts a concrete ACPI HID root, PCI and USB nodes, an optional LUN and a GPT partition node. USB class paths, other root encodings and multi-instance paths are refused. Register observations cover xHCI 1.x. Layout validation uses the eight preallocated slots and geometry defined by the v2 generator. These bounds describe this collector and format. The current native profile refuses every write lease.

A second complete build in a separate directory reproduced the EFI, kernel and every byte of the Q35 medium. Checking the first BOOT slot again took 25.817 ms on ARM64 and 38.206 ms under Rosetta for 3,366 sectors. [Host measurements](hote.json) · [Component hashes](reproduire.md)
