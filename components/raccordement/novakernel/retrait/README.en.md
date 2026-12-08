# NovaKernel 04C · Historical copy removal

[Français](README.md) · [5I / 5U / 5W](commands.md) · [Index](historique.md) · [SHA-256](SHA256SUMS)

NovaKernel supplies the kernel, 5U and the shared topology source. Nine notice and attribute files remain available. Historical evidence is linked at immutable revisions.

## Proposed decision

Review 04B and 04C together on `codex/raccordement-novakernel`. GitHub main stays at `f1b0373a5811287064add8238c3b1483e42e60bd`. No new hardware rights. A8 remains closed. The `33bfa7c6` freeze and suspended ports remain in effect.

| Step | Commit |
|---|---|
| Accepted 04B control | `05f1e7351da45de46abeb91574fc68f985ae815c` |
| Provenance checks | `88c2a00facecb3545f449d084472f276852a15f3` |
| Removal only | `9e5b79dfb6d4f3fbad6b3f7771faf085f607b753` |
| Navigation and compiled candidate | `6d8cd83f5317b04e6680f3cddabcf989c78ad764` |

The [NovaKernel release](https://github.com/NovaOS-Foundation/NovaKernel/tree/f3efc891e01352b49225941d15b74cb28be73910) remains pinned. The last commit adds the report and evidence tools. [Replay](replay.md) separates the compiled pair from the final assembly input check.

## Removal and recovery

The [decision matrix](files.json) lists 236 files in `novaOS/kernel/`, 15 in `novaOS/boot/diagnostic-5u/` and `novaOS/boot/diagnostic-5e/topologie5i.rs`. All 252 copies were removed on the review branch. Mode, blob, length and SHA-256 match across 04B, projection, delivery, restored bundle and assembly. The mixed system builder `kernel/build.rs` returns byte-for-byte. Nine notices and attributes stay in place, including the MIT license supplied by NovaSDK in the assembly. All four locks are unchanged.

Before removal, the independent SSD was identified and all three encrypted hashes checked. A [targeted restore](recovery.json) used only the delivery bundle in a fresh directory. Bundle verification, full strict fsck, 215 commits and 286 checksums passed. No global backup or overwrite.

All nine secondary trees have their own kernel paths. No inbound dependency on the removed paths was found among 900 links. The 769 local literal matches concerned 765 generated catalogs and four historical build scripts. No active dependency on the original location was identified within the scanned project roots and file types. Unknown external scripts remain outside this check. No open handles were observed on removed paths. The lsof warning concerned a separate SMB mount.

## Consumers and historical evidence

- The [checked commands](commands.md) restore workspace paths, contracts and shared topology. Parallel Make waits for all four components. Both 5E scripts check their assembly before rustup. Use `run` for the 5I reader and 5U library. The 5W builder also validates its own root. The matrix classifies 389 leads. Six dependency groups establish 132 distinct Kernel paths. Static edges and conditional profiles alone do not establish execution.
- Keep recipes requiring historical Git or instrumentation at their recorded revision, including the two-era VT-d comparison. No suspended profile resumed. See [dependencies and replay](replay.md).
- [Navigation](links.json) was checked against Git objects. The 284 links in 73 current documents now use the Kernel release or historical 5U recipe. The 78 validation records and 45 further documents covered by digests remain intact. Use the [04B index](historique.md) for their 433 relative links. All 92 line anchors were checked for bounds. All 717 identified links have verified destinations. Individual HTTP requests were unnecessary. Verify historical manifests at their own revisions without regenerating them.

## Qualification and limits

The receipt first records NovaOS in `b317cc3f`. Component verification ignored this field. On 04B, a missing or malformed revision, duplicate key and unexpected field all passed. The checked entry points now enforce the schema and detached digest before compilation. The receipt is published last. Recreate older assemblies. The checksum also detects accidental substitution of another valid SHA. This assumes trusted tools and locks and a private single-writer directory. It cannot authenticate a joint rewrite. Direct raw compilers can skip verification.

| Check | Result |
|---|---|
| [Same-path products](comparison.json) | 118/118 paths byte-identical across the pair and matching 04B hashes, including possible aliases |
| AArch64 and x86_64 | 55 and 57 ordinary products including both kernels, three 5U libraries, one 5W PE and two Darwin 5I readers |
| [Registry](registry.txt) | 862 identical paths, modes and objects including 239 Kernel and 55 SDK. Personal index unchanged during checks. Nine ABI tests, 48 selectors, five documentation tests and [16 layouts per ISA](../layouts.json) passed |
| [Assembly](unit.txt) | Nine tests passed, including bad receipts under make -j8. Injected Git failures expected |
| [Boundaries](../gates.json) | 31 scenarios rerun including 26 expected refusals. Results match 04B |
| [Shared entries](shared.json) | 24 stops before tools and six intentional sentinel stops after validation |

[Measurements](checks.json) cover the actual removal, changed receipt check and shared readers. The new verifier rejected the old control without its digest during preparation. A fresh assembly supplied the pre-removal matrix. The binary control retained its own verifier. The deliberately incomplete 04B object-store simulation remains historical. No guest, physical or load runs, and no new privileges.

Hashes remain path-sensitive. Keep the equipped stable toolchain and Apple Clang registry profile. The Homebrew libc++ discrepancy, historical full 5U rustfmt failure, two unreproduced legacy SDK 0.2.0 ELFs and experimental limits remain. Standalone SDK evidence retains its original scope.

## State and rollback

NovaOS has 68 local branches, 49 on GitHub and ten worktrees. One active integration. History and suspended work stay intact. NovaKernel retains only main. Initial free space was 517.07 GiB and the reserve was maintained. The closing notification records the final SHA and post-cleanup measurement.

To return to 04B, assemble its exact SHA with its own tools in a fresh directory. For a permanent rollback after approval, revert only the 04C commits in reverse order on a review branch, starting with the report. Check all 252 restored paths against the matrix, the locks and notices, then rebuild the control. Returning to the earlier three-component assembly requires separate review of both 04B commits. Never rewrite main or restore an archived index over personal work.
