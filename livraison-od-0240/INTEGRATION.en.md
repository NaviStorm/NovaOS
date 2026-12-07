# OD — independent integration awaiting MOE decision

[Français](INTEGRATION.md). Branch: `codex/od-natif-0240`. Authorized publication target: the historical `NaviStorm/NovaOS` repository only. No main merge, tag, repository transfer or NovaOS-Foundation write is performed.

The restored lineage starts from `76ff8b9b7a0173c1b5347fec52d3deabfe6a9891`; it does not restart at 855d1be. Commit `33bfa7c67cc805b56ccb81619774ee54005b2fcb` isolates the 40-file shared proposal. Its five kernel files are frozen by hash. Commit `4879391fc2c2d9a92cc7799194e716f6b6023df9` fixes Darwin descriptor inheritance and output errors in OD. Qualification tools and reports are separate from the shared runtime changes.

OD's engine, macOS build and the native file/pipe outputs actually exercised by the laboratory do not require the proposed syscall. The tested ELF binaries use the historical kernel interface. This is direct evidence of independence within the tested scope, not full ordinary-system integration.

The old IPC receive operation removes an entire message of up to 128 bytes. A process-local buffer can serve later calls in that process; it cannot leave the unread suffix available to a later client after process termination. There is one installed reader per native pipe. The proposed IPC_PIPE_READ retains the suffix in the channel but does not itself introduce shared POSIX descriptors or reader handoff. OD does not yet invoke it. A persistent Ring 3 broker is another architectural possibility requiring its own route, delegation and lifecycle. An absolute need to modify the kernel has not been demonstrated.

Ordinary nsh does not provide the historical laboratory's generic signed-program launch path. Its documentary route (`od --help`, `od --version`, `man od`) is qualified separately without business capability or P9 writes. These consultations are not evidence of ordinary OD installation or execution.

The historical launch transport admits 32 UTF-8 arguments and 2,560 encoded bytes; it does not propagate the LANG/POSIXLY_CORRECT flags accepted by the newer client decoder. Native byte classification is ASCII. Capability errors and termination are native contracts, not Darwin POSIX signals. Both native ISA builds explicitly use the GNU macOS ARM64 numeric profile; GNU x86 extended long double is not implemented.

MOE must decide the shared proposal and ordinary launch integration before a dependent main merge. The IPC 384 MiB/4 GiB tests and the documentary tests remain separate from real OD ELF execution. They do not qualify the 16/32/64/128 GiB profiles, IPC before/after performance or physical startup. A8 physical remains closed. NovaFS, Ethernet and NovaAuth R2 are unchanged.

The branch, worktree and evidence remain while integration or dependencies are open. Only after validated integration may the OD worktree and branch be removed, following ancestry, remote SHA, local-state, process, consumer and restoration checks. No early removal is performed.

Exact main e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9 has now been checked on AArch64 and x86_64: the P9 file control succeeds, but `od --version`, `od -An -tx1 -N1 /documents/exemple.txt` and `/od --version` return 127 despite ELF/package presence. No OD execution on main is claimed. Evidence: od-main-1796668033853505000. The separate [twelve-open laboratory lease expiration](LIMITE-BAIL-LAB.en.md) is not conflated with this resolution blocker.
