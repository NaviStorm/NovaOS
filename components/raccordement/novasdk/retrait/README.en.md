# NovaSDK 03C — Removing historical copies

[Français](README.md) · [Build guide](../../README.en.md) · [Replay and restore](replay.md) · [SHA-256](SHA256SUMS)

**Candidate for MOE review.** Integrated baseline `ee372d682aa18fe2322f0659c8d142e2ecc3adb9`. Both architectures produced identical bytes. Main and the Foundation repositories remain unchanged. Integration requires a separate decision.

## Scope and recovery

The [decision register](files.json) lists each original path, mode, blob, size, SHA-256, disposition, access and dependency leads. All 123 paths match across the baseline, projection and [pinned SDK delivery](https://github.com/NovaOS-Foundation/NovaSDK/tree/df8e59aafca7ca75aa57413f09644721fd7a99ec). The [recovery receipt](recovery.json) covers every row. The independent SSD was identified, encrypted and plaintext digests checked, the bundle restored into a fresh private repository and verified with full strict fsck. All 123 entries were recovered. The bundle preserves 79 commits and 827 objects. No secrets are published.

- **83 withdrawals** in `5ba7961e35bc32ccdd5a7927404d06fedb825c4e`. Library, headers, ABI definitions and generation, user gateway, shared contracts, clients, linker script and fixtures retain their original relative paths inside the assembly. The prior review and register are in `072e5e82e389e8905693148d46f8bf4c6e6e325e`.
- **40 retained** for the MIT notice, four distribution items and 35 documents, cards, examples or records. Of these, 21 remain byte-identical and 19 documents have navigation-only edits in NovaOS. Both histories preserve the originals. The original 0.2.0 packaging check passed at its own release revision. No reissue.
- The [file delta](checks.json) covers the gates in `380e86b638edbd07afb22a839a0f09092de2e451` and navigation in the rebuilt revision `169ee2d85f0e4df7e3b6c64842a6d4d4045e9cfd`. Report and evidence follow separately. [377 references across 72 documents](links.json) point to the original 03B files. Local Git targets and 82 line ranges were checked. Individual private pages were not probed over HTTP. Use historical manifests and recipes at their own revisions.

## Consumer routes

The existing assembler excludes all 123 paths from the NovaOS export and exclusively creates files from verified SDK objects. This includes the 40 retained paths. For instance, generated registry Markdown regains its original relative links there. The final receipt identifies all four revisions. There is no checkout fallback, implicit download or dependence on live SDK checkout edits. Use a fresh private assembly without concurrent writers. The host, scripts and locks are trusted. The receipt is unsigned.

| Entry | Supported use |
|---|---|
| Make, Cargo, rustc | The five Cargo entries and two rustc models identified in 03B depend on sources-check even in parallel. The independent vi memory harness imports buffer, gap and history. Run direct commands only inside a verified assembly and only if `python3 -B components/novacoreutils.py check` succeeds there. Bare Cargo and rustc do not verify receipts. The raw checkout lacks workspace inputs. |
| Kernel and services | The unchanged builder reads contracts, links services and builds clients at the same relative paths. Dispatch, rights enforcement and security policy stay in NovaOS. Per target Cargo identifies 19 SDK library inputs and 16 kernel inputs with some overlap. These lists do not trace every builder read. |
| Shell, vi, utilities and storage | nova-cli imports vi_wire and shared clients. The 23 identified CoreUtils sources use nova_cli. None of the searched SDK patterns appeared in the imported NovaFS engine. The client and T3 fixtures remain separate from that engine. All three locks, including optional CUT, are unchanged. |
| Registry, API cards and examples | Run the [combined gate](../../../check_sdk_registry.py) in the assembly with full local NovaOS history. An ordinary index would omit withdrawn sources from selector checks. A temporary index reads the receipt revision and overlays all 123 locked entries. The test sees 862 Rust and assembly paths including 55 SDK paths before its usual exclusions. This preserves the historical NovaOS plus SDK scan scope. Other Foundation projections are outside that index. |
| Frozen campaigns | Git exports, instrumented campaigns and recipes expecting tracked copies require their original revision. This includes direct registry calls in input_6d, Ethernet and T5 campaigns. Do not use the current checkout for those historical commands. Start new measurements from the current assembly and report deviations. |

The [consumer inventory](consumers.json) extends [03B](../consumers.json). At the rebuilt revision 132 source or recipe paths have direct candidate references, 58 have indirect leads and 98 have token matches only. Intermediate links can be documentary. Git line hints can include comments. Dynamic paths and external private scripts cannot be established from this scan. All relative inputs remain available. Review history-dependent scripts before reuse. This inventory does not requalify old campaigns.

## Differential qualification

[Per-product comparison and receipts](comparison.json) · [Gates, layouts and timings](checks.json)

| Fixed path and tools | x86_64 | AArch64 |
|---|---:|---:|
| Identical SDK products | 32/32 | 32/32 |
| Identical system products including kernel and catalog | 42/42 | 42/42 |
| Additional workspace library | 1/1 | 1/1 |

Cold offline builds covered the baseline, withdrawal and documented revision to check path, generation and gate changes. All 150 pairs matched byte for byte and matched the individual 03B digests. Observed dependency lists were identical. Previous results apply only within their original scope. No change to build.rs, the 48 selectors, layouts, errors, capabilities, IPC or P9.

Nine assembly tests and external boundary checks passed. Missing repository, object or receipt, incorrect revision, content or mode, forbidden links and occupied destinations were rejected. Compiler probes checked ordering under make -j8. A bare repository without refs and a separate CUT export were exercised. Nine ABI tests, five registry card tests and exact matrix comparison passed, covering a register of 257 functions, 17 domains and 12 bilingual pairs. Three Rust host tests, C11/C++ checks, layouts and ELF examples passed for their respective targets.

**Explained failures.** A timing filename collision after the baseline builds left the initial state and products intact. System Python lacked the tar filter. Use Python 3.12+ for Make. Homebrew Clang++ 23.1.7 fails in libc++ headers during the freestanding C++11 check, including on the unchanged baseline. The qualified registry profile uses Apple Clang 21. Standalone card tests lacked a historical NovaFS Git object. They pass through the combined runner with full history. No assertion was weakened.

**Limits.** Nine SDK products per target were path-sensitive in earlier comparisons. Two historical 0.2.0 ELF files remain unreproduced. Identical products and contracts gave no reason to repeat guest, physical, performance, fault or experimental campaigns. No promotion of T3, OD, CUT or networking profiles. The 33bfa7c6 freeze continues. A8 remains closed.

## Repository state

The baseline is GitHub main. Local main was already 22 commits behind with no divergence and remains untouched. This lot uses one active review branch among 67 local and 48 remote branch refs. All ten worktrees remain in place. Other refs and trees preserve history and suspended work. Observed free space stayed above 30 GiB. The closing measurements cover removal of this lot’s temporary builds after evidence preservation.

## Rollback

Before integration stay at the baseline. To undo the published series identify its reviewed tip and inspect `git log --first-parent --reverse ee372d682aa18fe2322f0659c8d142e2ecc3adb9..<tip>`. On a clean review branch revert only these commits, newest first including the report, with `git revert <sha>` for each. Stop on conflicts. Verify all 123 restored baseline entries, locks, builder and a fresh assembly. Submit for MOE review without rewriting history.
