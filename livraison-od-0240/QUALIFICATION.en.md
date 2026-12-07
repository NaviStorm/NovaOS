# OD — qualification report

The Darwin executable and historical native laboratory are qualified within the stated scope. Ordinary integration is blocked by signed admission/program resolution on main. The shared IPC proposal is not approved.

Révision du relevé / report revision : `c8957b28f972aff5108b7544dae7166aa8c51ea6`. Mach-O SHA-256 : `ab7a5a4b7f9882cc1efc18fd3b0a00374edff2a8ea40689ee7e7357541c64b55`.
Exact evidence hashes, source build records and native identities are linked in [qualification-finale.json](qualification-finale.json). Test results retain their original revision and local-source state; binary hashes determine reuse.

| Suite | Platform | Executed | Passed | Strict mismatches |
|---|---|---:|---:|---:|
| GNU differential | Darwin ARM64 | 1621 | 1621 | 0 |
| Options and locales | Darwin ARM64 | 114 | 114 | 0 |
| General I/O | Darwin ARM64 | 114 | 113 | 1 |
| Inherited descriptors | Darwin ARM64 | 86 | 84 | 2 |
| Injected reads | Darwin ARM64 | 3 | 3 | 0 |
| Injected close errors | Darwin ARM64 | 6 | 6 | 0 |
| Inherited SIGPIPE | Darwin ARM64 | 3 | 3 | 0 |
| QEMU formats | aarch64/P9-512 | 110 | 110 | 0 |
| QEMU formats | aarch64/P9-4096 | 110 | 110 | 0 |
| QEMU formats | x86_64/P9-512 | 110 | 110 | 0 |
| QEMU formats | x86_64/P9-4096 | 110 | 110 | 0 |
| QEMU pipes | aarch64/P9-512 | 7 | 7 | 0 |
| QEMU pipes | aarch64/P9-4096 | 7 | 7 | 0 |
| QEMU pipes | x86_64/P9-512 | 7 | 7 | 0 |
| QEMU pipes | x86_64/P9-4096 | 7 | 7 | 0 |
| Native documentation | aarch64/P9-4096 | 9 | 9 | 0 |
| Native documentation | aarch64/P9-512 | 9 | 9 | 0 |
| Native documentation | x86_64/P9-4096 | 9 | 9 | 0 |
| Native documentation | x86_64/P9-512 | 9 | 9 | 0 |

Each 110-case native format profile includes 109 GNU comparisons and one Nova version-identity check. AArch64/P9-4096 combines 106 cases before the requested pause with four cases on a new boot; the interrupted boot is not relabeled as normal shutdown. The other three format profiles record normal SMP shutdown. The seven extra pipe cases per profile use 216, 324 and 1296 bytes, crossing the 128-byte message boundary.

The three strict read-error mismatches remain failures, with independent Nova safety assertions passing. GNU 9.12 can print uninitialized data after a read error followed by a valid file. Its -S0/-N1 non-progress defect has a separate bounded witness. Neither behavior is reproduced. See [DIVERGENCE-LECTURE.en.md](DIVERGENCE-LECTURE.en.md).

The separate twelve-open laboratory workload remains a failure (shell status 5 after lease expiration, OD process status 0). The 1296-byte single-file workload keeps identical input bytes and unchanged rights, but does not qualify that twelve-open scenario. See [LIMITE-BAIL-LAB.en.md](LIMITE-BAIL-LAB.en.md).

## Exact main without the IPC proposal

Both architectures boot the exact published main commit, with no source patch. The ordinary P9 file control succeeds. OD and its signed packet are present, but ordinary nsh does not resolve OD or /od: no OD ELF execution is claimed on main. This isolates an admission/routing dependency, not a dependency on partial pipe reads.

- `aarch64` : `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` ; `od-main-1796668033853505000/aarch64/results.json`.
- `x86_64` : `e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9` ; `od-main-1796668033853505000/x86_64/results.json`.

The current ELF uses historical IPC_RECEIVE and runs on the historical laboratory kernel without IPC_PIPE_READ. A persistent Ring 3 broker remains an architectural alternative; absolute necessity of a kernel extension has not been demonstrated. See [LOT-PARTAGE.en.md](LOT-PARTAGE.en.md), the [exact five-file kernel diff](diff-noyau-partage.patch) and the [40-file inventory](INVENTAIRE-PARTAGE.md).

## Performance and remaining scope

All ten Darwin workloads satisfy Nova/GNU <= 1.10 individually. [Raw-backed tables, dispersion and methodology](PERFORMANCES.en.md). No QEMU timing is compared with native GNU timing.

Native limits remain explicit: 32 UTF-8 arguments/2560 bytes; ASCII classification; no locale/POSIX flag propagation by the historical launcher; historical whole-frame stdin consumption; no shared POSIX reader or SIGPIPE semantics; GNU macOS ARM64 numerical profile on both ISAs. Extended x86 long double is not emulated. See [PROFIL-NATIF.en.md](PROFIL-NATIF.en.md).

Shared-system evidence is separate: 29 host checks, 18 IPC groups per architecture at 384 MiB and 4 GiB, and the 36 documentation consultations above with zero P9 writes. The memory checker preserves exact restoration and leak detection. The 16/32/64/128 GiB profiles, IPC before/after performance and physical boots are not qualified here. A8 remains closed. No main merge, Ethernet change, NovaAuth R2 work or Foundation migration is performed.
