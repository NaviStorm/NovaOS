# NovaOS v0.25.0 · VT-d attribution and hardware handoff

[Français](README.md) · [Physical evidence and analysis](materiel.md) · [Qualification](qualification.md) · [NOVALOGS](usb.md) · [Sources](references.md) · [Replay](reproduire.md) · [Proposed trial](operateur.md) · [SHA-256](SHA256SUMS)

**Recommendation. Keep this candidate on the development branch and A8 closed.** The owner accepted all six boots of `3415574c`. After checking the reports and regression evidence, only the preceding revision `ad4bb5b6144f795fbcc8bcfa0072a86d65ad43ba` was fast-forwarded into main. The new image passed lab checks. Integration awaits physical validation on both PCs and a separate decision.

## One candidate

Private project archive `OS-archives/v025-attribution-pi/novaos-passif.img`, x86_64, **4,005,560,320 bytes**. Full SHA-256 **`4f137611c538f00e427e73c88cae11fe36476df90d67fe7eb37d32cd306e4676`**. Two byte-identical builds. [Manifest and source revision](construction.json). Never deploy the active lab builds on a USB stick.

The default entry is passive. Choose the second for fixed compressed QR symbols or the third for raw symbols. The [extended appendix](format.md) preserves per-unit evidence and the declared USB path even on local denial where available. Use this revision's reader. No video required. No physical deposit, active driver or DMA loan is authorised.

## Established evidence

| Previous 3415574c boots | Verified result | Still unknown |
|---|---|---|
| Dynabook | Identical bytes from 3 compressed and 22 raw symbols. 21/21 functions, 2,519 verified unmaps. DPC and VC passed. 0/4 DRHD admitted | Allocator of the MCHBAR range and evidence for each of the four units |
| MSI | Identical bytes from 2 compressed and 18 raw symbols. 16/16 functions, 996 verified unmaps. 0/2 DRHD admitted | Independent exclusion of GM107, lateral paths and IRQ coverage |

On Dynabook the previous loader reported an unknown image because it never checked its role for MCHBAR. The new gate checks PI at both endpoints, loaded image, DXE or bridge code and hardware route. Only combined evidence and exclusions can permit temporary RO/NX/UC observation. On MSI neither bridge proves mandatory redirection through the IOMMU. The veto remains necessary. Synthetic positives provide no physical measurement.

The lab covered all three menu entries, memory counterexamples, ArmVirt/GICv2, 48 selectors, eight NOVALOGS boots and 13 isolated Ethernet cases. The active profiles have separate binaries.

## Critical path

1. Once approved, identify the Dynabook allocator at FEDC0000, record permitted MCH reads and all four DRHD decisions, starting with **FED91000**. Capture the xHCI path in the same run. Unknown or third-party producers need documentation or independent proof of non-conflict. Reservation alone grants no access.
2. On MSI obtain evidence bounding VSEC effects and aliases or prove end-to-end independent exclusion. Disjoint ordinary windows are insufficient. Preserve graphics and USB reserved ranges and storage.
3. Establish requester identities and aliases, inherited state, dedicated domains and pages, IRQ routing and drainage, revocation and quarantine for each candidate controller. Protect peers without global reset. Passive register access alone cannot authorise activation.
4. NOVALOGS additionally requires continuous media and port identity, exclusive xHCI handoff and real durability. Obtain separate bounded physical approval before testing the Intel TGP and ALX B0 Ring 3 Ethernet drivers, PHYs and teardown. No Q35 authority transfers.

No physical trial of this delivery, OEM firmware change or physical USB write. Automatic USB logging remains blocked on PCs. The official version is unchanged.
