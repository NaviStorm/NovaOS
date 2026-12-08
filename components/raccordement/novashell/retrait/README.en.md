# NovaShell 06C · Removing the NovaOS copies

[Français](README.md) · [File and recipe decisions](decisions.json) · [Historical index](index.md) · [Replay and rollback](replay.md) · [Manifest](SHA256SUMS)

Branch `codex/raccordement-novashell` removes exactly **40 tracked copies**. Offline assembly supplies the same objects. Integration of 06B and 06C together awaits review.

## Scope and preservation

| Item | Decision |
|---|---|
| 31 files under `components/shell/`, eight under `components/vi/` and `novaOS/tests/vi_memoire.rs` | Only these copies were removed in `2eb9863b8979cb98a51bae9deb0051ea1bb3d0d5`. All 40 met the criteria. |
| [NovaShell lock](../../../novashell.lock.json) | Private delivery `b9e283e801f67ebc536d7ae235f768375cd03da3`, projection `de3276825dab515996b5da8b08866e06de646c7a`. All six locks remain identical. |
| [MIT notice](../../../LICENSE), Cargo.toml, Cargo.lock, twelve nova-cli files | Retained by NovaOS. Revisit shared library ownership at final consolidation. |
| Contracts, vi_wire, kernel and network readers | Existing owners retained. No changes to build.rs, ABI, capabilities, policies or P9. |
| Private and suspended work | All nine secondary trees contain divergent sources. Their revisions, indices, snapshots and patches remain necessary and unchanged. |

[Targeted restore](restoration.json). We checked the independent mount and all three backup hashes before decrypting the release bundle in a separate private location. The offline profile rejected the initial local fetch. Direct `git bundle unbundle` restored the objects without transport. A fresh repository without remotes or alternates passed strict full integrity checks with 41 commits, 374 objects and 73 verified hashes. Both trees, the 40 files and the notice matched in bytes and mode. The full 06A private history restore remains applicable and was not repeated. None of the 900 symlinks examined under OS and OS-worktrees directly targeted the files or their two private directories.

## Consumers and navigation

The [audit](audit.py) distinguishes compiler dependencies, path strings and textual leads. We reviewed the 162 prior leads, including 40 Git hints, and 29 additional leads. Snapshot links locate recipe text. Use each original campaign record to identify its actual revision, inputs and conditions.

- Existing [assembly commands](../../README.en.md) and checks suffice. The common manifest finds nsh and vi. The registry overlays imports in a private index. The provenance test reads its historical witness by explicit SHA. No current consumer requires a tracked copy. Raw Cargo or rustc invocations can skip checks. Use Make or `python3 -B components/novacoreutils.py run -- …` in the verified assembly.
- The system builder links user programs. The editor retains its own ELF and private shell interaction. The SDK owns vi_wire and tcp_app. The client and config_app readers still import the NovaShell network parser.
- Admission and session probes, T4/T5 experiments, private vi instrumentation and historical Git exports retain their original contexts. No patches applied to the new base. No new coverage of raw historical invocations.
- The [current guide](../../../README.md) links to the bilingual index. We preserved all 27 flagged records and five further documents whose hashes were recorded in 06B. Follow their 100 relative links at the [06B revision](https://github.com/NaviStorm/NovaOS/blob/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement/novashell/README.en.md). The reduced checkout lacks the old local targets. All 14 line anchors still identify `reply` on line 197. The index also links to the pinned private NovaShell sources. Prior manifests remain unchanged.
- Four assembled documents take their versions from the SDK lock, including the ABI registry. The [T5 report](https://github.com/NaviStorm/NovaOS/blob/dd8e2dc92211c6c0001adf734458508968c474b0/novaFS/docs/transactions-natives/t5/README.md) adds one reference to the same `vi.rs`. We checked [101 references in 33 documents](evidence/assembled-links.json) using Git objects and paths. Private GitHub access requires permission.

## Differential qualification

[Results and timings](evidence/checks.json) · [Comparison](evidence/comparison.json) · [Individual refusals](evidence/withdrawal.json) · [Provenance](evidence/admission.json) · [Export without historical blobs](evidence/origin.json)

| Check | Result and scope |
|---|---|
| Fresh assemblies | The 06B reference and candidate used the same absolute path in sequence. All six providers match. The disposable NovaOS repository lacks the 40 blobs and has no alternates. Only pinned supplier objects populate those paths. |
| Before tools | All 40 individual omissions stop parallel Make before compilation. Five positive controls reach tool stubs. The 58 provenance cases, nine common tests and five export tests pass. |
| Private index and ABI | 862 paths including all 40 imports, nine ABI checks, 48 selectors, five registry tests, 257 functions, 17 domains and 12 bilingual sheet pairs. Tests preserved the user index. |
| AArch64 | 57 previous comparisons apply plus two network ELF / library pairs. |
| x86_64 | 59 previous comparisons apply plus two network ELF / library pairs. |

**Conditional reuse.** The [116 previous products](https://github.com/NaviStorm/NovaOS/blob/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement/novashell/evidence/comparison.json) and [eight network products](https://github.com/NaviStorm/NovaOS/blob/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement/novashell/evidence/network.json) remain comparable at the qualified path and options. We verified the reference receipt, 8,162 entries, consumed bytes and modes, compiler dependency sets, commands, versions and 35 cached dependencies. Differences cover the guide, the 06C directory and receipt provenance. None of these products required rebuilding. The local digest assumes trusted revisions and a private single-writer directory. It supplies no signature.

**Two corrected test assumptions.** The comparison initially expected historical Git document hashes at four SDK-owned assembly paths. It now verifies each authority separately. The omission test initially expected the Shell diagnostic first. For vi_memoire the earlier Drivers neighbour check already blocks. The test requires that specific mismatch and independently verifies the missing-file refusal from Shell. Both checks passed after correcting the tests. Production checks remain unchanged.

**Limits.** `documentation_catalogue` remains a historical E0061 compilation failure, tests not run. Three calls omit `focused` since `bcc84c7ea1916a2e56d7a6428666500e7f458b2b`. The vi memory test retains compile-only status from 06B. Seven probes and stream_display remain outside ordinary coverage. Path-sensitive hashes, two unreproduced legacy SDK 0.2.0 ELF files, 5U formatting, Homebrew libc++ differences and the earlier out-of-profile SIGTRAP remain open. No new guest, hardware, visual or performance run was warranted. No additional rights. A8 stays closed. The freeze on `33bfa7c6` and suspended projects remain in force.

## Final revision

Records identify the tested revisions before evidence was added. The [final verifier](verify_tip.py) checks subsequent commit scope, the manifest of additions and adaptations, the separate removal, navigation and comparison on the final export. The commit containing the manifest and its tree are reported separately after checking GitHub.

One active migration. All 70 local branches, 51 GitHub branches and ten trees remain, including nine suspended secondary trees. Historical work and suspensions account for these totals. Initial free space measured 509.36 GiB with a 30 GiB reserve. Preserve private evidence and check processes before removing only campaign intermediates. Final measurements accompany the closure notice.
