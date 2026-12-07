# NovaOS v0.25.0 · Hardware containment and Ethernet preparation

[Français](README.md) · [Physical observations](materiel.md) · [Qualification](qualification.md) · [Replay](reproduire.md) · [Operator](operateur.md)

**Recommendation for review.** Submit a single image for the next passive validation on both PCs. Keep A8 closed. CodexDev performed no physical boot, native physical USB write or physical Ethernet trial. Only base `ffb8272289813a784238fc5f5bbea067f9d1795f`, accepted after six boots of 4f137611, advanced main. The next candidate stays on `codex/v025-ethernet-physique-integre`.

## Common x86_64 candidate

- Private sibling archive `OS-archives/v025-confinement/novaos-passif.img`, 4,005,560,320 bytes.
- Whole SHA-256 `99d5bb00ac1f64477361832bb35184ab43d71b2a44c2608300f2918a3f339549`.
- Two byte-identical builds. STANDARD default and two optional fixed QR sheets. Active lab variants are separate. No USB stick prepared.
- [Public digests](SHA256SUMS), [tools and inputs](construction.json), [Q35 STANDARD](standard.png), [Q35 compressed fallback](qr.png). Original owner photographs remain private.

## Hardware decisions and critical path

1. **Dynabook first.** All four photographs agree in pairs. Three Dynabook engines are readable at 1.0. For FED90000 the old failure path discarded the rejected DWORD. The exact revision remains unknown. The new reader reports per-engine VER and limits compatible revisions to passive access. At the next joint trial only, please record both words if denied. Reading the other three engines authorises no active translations.
2. **Secure the shared FED91000 engine.** TGP, both xHCI controllers and protected NVMe share this scope. Inherited state permits neither root replacement nor DMA grant. Prove table ownership or safe transfer, confinement of each requester and alias, exclusions, interrupt routing and purge, then revocation. Both transports depend on this.
3. **MSI.** The [Linux, NVIDIA and BSD comparison](isolation.en.md) explains how host ALX can start without interpreting GM107 VSEC. The fix distinguishes Intel ACS DWORDs. The generic scope calculation conservatively groups devices and tests split conditions on models. [Four replays](groupes.txt) establish no physical separation. Keep the veto. Missing evidence includes effective ACS controls, disjoint decodes and closure of peer paths, aliases and interrupt routes involving the opaque group. No BIOS change requested.
4. **Separate handover decisions.** The [proposed NOVALOGS protocol](remise.md) requires continuous boot media identity, a single controller, preallocated sectors, verified shutdown and independent protection evidence. On Dynabook corroborate 00:14.0 and exclude 00:0d.0. For Ethernet assess TGP then ALX ownership, PHY, drain and isolation before proposing activation limited to the authorised peer. Q35 grants no OEM authority.

[Phase measurements](mesures.md) distinguish overlapping costs. Sharing a complete check across consecutive engines saves 783 unmaps on the four-engine fixture. Any improvement over roughly 42 seconds on hardware remains to be measured during ordinary trials. [Sources and licences](sources.md) · [PCIe capabilities](catalogue.md).

Laboratory gates passed, including 13 isolated Ethernet scenarios and eight NOVALOGS cases. The corrected pixel comparator runs before bench allocation. The [operator checklist](operateur.md) requests all three entries on each PC without video. No integration before physical qualification and approval.
