# NovaShell 06B · NovaOS integration

[Français](README.md) · [Build](../README.en.md) · [Replay and rollback](replay.md) · [Hashes](SHA256SUMS) · [Per-file decisions](evidence/consumers.json)

The assembly imports 40 NovaShell files offline. Both kernels and all compared outputs match. NovaOS retains all 40 historical copies and the unchanged shared notice `components/LICENSE`. Removal and integration into main await review.

## Authority and checks

- [NovaOS baseline](https://github.com/NaviStorm/NovaOS/tree/0a13fe404f891e7ddf6b88e80aa0db30d312ec5e) and [private NovaShell release](https://github.com/NovaOS-Foundation/NovaShell/tree/b9e283e801f67ebc536d7ae235f768375cd03da3). The [sixth lock](../../novashell.lock.json) pins both supplier commits, trees, manifest, modes and hashes. The other five locks are unchanged. Production assembly has no dependency on the frozen 06A tools.
- The [importer](../../novashell_source.py) and [assembler](../../novacoreutils.py) check ancestry, Git objects, disjoint ownership and the existing notice. They install 31 nsh files, eight vi files and one memory test before the Drivers check of the shared test directory. Local provider edits cannot replace locked objects.
- [NovaOS export](../../integrator_source.py). The previous archive operation could consult excluded blobs while handling attributes. Filtering names before requesting blobs avoids those reads. The exporter checks object IDs and preserves Git modes. It checks attributes through a private index and stops on unsupported conversions. All 6,992 retained baseline paths match the previous assembly in bytes and mode, including six executables and 3,230 files containing NUL. The two tracked rules cover binary signatures and QR notice whitespace. The five existing provider records match.
- [Missing-copy proof](evidence/origin-final.json). A disposable repository without alternates lacks all 40 historical blobs. Assembly succeeds with empty stderr. Conversely, missing or corrupt provider objects stop assembly even when the old copies exist. Failed installation leaves no valid receipt.
- [Make](../../../novaOS/Makefile), [registry](../../check_sdk_registry.py) and [network witnesses](readers.py). Publication of the receipt follows destination verification. Checks cover schema, duplicate keys, revision, digest, real paths, spelling, modes, links, private directories and 21 mixed inputs. Two entry points used to resolve links before checking the supplied path. The registry and network witness now reject these aliases before invoking tools. Two permanent tests cover this correction.
- The local digest detects accidental substitution. Trust requires an independently authenticated revision, reliable tools and a private single-writer directory. A hostile writer can replace both files and digest or race subsequent use. Raw Cargo, rustc and old recipes can bypass the checks. Use checked entries or `run --` within the assembly.

## Differential qualification

[Per-product comparison](evidence/comparison.json) · [Checks and timings](evidence/checks.json) · [Network](evidence/network.json) · [Provenance cases](evidence/admission.json)

The five-provider reference reproduces the 8,140 inputs, receipt, tools and 35 cached dependencies of 06A. New builds exercise the changed export and Make recipe. At the same absolute build path all fresh hashes match the 116 reference pairs. Compiler dependency sets match too. Counts include generated code and multiple names for identical outputs.

| Target | Ordinary products including kernel, nsh and vi | nova-cli | Darwin vi_memoire compile only | Matches |
|---|---:|---:|---:|---:|
| AArch64 | 55 | 1 | 1 | 57 |
| x86_64 | 57 | 1 | 1 | 59 |

The two readers of `netctl_command.rs` require separate builds. Four ELF files and four companion SDK libraries match across both architectures. No network traffic was exercised. The 58 targeted cases comprise 13 internal refusals, 39 command refusals before tool invocation, four successes and two positive controls reaching deliberately failing tool stubs. Nine common tests and five export tests passed. The private registry index covers 862 paths including all 40 imports. Nine ABI checks and five registry tests passed with 48 selectors, 257 functions, 17 domains and 12 bilingual sheet pairs. Contracts, permissions, P9 and kernel build logic are unchanged.

The rebuild used `18cbe6530a08a746096eed3d34dbcb39ce42512d`. The first comparison took a receipt count for a path list. The corrected evidence tool reads lists from the locks and checked all retained products. At `154cb7b39a393b66988cd84520d65c7f1323ab09` the assembly delta covers only two path checks, their test and receipt provenance. We repeated the missing-copy proof, the 58 cases, registry and both readers. All other compiled inputs match. [Final verification](verify.py) restricts later changes to the guides and evidence directory.

## Before 06C

- NovaOS retains the common Cargo manifest, lock and 12 nova-cli files used by several binaries. Revisit ownership at final consolidation. NovaSDK owns contracts including `vi_wire` and the network client. NovaKernel owns `build.rs`. NovaCoreUtils owns migrated commands. System assembly preserves relative paths. NovaShell never builds the integrator as a prerequisite.
- The nsh ELF and its historical alias match. The separate vi editor keeps its private dialogue with the shell, which decides whether to save. Both network readers, `client.rs` and `config_app.rs`, stay with the integrator. The latter is included by SDK-owned `tcp_app.rs`. Review these source edges with NovaNet.
- Compiler output covers 32 imports. Seven conditional probes and their `stream_display` support remain outside ordinary qualification. Preserve exact historical contexts for session and admission patches, R2 profiles, T4/T5 clients, private vi instrumentation and Git export recipes. No suspended project resumed.
- The baseline inventory separates measured readers from static leads. It lists 162 recipes or patches for review, 40 with Git hints, and 100 references in 32 documents. Targets and 14 line anchors were checked on identical objects. Digests of 27 documents occur elsewhere in the scanned material. Review provenance even when no hash was found. Keep campaign material at its SHA, including prior manifests covering current guides. Recheck new and dynamic links, index immutable evidence and update current navigation separately before removal.
- [Preservation](evidence/conservation.json). All three encrypted backup set entries on independent storage and 116 private local records were checked again. The 06A restores cover these same objects. The source restore covered 124 refs, 1,131 commits and 27,783 objects. The release restore without alternates passed strict Git verification with 41 commits and 374 objects. Require targeted restoration and a fresh dependency review before removal. All nine secondary trees contain divergent versions. Keep their snapshots and private histories.

## Operations

One migration is active on its dedicated branch. Before publication the local branch count rose from 69 to 70. All ten trees remain, including nine suspended trees. Keep the 50 original GitHub branches and histories pending resumption or review. No new tree. Personal main, staging and local changes are outside the integration. The final publication check supplies the branch SHA and post-cleanup figures.

Available space measured 512.97 GiB initially and 507.35 GiB before delivery, above the 30 GiB reserve. Builds use OS-build. Preserve evidence and check processes before removing only campaign intermediates. Verify prior manifests covering the two updated guides at their own campaign commits. [Previous navigation](https://github.com/NaviStorm/NovaOS/tree/0a13fe404f891e7ddf6b88e80aa0db30d312ec5e/components/raccordement) remains available.

## Limits

`documentation_catalogue` remains a **historical compilation failure, tests not run**. Calls on lines 126, 130 and 134 omit `focused` since `bcc84c7ea1916a2e56d7a6428666500e7f458b2b`. The [four E0061 records](https://github.com/NovaOS-Foundation/NovaShell/blob/b9e283e801f67ebc536d7ae235f768375cd03da3/migration/evidence/catalogue.json) on both Darwin targets apply with unchanged sources, options, package version 0.20.0 and compiler. No additional help qualification. The vi memory test was compiled only.

Hashes depend on build paths. Two old SDK 0.2.0 ELF files remain unreproduced. Experimental profiles, historical 5U formatting, Homebrew libc++ differences and the earlier out-of-profile SIGTRAP remain open. The registry uses Apple Clang. Identical inputs did not warrant new guest, hardware, visual or performance runs. A8 stays closed. The freeze on `33bfa7c6` and the suspended utilities remain in effect. No EXEC_TICKET or NovaAuth R2 development.
