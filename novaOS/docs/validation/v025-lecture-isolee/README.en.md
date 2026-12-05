# NovaOS v0.25.0 · Observe VT-d while retaining the hardware veto

[Français](README.md) · [Linux sequence](linux.en.md) · [Proof and critical path](proof.en.md) · [Qualification](qualification.md) · [Replay](reproduire.md) · [Operator checklist](operateur.md)

**Passive candidate for engineering review. A8 closed.** No physical boot of this image, physical USB write, BIOS change or update to main. Physical Ethernet remains unqualified.

## Decision

The kernel can now observe an engine when CPU routing excludes the opaque endpoint and every independent check for that engine holds. The GPU veto remains binding on handover. On the same completed simulated inputs the test moves from two denials to two possible observations. Ambiguous routing still fails.

| MSI question | Evidence |
|---|---|
| Why can Linux read the units? | Early DMAR discovery precedes graphics drivers. Linux can later program ACS, group requesters and install tables. Actual Linux translation on this machine remains unknown. |
| What was observed physically? | FED90000 covers integrated graphics. FED91000 covers the other fifteen functions including ALX, xHCI, SATA and the discrete GPU. Both reads were denied on `4f137611`. |
| What is missing? | Current bridge control, real PCIe tail from +900, stable windows, claims and registers per unit. On A110/A113 ACS CAP=000F but actual CTL at +148 remains unknown. |
| When can a driver start? | Only after separate ownership, requester separation or shutdown, DMA/IRQ isolation and revocation, storage protection and explicit approval. Successful reads alone grant nothing. |

## Common MSI and Dynabook candidate

One x86_64 image of **4,005,560,320 bytes**. Two identical builds. Private archive beside the repository at `OS-archives/v025-lecture-isolee/novaos-passif.img`. Whole-image SHA-256

```text
668323329c3b28e3a227fbe0ffd3bd964879ffcc1df4cbb04507f69f785f9135
```

The earlier `99d5bb00` candidate remains archived. No intermediate boot required. The [last reported physical validation](../v025-confinement/materiel.md) was for `4f137611`. After authorization, submit all three menu entries per PC together. Keep still photographs and use this revision's reader. On Dynabook prioritize FED91000 and the raw VER word at FED90000.

[Build and revisions](construction.json) · [Verified sources](sources.md) · [Simulation only](peg-simulation.bin) · [Evidence digests](SHA256SUMS)
