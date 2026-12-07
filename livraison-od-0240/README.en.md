# OD 0.24.0 — utility and shared-system qualification

Preserved executables are indexed in [LIVRAISON.json](LIVRAISON.json). The [closure report](CLOTURE.en.md) records verified archives, cleanup and reservations.

The [qualification report](QUALIFICATION.en.md) and [evidence hashes](qualification-finale.json) define the resumed scope. Darwin fixes are isolated in f822babad664082f23507a4ef1a82b5f211d7821 and c8957b28f972aff5108b7544dae7166aa8c51ea6. Ordinary main launch remains unavailable, and the twelve-open workload retains its lease-expiration failure. Laboratory ELF successes do not remove these limits.

[Français](README.md). Mandate 73971, branch codex/od-natif-0240. The restored worktree is OS-worktrees/od-natif-0240. Shared changes are isolated in 33bfa7c6; the Darwin descriptor fix is in 4879391f. The kernel sources remain frozen pending MOE review. Branch publication does not authorize integration into main.

## Build and use

Run `sh livraison-od-0240/build-od.sh` from the worktree. The real ARM64 Mach-O is built at `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-build/od/od-cargo/release/od`. Examples: `od -An -tx1 file.bin`, `od --endian=big -tfD -N64 file.bin`, `od --help`. It uses macOS libSystem; no executable is installed and no persistent PATH or Mac setting is changed.

All builds, caches and temporary campaign files belong under OS-build/od; TMPDIR is OS-build/od/tmp. Durable evidence belongs under OS-archives/od. Heavy campaigns acquire OS-worktrees/.qualification-utilitaires-exclusive.lock atomically and retain ownership until their children have stopped.

`tests-options-od.sh` compares the host utility with GNU 9.12. `benchmark-od.sh` measures ten workloads with verified identical outputs, alternating paired samples, raw timings and resource measurements. `regressions-od.py` exercises inherited closed descriptors and safe behavior after the documented GNU defects. `read-faults-od.py` checks active short-read, EINTR and EIO interposition. Strict GNU mismatches remain failures in their reports.

`build-native-od.sh` produces static AArch64 and x86_64 ELF files under OS-build/od/od-native. `build-fixture-od.sh`, `prepare-qemu.py NEW_DIRECTORY` and `qemu-od.py FIXTURES NEW_EVIDENCE_DIRECTORY` build fictional fixtures, sign actual OD packages, verify their public signatures and run the four QEMU/P9 profiles. The private laboratory signer is never included in Git or archives. Original images and firmware stores remain unchanged; private test images and stores are removed after the VM exits.

## Reference and scope

GNU oracle: /opt/homebrew/bin/god, coreutils 9.12, SHA-256 d2a6fc516ec0745eded51099914c5ed51fd006c9251a086b90bf914611ace71d. Official source repository: https://git.savannah.gnu.org/git/coreutils.git, tag v9.12, commit c0f8514d989184921d9b12a4d103a7b23abc5af8. GNU source remains a separate reference, never incorporated into MIT code. See DEPENDANCES.md and the original license notices.

The native numerical profile explicitly matches GNU macOS ARM64, including binary16 and bfloat16. GNU x86 extended long double is not simulated. Native character classification is ASCII. The historical launch interface accepts 32 UTF-8 arguments within 2560 encoded bytes; locale/POSIX flag propagation and ordinary signed execution remain separate integration concerns. Native capability errors are not represented as simulated POSIX signals or errno values.

The historical stdin interface consumes complete messages of up to 128 bytes. The proposed partial-read syscall is described in LOT-PARTAGE.en.md, but OD does not yet invoke it. A kernel extension is not intrinsically required by OD; a persistent userspace broker is another architectural possibility. Shared-reader semantics are not implemented by the proposed suffix slot alone.

Original English and French help, version and manual content retain the NovaOS identity and MIT license. Valid BCP47 primary language fr selects French, otherwise English. The shared documentation route is exercised independently from the historical signed-ELF laboratory. Local roff pages can be rendered with `mandoc -Tutf8 livraison-od-0240/man-od.en.1` or its French counterpart without installation.

Archives include source provenance, binaries, public packages and essential evidence with SHA-256 manifests reread after extraction. They exclude private keys, private images and user data. Remaining qualification or integration reservations must remain explicit; neither an ELF build nor a laboratory run establishes ordinary-system qualification.

Detailed [performance measurements](PERFORMANCES.en.md) and [integration conditions](INTEGRATION.en.md) distinguish the OD executable from the shared proposal.
