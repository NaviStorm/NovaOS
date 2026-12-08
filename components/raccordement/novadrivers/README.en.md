# NovaOS v0.25.0 · NovaDrivers integration 05B

[Français](README.md) · [Build](../README.en.md) · [Replay](replay.md) · [Manifest](SHA256SUMS)

**Candidate for MOE review.** A fresh assembly works with all 165 historical blobs absent. Both kernels match their controls. All historical copies remain in NovaOS. Withdrawal and integration each require a separate decision. No hardware gained qualification.

| Référence / Reference | SHA Git |
|---|---|
| NovaOS 04C | `53b4f40a147224782073e83781da569dac354ca0` |
| 05B mesuré / tested | `e2935deb7b8628983da5f97514979d0285cec0e8` |
| [NovaDrivers 05A](https://github.com/NovaOS-Foundation/NovaDrivers/tree/e362d17a641f6885f64853c5bf73e39f9bcebe25/migration) | `e362d17a641f6885f64853c5bf73e39f9bcebe25` |
| Arbre / Tree | `ebb480e87735611de257ebf0da54a7d14d546c84` |
| Projection | `bc05043d405fddbaa903f1c9953d6d6a72fa7082` |
| Arbre projeté / Projected tree | `bb50ec15ba53067a05f7385baff3d85a7a775966` |
| NovaKernel | `f3efc891e01352b49225941d15b74cb28be73910` |
| NovaSDK | `df8e59aafca7ca75aa57413f09644721fd7a99ec` |
| NovaFS | `f38b6404a2b0a7b14dabf732706744b76b408ebc` |
| NovaCoreUtils | `543aeb997dc2edca011e4ed5123c615a3c9eeb27` |
| CUT, laboratoire / lab | `d6f459e64b48bb3dfc6ef068b39308d23c481cfc` |

## Source authority

The [fifth lock](../../novadrivers.lock.json) records paths, roles, sizes, modes, object IDs and SHA-256 digests. The other four locks are unchanged. The [assembler](../../novacoreutils.py) excludes historical copies before exporting NovaOS. It reads local Git objects from the pinned delivery and its ancestor projection, checks their trees, the entire delivered novaOS subtree, inventory and manifest digest. No network, moving branch or Foundation checkout fallback is involved. Production assembly has no dependency on the frozen 05A proof tool.

[Shared object checks](../../projection_source.py) serve Kernel and Drivers. [Drivers](../../novadrivers_source.py) enforces the novaOS prefix, disjoint from NovaFS and utilities, and rejects SDK and Kernel path conflicts. It checks the SDK-supplied MIT notice in place. Dedicated directories admit only declared entries and three named original NovaOS reports. In mixed directories the receipt also binds immediate sibling names and types along imported paths. Ownership of those neighbours stays unchanged. Keep outputs and caches outside those directories.

The [measured receipt](receipt.json) identifies the actual integrator and providers. Publication follows installation and verification. Schema, duplicate keys and the [local checksum](receipt.sha256) detect accidental substitution. The checksum provides no authentication against a writer who can replace inputs, tools and receipts. Use a private single-writer tree, trusted tools and separate output directories. Parallel Make waits for checks. Route direct commands through `run` in the assembled tree. Raw Cargo and rustc bypass this entry check.

## Results on 8 December 2026

[Product comparison](comparison.json) · [Direct builds](direct.json) · [Checks and timings](checks.json) · [Registry](registry.txt)

| Products | AArch64 | x86_64 |
|---|---:|---:|
| Ordinary, including kernels, rebuilt on both sides | 55 | 57 |
| Witnesses rebuilt on both sides | 3 | 12 |
| Default 4D actors rebuilt on both sides | 2 | 2 |
| Libraries and models rebuilt against 05A hashes | 8 | 8 |
| Host binaries covered by 05A only | 16 | 16 |

All **131 pairs** match byte for byte with constant paths and tools. **16** direct rebuilds match 05A digests. The other **32** use previous evidence. Beyond those 179 paths the standard 5W PE and dependencies match. Compiling just the E2400 payload with the historical prefix matches its package ELF. No shipped package or historical signature changed. The 4D actors used temporary public fixtures.

The comparison reconstructs the 8,094 reference inputs and accounts for ten differences in the 8,098 technical inputs, including the receipt checksum. The builder, configurations and compiled dependencies match. We checked 200 entries in the 05A manifest, 70 Cargo archives, Rust and Cargo 1.99.1, 112 recorded external inputs and build dependencies. These checks support reuse of the 05A host results, including 152 passing tests per architecture per tree on native Darwin ARM64 and x86_64 via Rosetta, with one ignored per set. Those executions are historical.

The private-index registry scans 862 paths including 55 SDK, 239 Kernel and 107 Drivers paths. Nine ABI checks passed including C/C++ headers, with 48 selectors, 257 functions and five record tests. Nine common assembly tests passed. [48 targeted cases](gates.json) include seven positive controls and 41 refusals. Tool sentinels verify rejection before compilation for tested negative entry points including parallel Make, registry, 5W, catalogue, manager, 4D, model and package. Internal conflicts and object checks are also exercised directly.

The [missing-copy proof](origin.json) uses an isolated store genuinely missing all 165 historical blobs. Git reports a missing object while inspecting this deliberately incomplete fixture. The script checks the diagnostic, successful export, all 165 imports and 6,990 other paths. Conversely, missing or corrupt Foundation objects block assembly even with all historical NovaOS copies available.

**Corrected failures.** In `72bacf47` the spelling check expected top-level directories without visiting their parents. Two positive runs failed before receipt publication. `e2935deb` also visits the ancestors and leaves unrelated top-level build outputs unconstrained. Permanent tests cover canonical names and case changes. The first inventory queried a Git subtree and missed the licence. The final scan starts at the repository root. The report commit adds documentation and evidence only. [Check the tip](verify_tip.py) on a fresh export before building.

## Preparing 05C

The [matrix](consumers.json) records each path, mode, digests, restoration revision, direct readers, transitive leads, dependency observations, mentions and links. Text hits, possible inclusions and measured dependencies are separate. 124 files have 05A observations. Missing observations cannot justify deletion. The 62 recipe entries include 28 with Git leads. Static inspection cannot resolve all computed paths.

- Eight Kernel reads of seven shared files keep their relative paths. The matrix records builder selections including the second NVMe name. Privileged mechanisms and `build.rs` stay with Kernel. Public ABI contracts stay with SDK.
- Outside UEFI the catalogue uses laboratory identity and NovaFS. Manager tests read the system lifecycle document. E2400 uses ethernet_v1. Models also read Kernel. Backend, channel, network services, block storage, session and layout retain their providers. The integrator materializes all sources before compilation. No provider pins the new NovaOS revision in return.
- Review 131 sources or recipes individually, six documents with relative references, 26 vectors or package items and two attributes files. Keep signed material and evidence until provenance, restoration and readers are resolved. The three library `qualification*.txt` reports **are outside the projection** and remain in NovaOS with eight recorded links. The matrix resolves 197 relative destinations at the base, 128 incoming and 69 outgoing. This does not certify anchors or all external URLs. Plan immutable links or a historical index before removal. Frozen recipes remain tied to their revisions.
- The independent 05A restoration applies to the identical objects. We rechecked the medium and three encrypted files. The earlier restoration covered 122 refs, 1,122 commits including 86 private ones, and 27,652 objects. The standalone delivery restoration checked 57 commits, 656 objects, the manifest and strict full fsck without alternates. No new global restore. Recheck local state, suspended readers and evidence before any removal.

## Limits and rollback

Absolute prefixes affect some digests. Existing limitations include the initial out-of-profile 05A SIGTRAP with unknown internal cause, two unreproduced legacy SDK 0.2.0 ELFs, Homebrew libc++, 5U rustfmt and experimental profiles. No performance, recovery, full 4F, QEMU or physical campaign rerun. No ABI, capability, P9, hardware privilege or security policy change. A8 stays closed. The `33bfa7c6` freeze and suspended ports remain in effect.

Before integration keep using 04C with four providers in a fresh tree. After any future integration submit inverse commits in reverse order on a review branch. Preserve history. Recreate the assembly, verify the four locks and compare against 04C. Keep historical evidence at its SHA. Rollback requires no removal from NovaDrivers.

## Review state

The [nine common tests](unit.txt) deliberately exercise missing Git objects. [Checks](checks.json) give seconds per command including initial attempts. Some commands overlap. Fresh receipts change with the NovaOS revision. Check earlier manifests such as [04C at its revision](https://github.com/NaviStorm/NovaOS/tree/53b4f40a147224782073e83781da569dac354ca0/components/raccordement/novakernel/retrait) in their original trees.

One working branch was added, `codex/raccordement-novadrivers`. Local branches increased from 68 to 69. Publication is expected to take GitHub from 49 to 50. All ten existing worktrees remain. The active migration does not justify removing historical or suspended refs. The closing record gives the published tip and final space after cleanup. Initial free space was 515.60 GiB and the 30 GiB reserve was maintained.
