# API catalogue and version history

**9,257 distinct identifiers**, comprising **8,778 external** and **479 native** IDs, account for **22,379 observations**. An ID follows the same interface across editions and architectures. All 26 original records remain searchable. **233 external IDs** have a reviewed assessment against NovaOS. Other records retain their assessment status. [Français](constitution.fr.md) · [Mapping profiles](rapprochements.csv) · [Lifecycle schema](cycle-schema.toml)

## Coverage

| Publisher and edition | Reconciliation scope | Result |
|---|---|---|
| POSIX.1-2024, Issue 8 | XSH index and XBD headers matched to musl 1.2.5 declarations | 1,227/1,227 names. 1,123 declarations recovered (91.52%). The remaining 104 have a reference and an unknown signature. |
| POSIX.1-2017 | Two public headers with musl 1.2.4 | 180/180 in those two profiles. |
| Linux man-pages 6.10 and 6.12 | Selected manual NAME sections and synopses, with additional raw x86_64 syscall numbers from kernel v6.12 | 18/21 and 135/149. The manual and kernel versions have separate axes. |
| GNU libc 2.39 and 2.40 | Documented POSIX/Linux names joined to ELF versions of libc.so.6 | In both releases, 910/1,159 on AArch64 and 911/1,159 on x86_64. GLIBC_* refers to the version namespace on that ISA. |
| macOS SDK 14.5, 15.2, 26.5, 27.2 | Public declarations from 21 headers within the chosen name corpus followed by actual linkage on each ISA | 347, 347, 349 and 351 functions linked per architecture. All declarations within these denominators linked. The local 15.5 directory lacks SDKSettings.json. |
| Apple DocC | 15 public macOS pages including Metal, audio, video, accessibility and printing | 15 declarations. Framework-wide denominators remain unknown. |
| Win32 windows-sys 0.56.0 and 0.58.0 | Learn function pages and Microsoft link declarations | 13/13 in the earlier Pipes sample and 1,472/2,623 module entries in 13 recent profiles. |
| Microsoft Win32Metadata 71.0.14-preview and 71.0.45-preview | Public WinMD methods matched to 29 Learn folders, including COM methods | 3,682/3,821 in each edition. The later edition includes the separately packaged Direct3D 12 assembly. Its structural inventory covers 325 namespaces, 35,329 public top-level types, 70,689 methods and 243,374 fields. Only the matched slice has individual documentation references. |
| Vulkan-Headers 1.3.290 and 1.3.296 | Explicit core 1.0–1.3 feature requirements, including promoted constants | 451/451, 272/272, 142/142 and 210/210 per edition. Optional extensions require a separate denominator. |
| OpenCL-Docs 3.0.16 | Seven core XML features | 704/704 occurrences. |
| Qt Widgets 6.8 | QWidget summary anchors against detailed declarations | 245/258. The lock identifies the exact 6.8-series page. |
| ONNX 1.16.0 and 1.17.0 | ai.onnx operator index | 193/193 in both editions. The 1.17.0 changelog supplies 542 schema records across opsets 1–22. Experimental Upsample in opset 1 has no documented introduction version. |
| Node.js 20.19.0 and 22.14.0 | Reference headings and official API JSON for fs, net, timers and worker_threads | 240/245 and 247/252 identities within the selected profiles. Three additional dated release notices track the recursive option of fs.rmdir. |
| NovaOS and nova-system 0.2.0 | Native register, Git revisions and official distribution archive | 196 families, 48 syscall selectors, 62 IPC operations and 173 SDK identities. The rustdoc index has 97 direct items per ISA and an additional 76 methods or fields. |

Read percentages per edition and module. Empty scopes and unknown denominators are represented separately. Summing across releases counts an API more than once. macOS and Windows measurements describe the specified editions. Porting a workload to NovaOS requires separate runtime evidence. [Coverage](couverture.csv) · [Named gaps](ecarts.csv) · [WinMD](winmd-couverture.csv) · [WinMD gaps](winmd-ecarts.csv) · [Native SDK](sdk-nova-couverture.csv)

## Versioned lookup

Each row carries supplier, observed edition, module, scope and provenance. The reader adds distinct publication and lifecycle axes. Unknown values appear as JSON `null`. Library releases, ELF version namespaces and OS versions retain their own meanings. If upstream identifies parallel release lines, all of them are preserved. An omission opens a review. An explicitly withdrawn operation remains searchable.

611 IDs have an introduction version, 25 have individually attributed first effective availability, one has stabilization versions, seven have deprecation versions, one has a dated deprecation and two have actual withdrawal versions. No planned withdrawal version is evidenced in this release. Signatures, constraints and documentation digests are available by ID. Digest differences call for review of both references. Reviewed semantic changes carry an event and explanation. [Reviewed events](evenements.json) · [Pinned sources](collecte.lock.json)

- `node.fs.fsPromises` retains stable versions v10.17.0 and v11.14.0 on their respective lines. The recursive option of `fs.rmdir` was deprecated in documentation on 2020-10-15 in 14.14.0, at runtime on 2021-04-20 in 16.0.0, and retired on 2025-10-15 in 25.0.0. The parent function remains a separate identity. The replacement for this operation is `fs.rm`. [Node.js notice](https://nodejs.org/download/release/v22.14.0/docs/api/deprecations.html#dep0147-fsrmdirpath--recursive-true-) · [25.0.0 withdrawal](https://github.com/nodejs/node/blob/v25.1.0/doc/changelogs/CHANGELOG_V25.md)
- `linux.create_module` retains its removal in the stable Linux 2.6 line. `linux.epoll_wait` preserves the manual authors’ more precise 2.5.44 introduction for the development line. An assigned syscall number can remain reserved after the operation is retired. [Primary 6.12 archive](https://www.kernel.org/pub/linux/docs/man-pages/man-pages-6.12.tar.xz)
- The `SPAWN` diff distinguishes the historical contract from `EXEC_TICKET` variant rules. Planned native components such as NovaKeyStore are separately searchable. [Project erratum](https://github.com/NaviStorm/NovaOS/blob/a94b4a6e869122edde227ebdd293aedbcf5dc43f/novaOS/abi/syscalls.toml)

Run these commands at the repository root. Full reproduction uses Python 3.12 or newer. JSON Lines is the common interchange for the future portal and disconnected local documentation.

```sh
catalogue=novaOS/scripts/inventaire_externe
python3 -B "$catalogue/historique.py" editions
python3 -B "$catalogue/historique.py" history node.fs.rmdir.option.recursive
python3 -B "$catalogue/historique.py" list apple-sdk 15.2 --arch aarch64 --available
python3 -B "$catalogue/historique.py" list nova-sdk 0.2.0 --arch x86_64 --status delivered
python3 -B "$catalogue/historique.py" list novaos audit-cc4f800 --status planned
python3 -B "$catalogue/historique.py" platform apple-sdk 27.2 10.11 --id mac.clock_gettime
python3 -B "$catalogue/historique.py" opset 13 --id onnx.Relu
python3 -B "$catalogue/historique.py" diff node 20.19.0 22.14.0 --module fs
```

Exact edition search uses observations from the requested edition. `--available` returns documented declarations within profile, linked or delivered symbols and dispatched operations. Each result identifies the evidence. The `platform` query applies published bounds. Meeting a declared minimum still leaves execution on the requested OS unverified. For Windows, the client or server minimum is identified when the query matches the documented Learn label. An unindexed edition produces an error. Interfaces must show delivered and planned versions separately. Both readers should include ISA and publisher filters, replacement links, timeline and explicit unknowns in both languages. [Reader schema](cycle-schema.toml)

## P0 workloads and release policy

The C, C++ and Rust witnesses use a synthetic file or a local socket pair. All three binaries completed on native Darwin ARM64 and x86_64 under Rosetta. The six successes and four expected refusals refer to these workloads. Eight direct imports were verified for C, six for C++ and two Rust FFI calls. Language library operations are recorded separately. Transitive requirements of rustc, Cargo, LLVM, the linker and a full server workload on NovaOS remain to be measured. [Workloads](temoins) · [Results and hashes](temoins.json)

The catalogue check applies native policy across components. A public notice identifies contract, owner by register, version, date, replacement, FR/EN migration and decision. Source retirement must observe 24 calendar months and the actual promised date. A leap-day announcement reaches the floor on February 28 when its second anniversary year has no February 29. Documented MOA decisions follow the cross-component policy. Run `controle.py --release VERSION` for a candidate. Release 0.30.0 and every subsequent release require a binary qualification dossier. The currently absent 0.30.0 dossier produces the required refusal. [Release gates and reproduction](reproduction.md) · [Notice and release ledger](cycles-natifs.json)

## Next catalogue work

1. **P0.** Recover missing XSH signatures, architecture variants and authority preconditions. Extend the 233 reviewed mappings with tests against the actual server and development workloads selected. Qualify errors, concurrency, lifetime and costs under future adapter mandates.
2. **P1.** Extend per-module documentation matching, WinMD attributes, Khronos extensions, Swift/Objective-C and other Qt modules. Expand accessibility and printing. The present WinMD printing slice documents five XPS methods. Map findings to NovaFS, NovaAuth, NovaKeyStore, NovaGPU, NovaWM and NovaUI.
3. **P2.** Add each edition with rights, immutable inputs, denominator and comparator. Confirm withdrawals at the publisher, retain history and attribute corrections. Maintain paired FR/EN records and build both portal and local manuals from the same data. Server dependencies retain priority for the pre-stable release. [Roadmap](../../reconciliation-v0300/proposition.md)
