# NovaAuth 08C · Removing the NovaOS copies

[Français](README.md) · [Assembly](../../README.en.md) · [Replay](replay.md) · [Checksums](SHA256SUMS) · [Historical index](index.md)

**113 copies removed, no other deletions.** The [removal commit](https://github.com/NaviStorm/NovaOS/commit/8f78621d719b975ac40c5792bc7e00c45983e7cf) has [08B](https://github.com/NaviStorm/NovaOS/blob/fc3eb91de09812b9c208f09d6d700fc64536802f/components/raccordement/novaauth/README.en.md) as its sole parent. Its 630,586 tracked bytes remain in Git history. Physical disk savings cannot be inferred from this number. Integration into main requires separate review.

## Working with the sources

The [lock](../../../novaauth.lock.json) selects the [private NovaAuth delivery](https://github.com/NovaOS-Foundation/NovaAuth/tree/f435bae92ba42df60faebb8021a97232b0546ce2). Change sources in the provider and review any lock update explicitly. Create a fresh assembly. It restores all 113 paths and modes from local Git objects. All eight locks, contracts and the kernel builder are unchanged.

| Owner | Decision and use |
|---|---|
| NovaAuth | The [per-file decisions](decisions.json) identify objects, digests, readers, profiles and recovery. The three 0.1.0 Cargo roots keep their manifests and locks in the assembly. |
| NovaOS | Keep 70 system neighbours and nine reserved fixtures. Orchestration, policy and effectors remain in the integrator. No additional fixture distribution. |
| NovaSDK | Retain `novaOS/LICENSE` and check the shared MIT notice in place. SDK contracts and clients remain with their provider. |

Use the checked Make targets or `python3 -B components/novacoreutils.py run -- …` in the assembly. Use locked offline Cargo, disable local Python bytecode and keep outputs outside the mixed directory. Raw commands bypass admission and can fail in the checkout. The registry uses a private index and needs historical integrator objects.

The [reader review](readers.json) classifies 107 recipe leads including 21 Git hints and 373 static observations across 240 path pairs. Mentions, conditional edges and module searches do not establish execution. Lab storage, kernel builder watches, the non-UEFI catalogue, textual UEFI pkg01 inclusion and PCI/E2400 Python imports retain their assembled paths. Git exports, historic comparisons and 20 patches require the original revision and preimage. Production controls, current recipes and functional tests needed no changes.

Local checks covered script and configuration paths, relevant ignored outputs, links, open readers and suspended trees. No examined dependency required the active copies. Generated historical dependencies and archival references alone do not establish current use. Preserve all nine secondary trees in place. Across the two R2 trees, 180 occurrences match, 44 differ and two are absent. Their 165 distinct commits outside the base, logs, fixtures and H19 quarantine remain separate and suspended.

## Preservation and navigation

- [Fresh targeted recovery](evidence/restoration.json) from the verified independent encrypted SSD backup into an empty private object store. Strict Git integrity, graph, metadata, modes and bytes checked before removal. The 532 objects comprise 36 commits, 270 trees and 226 blobs. The manifest covers the other 146 files of the 147-file delivery. All 113 imports and the notice match the projection and NovaOS.
- The previous full 08A recovery covers 128 refs, 1,147 commits, 27,979 objects and ten states, plus five technical refs and thirteen objects handled separately. Rechecked 176 private 08A hashes and 82 private 08B closure entries. Verified the incremental 08B bundle with its prerequisite. This recovery excludes later commits, non-exportable secrets, external targets and reproducible caches. Never restore over personal work.
- The [navigation register](navigation.json) and [index](index.md) preserve 21 versions. Ten have digest references. The other eleven have individual reasons as historical contracts, decisions or reports. Checked 28 relative destinations and one pinned blob, with no fragments. The Drivers schema retains its provider version and an earlier NovaOS context containing its targets. Private Foundation links require access. Use the context link to follow historical relative paths.
- Verify [08A](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/migration/SHA256SUMS) and [08B](https://github.com/NaviStorm/NovaOS/blob/fc3eb91de09812b9c208f09d6d700fc64536802f/components/raccordement/novaauth/SHA256SUMS) at their own revisions, including the earlier guides. The current manifest covers additions and changes after removal except itself. Original records remain intact.

## Differential qualification

The embedded [measurements](evidence/checks.json) and [results](evidence/comparison.json) describe the isolated removal `8f78621d`, tree `9768c14a20c687156da5f05582856c184a2fa189`. The external [tip check](replay.md) avoids a circular digest. It limits subsequent changes to four guides and this directory, verifies hashes from Git and compares inputs again. The closure notification records the final SHA and tree.

| Check | Result at removal |
|---|---|
| Two fresh offline exports | Eight providers and 193 attributed paths. Identical bytes, modes and receipt for the same revision, including the [store without the 113 historical blobs](evidence/omission.json) and without alternates. From 08B to removal the revision and its proofs change in the receipt. Among 8,240 entries compared outside the receipt only its local checksum changes. |
| Assembly and admission | Nine common tests passed. [85 outcomes](evidence/admission.json) match 08B. 67 refusals with diagnostics and no delegation, five overlap unit refusals, one accepted assembly and twelve intercepted calls including `make -j8` and the three Cargo roots. Interception stops before functional execution. |
| [Registry](evidence/abi.txt) | Nine ABI checks and five record checks passed. Private index, 862 paths scanned including 82 Auth Rust files, 48 selectors, 257 functions, 17 domains and 12 FR/EN pairs. |
| Product reuse | [437 paths and their profiles](https://github.com/NaviStorm/NovaOS/blob/fc3eb91de09812b9c208f09d6d700fc64536802f/components/raccordement/novaauth/evidence/comparison.json), including 175 rebuilt in 08B and 262 carried from 08A. Two synthetic pkg01 headers tracked separately. Checked transitive inputs, environment, reference prefix, commands and options against the [private 08A records](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/migration/evidence/pairs.json). The check also matches the 8,209 inputs shared by 08A and the measured 08B commit `63c9a972`. Private logs confirm the physical prefix. All 8,235 entries outside the guides, checksum and proof directory match. This preserves the recorded scope of x86_64 and AArch64 kernels, libraries, storage and pkg01 consumers. No new builds of these products in 08C. |
| Host runs from 08A only | Per historical tree and Darwin ISA, 68 Rust passes for 67 IDs including repeated 5E, three empty suites and one standalone ignored case used as a subprocess. Extractor compile only. For each native ARM64 and Rosetta x86_64 holder, nine ARM64 Python modules yielded 83 passes for 65 IDs per tree. |

## Limits and rollback

The unsigned local checksum assumes one trusted writer and a reviewed revision. Reassess reuse for any different prefix, toolchain or profile. The 18 embedded inputs across 13 private files remain outside the rebuilds. Three off-profile x86_64 SIGTRAPs remain unexplained. Preserve earlier limitations including E0061 in `documentation_catalogue` (tests never ran), compile-only vi memory, probes and `stream_display` outside the ordinary profile, rustfmt 5U, Homebrew libc++ and unreproduced legacy SDK ELFs. No further guest, hardware, performance or security qualification. A8 stays closed, `33bfa7c6` frozen, utilities and R2 suspended.

After MOE approval use an isolated review branch and `git revert` on 08C commits in reverse order, removal last. Check the 113 paths, neighbours, guides and eight locks against 08B. Recreate an 08B assembly with its own receipt. For an earlier baseline follow the separate [08B procedure](https://github.com/NaviStorm/NovaOS/blob/fc3eb91de09812b9c208f09d6d700fc64536802f/components/raccordement/novaauth/README.en.md). Preserve history and local states.
