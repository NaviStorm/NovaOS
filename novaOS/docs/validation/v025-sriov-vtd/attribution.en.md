# From the graphics observation to VT-d registers

[Français](attribution.fr.md) · [Results](README.en.md) · [Technical references](references.md)

## Why the previous reader stopped

The owner reported the same STANDARD and QR results on the Dynabook TECRA A50-J with `dce5dc0e…`. The [permanent record](../qualifications-demarrage.md) lists the measurements. Host bridge 8086:9A14 rev 01 reported PCIEXBAR C0000001, MCHBAR FEDC0001, stable CAPID0_A F2006410, VTDD clear, stable EPBAR FEDA1001 and DMIBAR FEDA0001. EFI and PI agreed on ECAM and the root route checked out. MCFG covers 89 of 256 buses. EFI supplied 21/21 functions, 28 PCI and 42 PI exclusions, three platform resources, 18 assigned resources, one uncertain envelope, 92 memory descriptors and one RMRR. Both boots reported 22 verified mapping removals, none uncertain, no R02, no active driver and zero of four DRHD units admitted. The previous BAR stop at `00:00.1` disappeared. A complete EFI list alone does not validate native configuration pages.

On Intel graphics 8086:9A49 at `0000:00:02.0`, the DWORD at +320h was 00010010h, extended ID 0010, version 1, end of list. The ID veto dates back to [c2516cc6](https://github.com/NaviStorm/NovaOS/commit/c2516cc627ba27321fd425f25b2cfc1d3397be32) and remains in 34797393. The [differential test](../../../boot/preparation-a8/comparer_sriov.py) instruments reads by 34797393 and the candidate on the same input. The parent rejects before reading the body for every SR-IOV case. The candidate rejects the unreadable and armed examples and continues PCI inspection for consistent inactive state. An unknown ID previously traversed now blocks. See [case output](hotes-bar.json).

This explains the observed first stop. Actual VF state and further physical admission remain unknown. The incoming link, missing header words and additional values used by the [full replay](../../../boot/preparation-a8/rejeu_bar/populations.rs) are synthetic. The [37 projections](population.md) keep earlier EFI and Windows evidence separate.

## Admission rule

1. Start with an attributed ECAM route. Bound traversal to the 4 KiB configuration page. Mark consumed words, allow backwards links to free offsets, reject detected cycles, overflows and overlaps. Reserve the 64-byte SR-IOV body and VF ReBAR records before pairing them in either order. Skip serial number contents.
2. Require two consistent page observations including links and VF words. Repeat inventories around decoder checks and compare the set of PFs and their VF records. A change or disappearance latches rejection for this observation. Sampling cannot detect a change followed by a return to the original state between reads. Activation would need exclusive authority.
3. Check version, capabilities, control, status, counts, descriptive dependency link, VF Device ID and page masks. A nonzero selection must be one supported bit. Reject missing active selection, armed or pending migration, unqualified tags and live ARI hierarchy. The bridge path already rejects ARI forwarding. ACS, ATS, PRI and PASID observations grant no isolation group, interrupt route or DMA authority.
4. With nonzero NumVFs, potential RIDs run from PF RID + First VF Offset to that value + (NumVFs − 1) × VF Stride in the same segment. Check arithmetic and a nonzero stride for multiple VFs. Vendor comes from the PF. Offset and stride can depend on NumVFs. Never change the count to probe identities or follow a computed RID.
5. Decode six VF BAR words as 32-bit memory or 64-bit pairs. Check page and known size alignment. Zero proves no size. VF ReBAR v1 supplies a per-VF stride only with matching index, pair, mask and current size in the low 28 supported size codes. Extended encodings remain refused. For an assigned base and known stride, check the exclusive bus end at base + TotalVFs × stride, width, other known envelopes and relevant bus exclusions. This conservative bound grants no CPU translation. No sizing writes, migration table access or inherited DMA pointer traversal.
6. **Inactive** requires clear VF Enable and VF MSE, a stable coherent structure and no competing armed mechanism. Even a programmed NumVFs then gives no VF memory response in this model. Unknown dormant sizes remain unknown. All prior exclusions stand. **Active** blocks even with MSE clear or all sizes known. Live VF translation, aliases, domains and interrupt routes lack sufficient evidence. **Indeterminate** blocks on contradiction, unsupported structure or lost evidence. Display the reason and available words without rereading after unmapping.

## Further obstacles

| Mechanism | Decision |
|---|---|
| PF ReBAR 0015, VF 0024 | Separate indexes. Reject duplicates, unsupported sizes, upper words used as indexes, orphan VF ReBAR or impossible lengths. |
| VSEC 000B, DVSEC **0023** | Check minimum length and page bounds, read available identification and refuse unassigned vendor payloads pending a vendor and revision contract. |
| Alternate Protocol **002B**, MR-IOV 0011, multicast 0012, multiplexing 001A, conventional Enhanced Allocation | Explicit veto while forwarding, extra resources or owners are unknown. |
| Other extended ID or version outside the allowlist | Refuse with last available header and offset. Unused bodies do not undergo full standards validation. |

EFI/PI records, bridge paths, collisions and adjacent decoders remain possible blockers. The Dynabook's 167 MiB outside MCFG and SPI remain excluded. The [native path](../../../kernel/src/memory/mmio_passif.rs) checks MCHBAR, decoders, individual DRHD scopes, exclusions and stability before using temporary RO/NX/UC pages. The default scope covers Ethernet in the projections and goes first. The fixture gives `fed91000`. No machine-specific selection occurs. An uncertain removal vetoes any further insertion.

The completed simulations read that unit first, then `fed90000` on MSI and `fed90000, fed84000, fed85000` on Dynabook. Injected values are VER 10h, CAP 1234h, ECAP Ah, zero GSTS and FSTS. The test also checks root presence and applicable queue and interrupt states without dereferencing pointers. SPI, uncovered pages and sentinel pointer targets stay untouched. Individual missing titles, changed NumVFs and unbounded enabled VFs block progress. All six reads remain simulated. Q35 must still reject the missing independent decoder.
