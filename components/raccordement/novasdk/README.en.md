# Lot 03B · NovaSDK integration

[Français](README.md) · [Build](../README.en.md) · [Replay](replay.md) · [Lock](../../novasdk.lock.json) · [Comparison](comparison.json) · [Checks](checks.json) · [Consumers](consumers.json) · [SHA-256](SHA256SUMS)

**Qualified for MOE review.** All historical inputs remain. Integration and subsequent removal require separate decisions.

## Provenance

NovaOS starts at `ba398f73d57c37738fabfc0e0f1fae6bbee55532`. Assembly requires a local [NovaSDK repository](https://github.com/NovaOS-Foundation/NovaSDK/tree/df8e59aafca7ca75aa57413f09644721fd7a99ec). The lock pins the delivery, historical projection, both trees, 123 paths, Git modes, objects, sizes, SHA-256 digests and the CoreUtils and NovaFS lock digests. CUT remains an optional laboratory import. Licences are unchanged.

All 123 historical copies remain unchanged in Git. NovaOS export excludes every one before materialization. The assembler checks both SDK trees and creates each destination exclusively from its locked blob. Any surviving copy there would fail creation. This includes projected fixtures and documents without adding them to the kernel. No moving branch, download, standalone builder invocation or build cycle.

The final receipt in `components/.novacoreutils.json` includes the SDK lock identity. Once assembled, the verified tree is self-contained with respect to the SDK checkout. Builds recheck the receipt and files. Trust the reviewed tools and lock and keep concurrent writers out of the private directory. The receipt is unsigned.

## Ownership and future removal

- The SDK supplies the library, user gate, headers, wire definitions and generators. Kernel and services retain dispatch, permissions, capability enforcement, validation and lifecycle. Kernel build.rs is unchanged.
- The builder, registries and dispatch links, storage clients, services, drivers, shell and examples consume the same relative paths inside the assembly. The 23 matched CoreUtils sources reference nova_cli. Its manifest depends on nova-system. The imported NovaFS engine had no matches for the tested SDK tokens. T3 and the adapter remain separate from P9.
- The [file register](consumers.json) lists 26 library, generator or licence inputs, 35 shared contracts or client inputs, 23 fixtures and 39 dated documents or evidence files. Review each code copy and fixture before removal. Preserve contract availability, notices and original evidence. Repair links before retiring any document.
- Static analysis flags 129 source or recipe files with direct paths, 59 indirect and 95 by token alone. Distances can include document links. This screen can overcount and miss computed paths. Cargo dependency files identify 19 SDK inputs for the library and 16 for the kernel per target, with overlap. They do not trace every builder read.
- The seven consuming Make entry points enforce checks. Raw Cargo, historical scripts run directly in OS and documentation links can still use local copies. Only builds inside the verified export qualify. For direct calls run `python3 -B components/novacoreutils.py check` there and proceed only on success. Never substitute OS after failure. Resolve these paths and dynamic references before removal.

## Differential qualification

Commit `0458fe51d44c8f79e27258734f15b7eaeacfa0a4` implements the import and initial checks. Review found two direct rustc models that could still read historical ABI copies. Commit `69de8e7b06228b54399cc9ca245ff9d0a3ca9b75` also gates mount and instance models and ABI generation. Permanent tests use compiler sentinels under make -j8.

| Same-path comparison | x86_64 | AArch64 |
|---|---:|---:|
| Identical SDK products | 32/32 | 32/32 |
| Identical system products including catalog | 42/42 | 42/42 |
| Additional identical workspace Rust library | 1/1 | 1/1 |
| C11/C++20 size and alignment | 16/16 | 16/16 |
| Layouts also checked in Rust | 6/6 | 6/6 |

Two cold builds at one path isolate provenance changes across Rust, C, C++, linker scripts and the builder. All 84 system hashes also match 02C. Fresh assembly of the second revision changed only the receipt, test and Make prerequisites outside both kernel build plans. Those commands were identical, so the binary comparison remains applicable.

On Darwin ARM64 all nine registry tests, three host Rust tests and nine assembly tests passed. The 48 selectors, 14 statuses, calling conventions, IPC frames and capabilities are unchanged. The first fixture missed dispatch paths then treated a generated name as a source file. It now supplies the existing inputs needed by the real generator. Four registry tests initially lacked Git history in the export. All nine passed with original Git objects and a temporary index.

A bare test store lacking a required blob failed assembly without a receipt despite the historical copy. Restoring only that object succeeded without any SDK branch. Other checks cover missing arguments and repositories, revision, tree, digest, mode, links, contents, unexpected crate input, receipt and occupied destination. Optional CUT import was verified without resuming development.

## Limits and rollback

The 18 differences against the lot 03 build location match the known path-sensitive set exactly. No unexplained same-path difference remains. The [standalone report](https://github.com/NovaOS-Foundation/NovaSDK/blob/df8e59aafca7ca75aa57413f09644721fd7a99ec/migration/README.en.md) records two unreproduced legacy 0.2.0 ELF files. No reissue. Prior runtime evidence applies only within its original conditions. No promotion of T3, network profiles, OD or CUT. No guest, hardware, storage or performance campaign was needed given identical affected products and contracts. The freeze on 33bfa7c6 remains. Physical A8 is closed.

Before integration continue with the base and its two-Foundation-repository recipe. After any future integration create a review branch from the validated tip. Identify the series with `git log --first-parent --oneline` and use `git revert <sha>` once per commit, newest first including documentation. Resolve later conflicts explicitly. Rebuild in a fresh directory using the restored recipe, compare against the same-path baseline and submit rollback for approval. Retain both histories.
