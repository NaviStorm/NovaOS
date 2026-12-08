# NovaFS v0.9.13 · Lot 02B · Proposed integration

> Historical 02B report. See [02C](retrait/README.en.md) for removal and current instructions.

[Français](README.md) · [Build guide](../README.md) · [Evidence](evidence.json) · [Reproduction](reproduce.md) · [Lock](../../novafs.lock.json)

## Decision requested

Review extraction and integration. Source retirement and merge each await explicit approval. The monorepo retains its 544 historical files. This branch excludes them from assembly and imports only locked NovaFS objects. Engine, format, kernel and ABI remain unchanged.

| Input | Immutable identity |
|---|---|
| Baseline | [NovaOS](https://github.com/NaviStorm/NovaOS/tree/84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76) at `84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76` |
| Tested integration | [Commit](https://github.com/NaviStorm/NovaOS/commit/b317cc3fadf768331465f84b6ed5a88c68d6fd43) at `b317cc3fadf768331465f84b6ed5a88c68d6fd43` |
| Imported engine | [Pure projection](https://github.com/NovaOS-Foundation/NovaFS/tree/f38b6404a2b0a7b14dabf732706744b76b408ebc) at `f38b6404a2b0a7b14dabf732706744b76b408ebc` |
| Extraction report | [Private Foundation evidence](https://github.com/NovaOS-Foundation/NovaFS/tree/cf61fb9505aaade42fa63c2dd4849d6f968e25bb/migration) at `cf61fb9505aaade42fa63c2dd4849d6f968e25bb` |
| Common tree | `0abbc21df1c355a1b0fc1c17198bd59eab0a7587` |

The lock selects the pure tree. Two later Foundation commits add only migration material.

## Preservation

A fresh independent restore used the three verified encrypted SSD inputs with a separately held key. Strict Git checks passed without borrowed source objects. The 175 recorded entries cover 1,103 commits and 27,144 objects including 86 commits outside the audited GitHub references. Index data for ten trees and 18 local file states were checked in the archives. Ignored build caches remain outside the source backup. Counts describe the pre-extraction snapshot. Private names, backup digests and recovery instructions remain in the private register.

Reprojection from restored objects reproduced all 48 commits byte for byte and the [complete mapping](https://github.com/NovaOS-Foundation/NovaFS/blob/cf61fb9505aaade42fa63c2dd4849d6f968e25bb/migration/history.json). Author and committer fields, dates, offsets and messages match. Of 615 inputs, 13 predate relevant content, 554 repeat an earlier projected state and 48 emit commits. Unprojected histories remain in the original repository. No private branch publication.

The [inventory](https://github.com/NovaOS-Foundation/NovaFS/blob/cf61fb9505aaade42fa63c2dd4849d6f968e25bb/migration/inventory.json) checks modes, blobs, sizes and SHA-256. All 39 historical T1–T6 digests passed again. Recovery and reconstruction took 28.441 s. The separate key remains essential.

## Assembly boundary

- Only pinned local Git objects enter the export. Bare repositories work. Replacement objects and transports are disabled. Local edits stay in place. The selected OS revision must contain the reviewed scripts and locks.
- The lock records project URL, commit, tree, file count and SHA-256 over compact sorted JSON triples of path, Git mode and file digest. This includes hidden configuration, executables and Cargo.lock. Missing, changed, extra or linked inputs fail. Only the real output directory novaFS/target is exempt after assembly. Keep it private and fresh.
- The final receipt in components/.novacoreutils.json records both dependencies and the OS revision. It assumes trusted scripts, build host, cache and exclusive access throughout the build. It supplies no signature or protection against concurrent writers.
- Existing relative paths still serve the kernel builder, file service, block relay, identity manifest and lab. The external Makefile enforces offline Cargo. The CLI image and threads paths previously lacked the source prerequisite. They now share the check with the other three entry points. Run `make -C novaOS sources-check` before direct scripts or Cargo. Build only from the isolated export during review.

## Differential results

- Seven tests passed. Five parallel Make entry points across nine conditions gave 45 checks using toolchain sentinels. Refusals preceded Cargo. Checks include content, modes, links, revisions, tree, digest, receipt and outputs. Real assembly rejected an occupied destination, missing repository and wrong repository even with historical files available.
- Two successive clean builds at one path matched byte for byte across 42 products per native ISA including kernel, catalogue, ELFs and payloads, plus four Darwin programs. Total 88 pairs.
- At the new path, the baseline already differed from lot 01B in ten AArch64 and thirteen x86_64 digests. Building at the original path with optional CUT inputs reproduced all 84 historical native hashes. Reuse applies only to matching inputs and conditions.
- Three cross-repository tests per Darwin ISA covered revoked rights, quarantine after uncertain publication and retained proof replay. Six passed on native ARM64 and translated x86_64. The t5-replay example compiled on both, without execution.
- ABI generator checks passed. All 48 selectors, ABI, kernel, builder and service trees remain identical. No change to capabilities, cryptography or delegation.

**Profile collision detected.** Running experimental transaction tests in the ordinary Darwin target replaced the current CLI. Cargo fingerprints and hashes identified the experimental builds on both ISAs. Rebuilding defaults restored both expected programs. The [permanent recipe](interfaces.py) now separates test and replay outputs and checks all four ordinary programs before and after. The isolated repeat passed.

[Extraction evidence](https://github.com/NovaOS-Foundation/NovaFS/blob/cf61fb9505aaade42fa63c2dd4849d6f968e25bb/migration/README.en.md) covers 14 tests, four P9-512/P9-4096 exchanges and library and service comparisons. Prior evidence retains its original scope. No new QEMU, hardware, power, performance or exhaustive campaign. Unused-code warnings remain. T1–T6 remain experimental. Preserve mount refusals, torn-anchor freshness uncertainty, saturation limits, separate PC1 and unresolved physical power loss. Generic VFS, CUT and OD gain no production status. The shared freeze and physical A8 closure remain in force.

## Timings and evidence

Timed staging and four builds totalled 52.688 s before and 51.423 s after. The historical path check took 36.863 s. Isolated interface checks took 26.999 s. These cache-dependent times do not measure guest performance.

In [evidence.json](evidence.json), `comparison.targets` lists individual digests and differences from lot 01B. `profile_collision` preserves the counterexample and ordinary profile recovery. `recovery` pins the reconstructed or verified inventories. Comparison tools and reports added after the tested commit are outside all compiled targets.

## Conditional retirement and rollback

1. Keep the entire historical subtree pending review. The [reference index](references.json) lists literal baseline mentions outside it, including historical documentation. Review computed paths, external scripts and private consumers separately.
2. After approval, recheck tips, tree and local files including ignored entries. Resolve documentation links, historic recipes, locks, service and identity consumers and NovaCoreUtils preparation. Preserve immutable evidence links. Stop removal on divergence or unique evidence.
3. Isolate any approved retirement in a subsequent commit. Rebuild without the historical copy, repeat refusals, interfaces and 88 comparisons. Submit merge separately. Kernel builder changes require specific approval.
4. Immediate rollback uses the unchanged baseline with its NovaCoreUtils lock. Following any future integration, revert the series in reverse order on a review branch, verify the restored tree and products, then submit. Preserve all history.
