# NovaNet 07B · NovaOS integration

[Français](README.md) · [Replay](replay.md) · [Digests](SHA256SUMS) · [Current guide](../README.en.md)

**For engineering review.** This change connects a seventh provider on `codex/raccordement-novanet`. All 71 copies remain in Git. Only [private NovaNet](https://github.com/NovaOS-Foundation/NovaNet/tree/2ec802c3eac30bafda509eaa32a383b2714567de) supplies them to the assembled tree. Withdrawal and integration into main require separate decisions.

## Provenance and build

The [six-provider base](https://github.com/NaviStorm/NovaOS/tree/18148241348f8cff5bb464efe467b39a5eb64349) remains the historical reference. The [lock](../../novanet.lock.json) binds the delivery, tree `b50fde6dbc3b2ba56b02c0bf73bcccf9ba1f10e1`, projection `ca9b8dbff198fa36f43909d765cb23721d60a3f6`, projected tree `66937db89e8987caac97486e5c9c59c7c471bd73`, inventories and 07A manifest. NovaSDK still supplies the single shared MIT notice at `novaOS/LICENSE`. The six previous locks, including the original CUT pin, are unchanged.

| Provider | Commit |
|---|---|
| NovaCoreUtils | `543aeb997dc2edca011e4ed5123c615a3c9eeb27` |
| NovaFS | `f38b6404a2b0a7b14dabf732706744b76b408ebc` |
| NovaSDK | `df8e59aafca7ca75aa57413f09644721fd7a99ec` |
| NovaKernel | `f3efc891e01352b49225941d15b74cb28be73910` |
| NovaDrivers | `e362d17a641f6885f64853c5bf73e39f9bcebe25` |
| NovaShell | `b9e283e801f67ebc536d7ae235f768375cd03da3` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Commit `3920db1c8a2e8c68969da0e18bf721b03829a4c8` extends the [assembler](../../novacoreutils.py), [network checks](../../novanet_source.py), Shell control, [registry](../../check_sdk_registry.py), Make, [recipes](recipes.py) and shared tests. The export excludes the 71 paths at the outset and installs local Git objects after Kernel and before Shell and Drivers. Production never uses a mutable checkout or the fixed 07A simulator as its source. Missing revisions fail. The receipt appears only after installation and validation. Retry failures in a fresh destination.

[Checked composition](evidence/checks.json) of both mixed directories, including phase2b

| Owner | Paths | Check |
|---|---:|---|
| NovaNet | 71 | 41 under user/ethernet and 30 under tests/ethernet_v1, 588,815 bytes with mode 100644 |
| NovaSDK | 11 | Locked clients, witnesses and interfaces |
| NovaDrivers | 1 | adaptateur.rs |
| NovaOS | 45 | Objects and modes at the exported revision, checked again against Git by the registry |

All 128 paths are checked for exact spelling, membership, type, absence of links, Git mode, object and SHA-256. The receipt binds neighbours to owners. The two former Shell integrator inputs client and config_app move to Net. Validation rejects duplicate keys, unexpected fields and overlaps. Local checks recompute file fingerprints before tools run. The unsigned receipt checksum detects accidental changes. A writer controlling sources, checks and receipt can replace them together. Require independent revision verification, a trusted host and a private single-writer directory. Routine local checks do not reread Git on every invocation.

## Differential results

The first real Make call exposed a root comparison retaining the relative parent segment used from novaOS. The [compiled fix](https://github.com/NaviStorm/NovaOS/commit/56cc1a5f4c15550b52aa7d042703c7827fd6c498) normalizes the entry and checks physical resolution. The relative control passes and the symlink alias fails. We also corrected two harness mistakes before acceptance, the private fixture argument syntax and the expected diagnostic when spelling fails before overlap detection. Rejection remains mandatory.

[Itemized comparison](evidence/comparison.json). All 8,180 reference input entries including modes match 07A. In the 8,183-entry compiled export only integration inputs and the receipt checksum differ. The receipt itself is compared separately. Build outputs are excluded from those counts. The build prefix, application sources, configurations, options, Apple Clang and Rust tools match. Cargo cache archives are checked by digest. The Git inspection version can differ from the 07A record. Object and installed input identity was checked.

| Profile comparison | AArch64 | x86_64 | 07B treatment |
|---|---:|---:|---|
| auto-shell | 49 | 51 | Rebuilt, identical |
| PCI vtd-natif-q35 | — | 49 | Rebuilt, identical |
| SDK and client/config_app ELF | 4 | 4 | Rebuilt, identical, dependency records checked |
| Ordinary including CLI library | 56 | 58 | Rebuilt, identical |
| vi_memoire | 1 | 1 | Prior compile-only evidence |
| Darwin products | 13 | 11 | Prior 07A pairs |

The **271 fresh comparisons** count outputs per profile, including kernels, libraries, objects and data. Products can overlap between sets. The first 149 cover the system part of the 173 prior pairs. The other 24 are Darwin pairs. Of 116 ordinary references, 114 were rebuilt and two vi witnesses retained on evidence. The eight SDK/Shell results are counted separately. Kernel dependency records identify 7, 7 and 9 network paths for arm, q35 and pci respectively.

The 1,764-byte binary corpus, host test inputs, configuration, tools and build dependencies match the [private 07A record](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/migration/evidence/comparison.json). The **328 historical passes** were 82 on each of two trees and two Darwin ISAs, native ARM and x86 under Rosetta. No new host suite executions are claimed. The [net-host check](evidence/host.json) ran the corpus assertion for both ISAs. It intercepted and compared the 14 compile and launch commands per ISA without executing them. Local socket and restricted ARM libslirp results retain their original scope.

- [Provenance](evidence/origin.json). Assembly succeeded without the 71 historical blobs, alternates, remote or source checkout. Its receipt digest matched the ordinary export at the compiled revision.
- [Admission](evidence/admission.json). 58 end-to-end refusals without compiler dispatch, four unit overlap refusals, twelve positive sentinel dispatches and one successful import with altered checkout bytes. Cases cover missing and forged objects, commits, trees, projection, occupied destination, receipts, links, case, modes, corpus, nested neighbour, notice and parser. Actual Make entries include `-j8`. A positive sentinel proves dispatch only.
- [Checks](evidence/checks.json). Nine shared tests. The private Git index covers 862 paths including 55 NovaNet Rust paths. Nine ABI tests including C/C++ headers, 48 selectors, 257 functions, 17 domains, twelve bilingual pairs and five catalogue tests. Contracts, permissions, P9 and kernel builder remain unchanged.
- [Tip verification](verify_tip.py). Repeat refusals, private export and registry at the exact tip. Compare installed inputs and receipts to the compiled revision. Only guides, evidence tools, supporting records and provenance identifiers may differ. The external closure record carries the final SHA, tree and manifest digest to avoid self-reference.

## Planning 07C

The [matrix](evidence/consumers.json) gives each blob, mode, size, digest, measured and possible readers, references and conditional decision. Link indices are zero-based. Fourteen recipe selections, including dynamically constructed roles, supplement the 247 leads from 07A. Python, Rust, C and C++ source statements are separate from observed dependencies. The 117 recipe leads include 37 Git hints. A textual hit, possible transitive dependency or conditional declaration does not prove execution.

- Build inside the verified export. Make guards the profiles, kernels and host suites. The Shell witness checks the readers. Use Python with `components/novacoreutils.py run --` there for compatible direct commands. Raw Cargo/rustc and old Git exports bypass this guarantee. Instrumented campaigns require their original commits and profiles.
- SDK tcp_app reads config_app, which reads NovaShell netctl_command and SDK interfaces. The Net client reads echo. Privileged modules stay in Kernel. Under cfg(test), lib.rs includes NovaOS retrait_dma, which reads the Kernel mechanism. The TCP peer uses cycle_vie.pages_retenues. The eleven specialist peers and replay helpers retain their harness dependencies. pair_auto and config_console stay with the integrator. Preserve vecteurs.bin, its generator and client headers. No new repository build cycle.
- Eight of 33 architecture pages come from SDK in the export, 25 from NovaOS. Both versions are checked independently. The scan found 94 links in 18 base documents and 60 links in five assembly-specific versions. All 154 local destinations exist and 92 line ranges are in bounds. No external availability claim. Preserve at least the 19 flagged versions, including 17 cited by digest. Check the role of the other four before editing. Index evidence at the campaign revision. Current navigation can point to the private delivery or the appropriate NovaOS context. Earlier manifests stay intact, including the [06B guide record](https://github.com/NaviStorm/NovaOS/tree/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement).
- No deletion here. All 71 candidates need a new decision, targeted restoration and renewed checks of consumers, dynamic paths, links and Git recipes. [Nine secondary trees](evidence/suspended.json) retain their own revisions. Four contain fifteen candidate paths each, with different versions of client.rs and service.rs. No necessary dependency on the active checkout was identified in the reviewed paths. Recheck ignored files and external uses before withdrawal.

## Preservation, rollback and limits

[Preservation](evidence/conservation.json). All three independent ciphertexts were reread by digest. The 07A restores still apply to the same objects, including the full delivery and 72 entries with the notice. No new full restore. Before withdrawal, restore the bundle privately without alternates, verify strict Git integrity, delivery, tree, manifest and modes against the lock, then check local recovery state. Private archives remain unpublished.

For six providers, use the immutable base in isolation with its guide and a fresh export. Before integration main needs no reversal. After any future integration submit inverses of only the reviewed 07B commits in reverse order, then recheck inputs and registry. Preserve history and backups.

Digests depend on build paths. Earlier limits include the off-profile Homebrew libc++ mismatch, two unreproduced SDK 0.2.0 ELF files, historical 5U formatting and an unexplained off-profile SIGTRAP. documentation_catalogue still fails compilation with E0061 and its tests did not run. Seven probes and stream_display remain outside ordinary qualification. No new guest, hardware, visual or performance runs. Experimental profiles retain their status. A8 stays closed, R2 and utilities suspended, and 33bfa7c6 frozen.
