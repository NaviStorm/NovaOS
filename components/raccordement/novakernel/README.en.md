# NovaKernel 04B · Proposed integration · 8 December 2026

[Français](README.md) · [Current build](../README.en.md) · [Replay](replay.md) · [Checksums](SHA256SUMS)

**For engineering review.** NovaKernel supplies all 252 kernel inputs. All 118 compared product paths match byte for byte. All 252 historical copies remain intact. No merge into main.

| Reference | Git SHA |
|---|---|
| NovaOS control | `f1b0373a5811287064add8238c3b1483e42e60bd` |
| Measured technical assembly | `fb3a24181d16a8d42cc44886c50edc3f7f4e930b` |
| [NovaKernel delivery](https://github.com/NovaOS-Foundation/NovaKernel/tree/f3efc891e01352b49225941d15b74cb28be73910) | `f3efc891e01352b49225941d15b74cb28be73910` |
| Delivery tree | `db26e1aa7e8ecabe41cf119a62c73ea2fc7b73da` |
| Projection | `67872ae0c6697a20c015f500b5dd838fb9d63550` |
| Projection tree | `ecf99cd50335dad6584640056541587f05f895fa` |

The report commit adds evidence, comparison tools and documentation. The receipt always identifies the revision actually assembled. The [fourth lock](../../novakernel.lock.json) does not pin the integrator itself. The three previous locks, including CUT, are unchanged. Production assembly uses no 04A proof tool. Foundation checkout edits do not affect selection. The local object stores must include the locked objects and connecting ancestry.

## Provenance and checks

The assembler excludes all 252 paths before extracting the NovaOS tar. The [Kernel reader](../../novakernel_source.py) verifies commit and tree objects, ancestry, manifest, inventory, paths, modes and contents. Each output file is created exclusively. Nine notices and attributes are checked in place. NovaSDK supplies the common MIT licence and NovaOS the other eight entries. The common receipt becomes visible after all four components pass. Abandon interrupted destinations. No implicit downloads.

**Both directions tested.** A missing Kernel blob stops assembly even with all historical copies present. Conversely, [a disposable store](origin.json) missing all 252 historical blobs still imports those entries and preserves all 7,116 other technical revision files outside the SDK projection, checked by object and mode. In that deliberately incomplete fixture only, Git reports the missing topologie5i.rs object during archive creation, exits zero and omits the excluded path. The exact diagnostic is retained. The independent full retained-file check rules out a silent omission. No real repository object was removed.

This assumes a reviewed revision, trusted local tools and an exclusive private build directory. The receipt checks imported inputs and provides no host or output signature. Deliberate raw commands outside the documented entry points bypass the gate.

## Consumers and possible future removal

The [matrix](consumers.json) relates each file to equal objects in the base, candidate, projection and delivery. It separates observed dependencies, literal paths and review leads. Six dependency groups cover 132 distinct Kernel paths. Absence from a depfile does not prove a file is unused. The 389 references or entry points in the selected formats include documentation, conditional profiles and historical recipes. Dynamic paths require recipe review.

| Consumer | Access and decision |
|---|---|
| Make, system Cargo, build scripts | Make waits for all four components before parallel compilation. The vi memory and hardware model targets previously lacked that prerequisite. Both now share it. |
| Mixed constructor and services | All 236 kernel paths remain available in the assembly. build.rs, linker, ABI, clients, Ring 3 programs, services and profiles are unchanged. User products feed the kernel without a new cycle. |
| Registry | A temporary index receives SDK and Kernel paths from the locks. Both locks are checked against the declared revision. The scan covers 862 paths including 55 SDK and 239 Kernel paths. Personal index contents are preserved. |
| 5U, 5W and VT-d | The 15 entries keep the separate 5U workspace, lock and tests. The x86_64 kernel and 5W link this library. The 5W build script also checks its root before rustup. Use the checked run command for 5U and direct tools. Keep outputs outside imported source directories. |
| Shared topologie5i.rs | Restore one copy for 5E (entry, phase and passive tests), 5I reader, 5U, 5W (entry, Ethernet and PCI tests) and vtd_collectes. Other A8 preparation readers and profile tests need assembly access or a frozen revision. |
| Git recipes, evidence and archives | A8 comparisons, vtd_collectes replay and the R05 timing tool read historical revisions. Replay each at its original revision with history, including older three-repository SDK recipes. An exported tree alone lacks that history. |

**Future decision only.** Content identity makes all 252 historical copies candidates. None is approved for removal here. Before individual decisions, resolve active direct readers, profile recipes, references and evidence, check applicable recovery and build without the copies. All nine companion entries remain necessary. The [recovery record](qualification.json) reuses the 04A SSD restore of the same commit, strict fsck and 286 checksums. The three encrypted archive digests were checked again. No full restore was repeated. Recover an individual path from the base or delivery into a fresh location and verify mode, blob and SHA-256 against the matrix.

## Results

| Check | AArch64 | x86_64 |
|---|---:|---:|
| Ordinary products including kernel | 55/55 | 57/57 |
| Of those, 03C controls plus workspace library | 42 + 1 | 42 + 1 |
| Public layouts compared | 16 | 16 |
| Compiled Darwin 5I reader | identical | identical |
| 5U libraries | bare target identical | bare and UEFI targets identical |

The standard 5W PE also matches. Nothing was booted. The [comparison](comparison.json) records hashes, inputs and build differences. Counts refer to paths which may alias the same product. The ordinary 04A controls apply because dependency lists, feature declarations, locks, relevant tools and digests match. New same-path pairs isolate source provenance, Make gates and the 5W entry. The libraries and direct reader exercise shared topology. The 64 standalone SDK products retain their earlier scope only.

All [nine assembly tests](unit.txt) pass. The [31 cases](gates.json) include 26 expected refusals and five positive controls. Two compiler sentinels deliberately exit unsuccessfully after recording invocation. Injected Git failures are expected. The [registry](registry.txt) passes nine ABI tests covering conventions and 48 selectors, followed by five documentation checks. Foreign history is rejected. [Layouts](layouts.json) match NovaSDK.

The first 5U control failed with E0463. Homebrew rustc on PATH lacked core for x86_64-unknown-none. Both sides explicitly selected the installed stable compiler. Registry tests retain Apple Clang 21 for the known Homebrew libc++ discrepancy. [Measurements](qualification.json) include available timings. Two historical SDK 0.2.0 ELFs remain unreproduced. Digests remain path-sensitive. The historical 5U rustfmt exception stands. No reformatting or claim that the full script passed.

No QEMU, physical, performance or experimental combination replay was warranted for identical ordinary products without functional changes. No rights extension, P9 change or removal. The 33bfa7c6 freeze and physical A8 closure remain in force.

## Working state

One active integration branch in the existing repository. NovaOS goes from 67 to 68 local branches and, on planned publication, from 48 to 49 GitHub branches. All ten working trees remain, including suspended work. No historical cleanup. NovaKernel keeps main as its only branch. The volume started with 517.50 GiB free. Both comparison directories occupied 1.98 GiB together before the last documentation check. The closing record gives the final free-space measurement.

## Rollback

Before integration, use the base and its three-repository recipe in isolation. After a possible integration, propose reverse commits on a review branch in reverse order, report then integration. Verify the prior locks, rebuild the control and check products. Retain the evidence, branch and Foundation repositories. Never rewrite main.
