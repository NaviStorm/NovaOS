# Interactive NovaFS in nsh — phase 6F qualification

[Français](rapport.md) · [Operator guide](../../nsh-novafs-6f.en.md) · [Lease contract](../../contrat-volume-6f.en.md) · [Reproduction](reproduction.md) · [Per-boot observations](observations.json.gz) · [Measurements](mesures.json) · [Artifact hashes](artefacts.json)

**Decision of 29 November 2026.** The complete path passed on the ArmVirt laboratory profile. Q35 supports the mounted NovaFS service with UART-carried HID input. Joint admission of its native xHCI keyboard and disk is refused. Both four-MiB durable-save targets remain open. A8 remains closed.

The 6E base is `bcc84c7ea1916a2e56d7a6428666500e7f458b2b`. The final kernel SHA-256 values are `757d7503681af6ddf895fafa8a805215e22b374711585968423789e5d1ef5b57` for AArch64 and `83969d600b1278f22a039d08f16be6392af9c4c2f981a9a5c06fb83340e76f5b` for x86_64. Each functional cell identifies its kernel and boot medium. The first candidate and its observations are retained separately in the private archive.

## Functional qualification

| Scope | Result and boundary |
|---|---|
| USB keyboard → nsh → file service → NovaFS P9 → disposable disk | ArmVirt, 512- and 4,096-byte sectors. Keyboard and storage are active in the same guest. P9 and the drivers run in user space. A second boot reattaches the same disk. |
| Foreground operator console | The host terminal sends keystrokes through the emulated USB keyboard. A pseudoterminal test reads a file, copies it, reads back the copy, queries disk usage and closes the session with Ctrl+D. Only fictitious test input is used for evidence. Operator keystrokes are kept out of exported records. |
| Commands | Navigation, path completion with Tab, detailed listing, head and tail, creation, copying to a free name, rename, file and empty-directory removal, a `cat` to `wc` pipeline, a script loaded from P9, and `df`. Assertions examine output following Enter and the command exit status. The workload covers French and English, accented text and binary data with NUL and escape bytes. |
| Persistence and integrity | Following shutdown and reboot, an independent host reader verifies P9 structures, FS/LV identity, generations and expected bytes. The shell rereads the files. A four-MiB copy and its source are verified byte for byte. |
| Q35 | Both sector sizes work with real NovaFS, a VirtIO block driver and VT-d on the UART HID path. An external reader walks live tables, observes RID 48, seven domain-1 page permissions and MSI-X vector 0x51, then verifies that the context and route are withdrawn. The Q35 native-keyboard profile stops with `Route` before the first data-sector command. |
| Unavailable functions | The qualified base contains no guest executables for `find` or `grep`. The `codex/find-natif-0240` branch ships no corresponding executable. The `codex/grep-natif-0240` branch ships a Darwin executable and a portable engine. General `>` redirection is refused. These tests check the failure status and absence of the requested output. The existing native namespace provides the working file path. The generic VFS remains a proposal. |

## Confinement and recovery

- Admission binds the requester ID, boot epoch, lease type, geometry and device serial. The driver verifies GET_ID completion before its first sector command. A mismatched serial is refused on profiles reaching that check. The Q35 native-input routing guard runs first.
- On ArmVirt, the independent observer verifies the seven 4 KiB mappings of the VirtIO-IOMMU storage domain and their separation from the keyboard’s SMMUv3-protected bank. Normal retirement requires seven completed invalidations and a detach. Upon isolation loss, none of the seven mappings is released and the kernel quarantines the lease’s sixteen private frames. An ambiguous shared INTx route also fails admission.
- Read, write and FLUSH are bounded to the leased device and the owning driver. The shell holds delegated file-service capabilities. Tests also check object expiration, competition between two clients and an obsolete handle. Existing file-service permissions remain in effect.
- Each integrated cell checks QMP read, write, FLUSH and UNMAP counters and full hashes on both a protected internal disk and a second medium. The measured deltas are zero. OVMF has already read both disks twelve times at the beginning of the ordinary Q35 UART observation. A separate NOVAOS/NOVALOGS disk also remains unchanged while the P9 workload runs. Three simultaneously active leases remain unqualified.
- A power-cut cell stops the vCPUs after at least sixteen new writes during a four-MiB copy, before its publication. It preserves the raw image and boots a fresh guest. Independent P9 inspection checks metadata, the source file and the absence of a partial destination. The host remains powered.
- Sixteen fault cells exercise a write error, F1, F2 and success on both architectures and sector sizes. A write error and F1 keep the old contents with status 26. F2 returns uncertain status 22 and the observed images contain the new contents. Success returns 0 with the new contents. Separate two-vCPU tests cover concurrent clients, receipts and block reclamation using an allocation oracle.
- Twenty 64 KiB copies fit in the small saturation fixture. The next returns status 23. Across three runs on the final kernel with fresh volumes of the same profile, removing a copy and allocating a new file succeeded twice. The second run returned 23 for both operations. The witness file remains readable after remount. Reclamation by deletion therefore depends on volume state and cannot be guaranteed. Results are retained for each repetition.

## Measurements and regressions

| Four-MiB durable editor save, UART/P9 reference, 4,096-byte sectors | ArmVirt | Q35 |
|---|---:|---:|
| Host wall time for transfer, confirmation and publication | 1,169.859 ms | 1,032.936 ms |
| Effective logical throughput | 3.419 MiB/s | 3.872 MiB/s |
| Instrumented IPC round trips | 5,796 | 5,796 |
| Including two acknowledged capability gifts | 5,798 | 5,798 |
| Host child CPU time for the entire scenario | 9.462 s | 7.889 s |

Wall time comes from one reference run per architecture under the exclusive bench policy. The IPC counts are from a separate, instrumented build of the 6E base. One save required 2,819 round trips between NovaFS and the relay, 2,819 between relay and driver, 122 between shell and NovaFS, and 36 between editor and shell. The device completed 1,240 reads, 1,445 writes and 134 FLUSH requests. Both guests issued 2,685 PUTs and 2,685 TAKEs. Asynchronous deposits are recorded separately. Both targets, under one second and at most 64 round trips, were missed. Child CPU covers boot, navigation and host helpers. The three editor memory readings were 352, 416 and 480 KiB.

Peak nsh user-page counts were 139 on ArmVirt and 144 on UART-fed Q35, with 4 KiB pages. Relay and block driver each started with two non-stack pages and one stack page. NovaFS started with 63 + 64 pages on ArmVirt and 68 + 64 on Q35. The HID driver had 4 + 64 pages and the unrelated session probe had 3 + 64. DMA frames are accounted for separately. The counts describe individual address spaces and avoid double-counting shared ownership.

Final functional tests ran alongside approved independent Ubuntu VMs. Evidence records the NovaOS shared lock, process and disk ownership checks, disk reserve and host CPU/RSS samples. Four further measurements ran under the shared lock in an exclusive slot. The resource monitor recorded zero external VMs during these runs. For a 4 MiB file, `wc -c` reached 0.4504 MiB/s on ArmVirt USB and 0.5658 MiB/s on Q35 serial. `cp` took 15.414 s (0.2595 MiB/s) and 12.728 s (0.3143 MiB/s), respectively. Each cell timed one command until the prompt returned. Across 64 warmed `df` calls per profile, p50/p95 were 12.162/16.430 ms on ArmVirt and 6.952/10.515 ms on Q35. The independent reader verified every byte of the copy after reboot.

Each of `pwd`, `cd`, `ls`, `cat`, `head`, `tail`, `touch`, `mkdir`, `cp`, `mv`, `rm`, `rmdir`, `df`, `nsh` and `wc` passed `man`, `--help` and `--version` in French and in English in both guests. This exercised 90 documentation cases per architecture.

Six NovaFS host suites passed 34 tests on native ARM64 Darwin and 34 under x86_64 Rosetta. Inherited 6B.1–6E host suites passed 29 per architecture. Independent-reader tests cover mapping permissions, aliases, invalidation ordering, replaced files, lease offers and VT-d routing. Four example builds cover two APIs on both bare-metal targets. The checked registry contains 206 entries in 17 domains and preserves the 48 ABI selectors.

The functional batch completed its cells, then encountered a truncated instruction on leaving an older copy of the host script edited while it was running. The delivered launcher loads the campaign into a shell function before executing it. Each required cell is independently checked against its evidence and kernel identity. The operator console was also rerun after correcting cleanup of an interrupted 6F guest during lock contention.

The four-CPU 6B.1 and 6C witnesses reached R00, and 6C refused NOVALOGS without a lease. 6D regression cells cover a NOVALOGS token and isolation loss on both architectures. The 6E witness checked the shell PID, a separate documentation child and keyboard retirement. Twelve historical terminal, shell and script cells cover both sector geometries and architectures. Original evidence retains its provenance. [6E evidence](../nsh-6e/report.en.md)

## Fixes and engineering decision

During a long-running file command, synchronous HID event delivery could time out while nsh was waiting on the file service. The 6F driver now uses the existing bounded deposit and falls back to rendezvous when full. Only offers with definite cancellation are retried. At shutdown the client received its acknowledgement before the backend actors completed their own CLOSE exchanges. The supervisor waits for orderly exit, with a bound, before withdrawing the disk. Manuals render on the shell's delegated output. Error language selection now handles a focused session with a mounted volume.

Accept the ArmVirt profile as the functional 6F result. Retain the Q35 refusal until a common authority can establish composable VT-d contexts, independently routed and purged IRQs and per-owner retirement. Polling in place of a verified interrupt route was rejected. Track both performance misses and full-volume reclamation separately. The disk format, official version and ABI selector set are unchanged.
