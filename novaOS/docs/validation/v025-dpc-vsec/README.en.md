# NovaOS v0.25.0 · Intel DPC, NVIDIA VSEC and combined PCIe collection

[Français](README.md) · [Attribution and bounds](attribution.en.md) · [Sources](references.md) · [Four-boot record](campagne.md) · [Replay](reproduire.md)

**Passive lab candidate. Integration blocked. Physical network gate A8 closed.** This work made no boots, firmware changes or device accesses on either PC. The diagnostic image activates no drivers. Active Ethernet runs in a separate isolated Q35 product.

## Single deliverable

| Item | Reference |
|---|---|
| Branch | `codex/v025-ethernet-physique-integre`, unmerged |
| Preserved main | `7d7e9ea8f082063edc24b8f81582d37e91229f7a` |
| Starting point | `61d670d58c987299f46c60a3a77d2fa420d4f82d` |
| [Tested source](https://github.com/NaviStorm/NovaOS/commit/507b8760bab9d5ff0b9803e0e964b64aec4f73d6) | `507b8760bab9d5ff0b9803e0e964b64aec4f73d6` |
| Private archive relative to the repository's parent | `OS-archives/v025-dpc-vsec/novaos-passif.img`, x86_64, 4,005,560,320 bytes |
| Full SHA-256 | `fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441` |

Two clean builds with Limine 10.8.5, comparison of staging directories and entire images, archive comparison and readback. See [build](construction.json), [qualification](qualification.json) and [public hashes](SHA256SUMS). Retain this image for the four observations and cross-checks until an approved replacement exists. The delivery USB image remains outside Git.

## Decisions by machine

| Owner observations from previous candidate `fab25cc7` | Current result |
|---|---|
| Dynabook TECRA A50-J, 55 verified unmaps, 0 uncertain, 0 drivers, 0/4 DRHD | Previous inventory matches 8086:9a23 revision 01. The prior reader checked a length skipped on main. Under the tested port conditions the new reader excludes the DPC page suffix and retains the raw zero. Actual port flags, FLIT support, VC on 58:00.0 and all four units still need hardware evidence. |
| MSI GE62 6QC, 247 verified unmaps, 0 uncertain, 0 drivers, 0/2 DRHD | Rejection of 10de:139b A2 remains necessary. GM107 masks describe save/restore. VSEC access effects and resource decoding remain unknown. In the model, the inventory continues through ALX without touching the NVIDIA payload or DRHD pages. |

The [transcript](population.md) distinguishes photographed words, previous data and simulated additions. Both physical readings of the priority unit FED91000 remain unproven. PASSIF OK means that the diagnostic reached local halt. Each unit retains a separate verdict.

## Completed checks

| Check | Result and boundary |
|---|---|
| [Three revisions, two host ISAs](hotes-bar.json) | Matching DPC, VSEC and VC differential on native Darwin ARM64 and x86_64 under Rosetta. Per ISA, 76 Rust handoff, inventory, MMIO, inheritance and appendix tests, 3 console tests, EFI C tests and 7 optical Python checks. All 48 ABI selectors preserved. |
| [PCIe](capacites.md) | VC, MFVC, tables, EFI and RCRB exclusions, aliases, SR-IOV, mutations, truncation, backwards links and overlap. 128 size/FLIT/RP cases. Local refusals remain visible and binding. Buses lacking independent routing proof stay closed. |
| [Passive Q35](traces.zip) | 9/9 candidate boots, STANDARD and QR, 1/2/4/6/8 vCPUs, xAPIC and x2APIC, sparse APIC IDs including 0/2/4/6, high and fragmented memory. Each run verified 738 RO/NX/UC unmaps, zero uncertain and zero active drivers. Expected FED90000 rejection for lack of an independent decoder on Q35. |
| [Console and HHDM](console.md) | Matching pixels, native 8 × 16 Spleen at Full HD. Separate historical fault controls reproduced R02 Occupied and [Missing](hhdm-ancienne.png). Corrected path completed. Panel readability remains untested. |
| [QR](qr.png) | Three complete pixel reconstructions of 15 pages and 7,194 bytes each. Digest and JSON-to-binary round trip checked. Nine matching EFI/ECAM identities and classes plus the DRHD refusal in each. Actual PC page counts will depend on collected data. |
| Media | USB image and SATA/NVMe witnesses unchanged. No observed writes. Counters stable during the instrumented interval. Each SATA baseline already contained 4,608 bytes read during loading. No inference about physical I/O. No NOVALOGS export. |
| ArmVirt | Matching GICv2 preflight, 1/2/4/8 vCPU SMP and protection checks. Scope limited to AArch64 regression. |
| [Separate Ethernet product](ethernet.en.md) | 13/13 Q35 scenarios including expected refusals. Required verifier passed. Separate replay of 930 historical frames. Ring 3 ALX B0 and TGP models. Network stack unchanged. |
| Variable stores | Shared lock, one reused inactive copy per bench and profile, PK, KEK, db and dbx checked around each boot, copies removed and originals verified. No Secure Boot active or UTM run. |

See [analysis](attribution.en.md) for collection boundaries. Global translation, teardown or route proof failure can still prevent dependent observations. QR reports missing functions and the available reason. The previous VC dossier still replays offline.

## Critical path to physical Ethernet

1. Obtain approval for **one combined passive campaign** using the [record](campagne.md). Tie mode and image identity to both PCs. Process all failed or unobserved functions together, prioritizing FED91000. Seek the applicable GM107 definition independently. Avoid one image per obstacle.
2. Establish BAR ownership, bridges, CPU routes, exclusions, Requester IDs, aliases, RMRRs and DRHD assignments across each dependent population. Earlier group replays retain Ambigu/Alias refusals. Reading VT-d alone grants no ownership.
3. Establish continuous authority, MAC and PHY quiescence, private pages and domains, independent interrupts, revocation, drain and invalidation before reuse. Quarantine whenever proof is incomplete. Preserve other domains including USB and storage.
4. Resolve actual ALX B0 and Intel TGP revision handling, handoff sequences and errata separately. Submit the four results and remaining obstacles to engineering. Integration requires physical validation of both PCs and approval. Physical activation additionally requires explicit A8 authority.

Console enhancements beyond diagnostic maintenance, post-quantum work, other media, tethering, native NOVALOGS and historical cleanup remain deferred. Existing roadmap commitments stand.
