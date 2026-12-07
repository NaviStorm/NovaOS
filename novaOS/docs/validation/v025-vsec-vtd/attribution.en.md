# From the observed VSEC to VT-d admission

[Français](attribution.fr.md) · [Sources and digests](references.md) · [37 functions](population.md) · [Qualification](README.en.md)

## Reproduced refusal

Both entries on the [Dynabook](../qualifications-demarrage.md) passed the graphics SR-IOV check at 00:02.0. The next stop concerned PCIe configuration at 00:14.3. In d99c9eab the reader rejected proprietary bodies unconditionally. The [differential replay](../../../boot/preparation-a8/comparer_vsec.py) builds both readers and presents the same four cases to each. The original stops before reading any body words every time. The candidate still rejects an unknown identity before accessing the body, an unreadable body and a pointer into another BAR. Only the documented fixture completes inventory, with two reads of three words. This explains the earlier stop. The actual body remains unmeasured on the machine.

## Decoding

The first two rows were observed. The remaining three values are **test inputs only**. Table values are hexadecimal. [Intel 631120-002, §§21.1.42–46](https://cdrdv2-public.intel.com/631120/631120-002.pdf#page=854).

| Offset | Word | Meaning |
|---|---|---|
| 164 | 0001000B | PCIe VSEC 000B, extended version 1, end of chain. |
| 168 | 01400010 | Intel ID 0010 DevIdle, internal revision 0, length 014 or 20 bytes including both headers. Exclusive end 178. |
| 16C | 00000000 | SW LTR unimplemented. Require clear VALID and reserved bits. Invalid location and BAR fields carry no authority. |
| 170 | 31800001 | Valid DevIdle pointer into BAR0. Extract bits 31..20 as a byte displacement, here 318. Never access the target. |
| 174 | 00000800 | Power-on latency. Scales 2 and 3 mean 1 and 32 µs. Intel defines zero POLV as less than 1 µs. Reject other scales and nonzero reserved bits. |

DevIdle describes a device idle state. Latency is informational. The pointer identifies an MMIO power control within an existing aperture. Writing there could change function state. The reader only inspects configuration and never requests idle, follows the pointer, reads NVM, enables VFs or grants DMA. Excluding any additional aperture requires both the documented profile and containment in an independently excluded range.

## Cumulative conditions

1. The [shared reader](../../../boot/preparation-a8/ressources_natives.rs) follows links from the root, including backward links. It checks configuration page bounds, version, alignment, cycles and word intersections. Byte lengths must be multiples of four, at least 8 (12 for the word-oriented DVSEC prefix). This is a conservative implementation restriction. Reserve the full span before interpreting the body.
2. For 000B the function supplies the vendor. For 0023 the designated vendor comes from the second word and the ID from the low 16 bits of the third. Both have a four-bit internal revision. A well-formed header cannot establish resource effects. DVSECs including CXL locators and unclassified VSECs remain blocking. No opaque body scan.
3. The [Intel profile](../../../boot/preparation-a8/constructeur.rs) requires 8086:A0F0, class 028000, revision 00, 10 or 20, PCIe type 0 without a bridge on bus 0 D20:F3, one linked entry at 164 and the exact identity above. This offset comes from the family layout. Selection uses neither a machine name nor a physical address. Revisions 00 and 10 are documented without physical validation. Read the three body words only after checking the full chain. Reject unreadable words, missing validity, reserved fields, misalignment and another BAR.
4. Require a unique EFI memory assignment for non-prefetchable 64-bit BAR0, aligned 16 KiB, nonzero base matching the register, identity CPU translation. Check additions and containment of the entire word. Exclude the complete BAR and retain all EFI/PI, bridge, neighbouring window and overlap checks. The historical EFI address 603D164000 and Windows address 7FFFEB8000 belong to different contexts. Neither is injected in production.
5. Compare both views and subsequent inventories. A change, disappearance or unproven removal prevents admission. Sample agreement cannot prove continuity between reads. Tests vary each word separately and remove the profile. The instability test exposed six header reads where two were expected. The previous ACS traversal could follow a changed link. ACS, ATS, PRI and PASID now reuse checked locations. Reject a changed link before reading its new target. The test forbids even a read of the serial number placed there.

## Remaining dependencies

The [projections](../../../boot/preparation-a8/rejeu_bar/populations.rs) preserve the two reported VSEC words and six SR-IOV fields. Unobserved links, missing capabilities, DevIdle body, missing BAR states, resources and responses needed for the full traversal remain simulated where absent. Negative tests exercise bounds, overlaps, profiles and mutations on both host architectures.

Partial MCFG (167 MiB outside MCFG excluded), SPI, BAR, ReBAR, VF BAR, aliases, MCHBAR and adjacent decoder checks still apply. Temporary mappings remain RO/NX/UC with verified removal. In the model the default DRHD covering Ethernet FED91000 comes first, then FED90000 on both profiles and FED84000/FED85000 on Dynabook. Each receives injected VER=10, CAP=1234, ECAP=A, GSTS=FSTS=0. No inherited tables are followed. These six paths test the reader. No physical reading of these registers is established here.

PCH chapter 12 warrants checking root ports including ACS, DPC, L1SS and Secondary PCIe. Other functions have idle descriptors in conventional capability 09 (see chapters 9, 11, 19 and 23). Layouts may differ. The CNVi profile excludes them. Thunderbolt, SSD, card reader and 3165 paths still need their actual chains. ReBAR and SR-IOV retain size, version, index, ownership and enable checks. Intel telemetry tables, CXL ranges, Enhanced Allocation, MR-IOV and Alternate Protocol remain blocked wherever effects are uncertain. The inventories lack complete extended pages. No specific next hardware obstacle can be inferred. Photograph the words and first refusal without presuming the cause.
