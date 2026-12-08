# NovaFS v0.9.13 · Controlled removal 02C

[Français](README.md) · [Reproduction and recovery](replay.md) · [Assembly](../../README.en.md) · [Results and hashes](evidence.json)

On 8 December 2026 the [removal commit](https://github.com/NaviStorm/NovaOS/commit/0e6d9732cee4949d39a4d89cb0662e715ead4147) removed only the 544 historical tracked files on `codex/raccordement-novafs`. Integration awaits MOE approval.

## Ownership and consumers

[Removed paths](removed.json) record modes, sizes, Git blobs and SHA-256. The [public snapshot](https://github.com/NaviStorm/NovaOS/tree/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS) and the [locked Foundation projection](https://github.com/NovaOS-Foundation/NovaFS/tree/f38b6404a2b0a7b14dabf732706744b76b408ebc) both resolve on GitHub to tree `0abbc21df1c355a1b0fc1c17198bd59eab0a7587`. This projection predates the migration reports on Foundation main. The [retained inventory](retained.json) names 355 reviewed paths including block and file adapters, interfaces, tests and locks. The removal alone takes the tracked tree from 7,999 to 7,455 paths. The recovery recipe lists the entire remainder.

[Consumers](consumers.json) covers all 221 baseline files plus ten integration additions, with original blobs and line numbers. Across 67 documents, 225 links now resolve to immutable public objects, including five anchors.

| Class | Count | Required context |
|---|---:|---|
| assembly, build, harness | 5 + 5 + 12 | Export both pinned local repositories. Use the verified OS-build assembly for builds and path-dependent consumers. Protect it against concurrent changes. |
| notice, registry | 1 + 1 | The public MPL source offer rejects an unreviewed tree. Check registry evidence in a Git checkout with history. |
| trace | 7 | Diagnostic strings only. |
| revision, external, campaign | 21 + 10 + 22 | Retain recorded revisions, fixture tools and parameters. Scripts querying Git require history. |
| guide, document | 85 + 19 | Updated instructions or preserved historical text. |
| evidence, edition | 31 + 12 | Keep original observations and patches. All nine historical API profile paths resolve at cc4f800. |

The checksummed recipes in nsh-novafs-6f and v025-r05-msi retain their original bytes. Use their recorded revisions. Cryptography audit paths describe the original snapshot. The assembly supplies the engine, Darwin tools, MPL licence and T1–T6 evidence together. Private Foundation objects and a populated Cargo cache remain prerequisites.

## Preservation

An independent SSD restore of the pre-extraction snapshot recovered 175 refs, 1,103 commits including 86 private ones, 27,144 objects, 18 file states and ten indexes. Strict full fsck passed. Rebuilding the 48 projected commits verified the history mapping. Keep the decryption key separately. Later integration commits remain on their branch.

Of 900 symlinks inspected across OS, OS-worktrees, OS-build and Foundation repositories, three still use the preserved ignored Darwin binary. Thirteen directory links from old vi-0164 and io-0165/0166 fixtures still point to the former source directory. No open files were detected there or in the affected fixtures. The scan found no active consumer requiring the literal local path in the ten checkouts and two Foundation repositories. Unknown external scripts remain outside the scan.

Local links are unchanged. The thirteen directory links no longer supply source files in place. Rehydrate isolated copies before historical replay. All sixteen destinations were reconstructed in a disposable layout. No old fixture was executed. Detailed local inventories remain private. All 14,142 ignored files retain their metadata and the root ignore rule protects the cache. The removed files totalled 52,320,612 logical bytes and 53,420,032 allocated bytes. Shared blocks and unrelated activity prevent attributing a physical gain. All 66 local and 47 GitHub branches and ten checkouts remain for ongoing and suspended work. Only this migration was active in scope. NovaFS keeps one local branch, one remote branch and one checkout.

## Differential evidence

- Two cold offline assemblies at the same path, 5216a800 and 0e6d9732. All 88 outputs match byte for byte and match the 02B hashes. Each native target contributes 23 bin files, 17 named ELF files, a kernel and generated Rust catalogue. With four Darwin tools this gives 86 binary products and two generated source files. Build steps alone took 49.131 and 49.113 seconds.
- Seven integration tests passed. Parallel Make checks use sentinels across five goals and nine cases per goal. Actual assembly rejected a missing repository, a wrong repository and an occupied destination without issuing a receipt or overwriting the sentinel.
- Source and ABI generation checks passed. The registry preserves 257 entries, 17 domains, 48 selectors and 12 bilingual card pairs. Only ten evidence fields changed. Kernel, ABI, userspace, libraries and native test trees match. The generated notices differ only on line one on each target. Whole image identity is outside this comparison.
- Six T3/T4 interface tests passed in 28.905 seconds on native Darwin ARM64 and x86_64 under Rosetta. The t5-replay example compiled on both. Two synthetic T4 evidence reader tests passed. All 39 historical T1–T6 checksums matched.
- **Pre-existing documentation failure.** Full manual verification fails identically before and after. Four network editions missing from REVISIONS prevent sorting 130 observations in reference_model.order. Generated manuals, historical editions and data remain unchanged. The scoped registry check succeeds independently.
- No new guest, physical, performance, power-loss or exhaustive transaction campaigns. Reuse earlier results only under their original conditions. PC1, torn anchors, actual power loss, mount refusals and experimental T1–T6 retain the [02B limitations](../README.en.md). P9, cryptography, capabilities and the freeze of 33bfa7c6 remain unchanged. Physical A8 stays closed. NovaSDK migration has not started.
