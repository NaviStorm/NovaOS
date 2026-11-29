# NovaFS P9 — T3 native transaction authority

**Recommendation to the engineering authority.** Accept the experimental single-lineage profile for file-v2 clients and the Rust, C11 and C++20 SDKs within the published matrix. A two-file commit can be reconciled after a lost reply while the service retains its decision. Durable attestation, general full-volume recovery and the 4 MiB save target remain open. [Rapport français](README.md) · [Wire and SDK contract](contract.en.md) · [Q01–Q18 matrix](matrice.md) · [Measurements](mesures.md) · [Reproduction](reproduction.md)

## Service and clients

The base is T2 `15dd44e8f610abcdd018f5f92cf1fbd9d05e01fd`. The `novafs-transactions-t3` feature builds the user-space service and its launcher. Test variants add actors and observation points. The SDK negotiates operation 29 on an existing file-v2 endpoint pair. There are 48 public syscall selectors. T3 retains the official version, the block DMA grants, the portable T2 engine and the P9 disk format. Each service owns one writable lineage. Decisions remain local to its incarnation.

Issuing a ticket reserves decision capacity before accepting private work. Waiters retain a description and a credit with zero S/X resources granted. The arbiter grants complete sets, checking active holders and earlier conflicting requests. Resource identity is the P9 object and its ancestor chain. Caller-supplied identifiers grant no authority. Handle rights and the entire head are checked again before publication. T2 builds the private CoW plan and enforces its persistence barriers. Rebuilding the plan at decision time contributes to the measured cost.

Only the publication-death fixture has a second writer for the synthetic `/peerpub` object. At mount the service resolves that object and provides a pre-opened write-only handle. The secondary session retains ambient read rights. The C client checks that opening `/marque` for writing fails, and the C++ client checks the same refusal for the `/peerpub` path before using its existing handle. The primary shell’s life capability descends from its launch grant on the service endpoint. An explicit negotiation requires a live grant.

| Entry path | Enforced checks |
|---|---|
| Mounted session, negotiated operation | Live owner capability, incarnation, ticket, handle rights and declared scope. |
| Legacy file-v2, pre-opened handles, staged writes | Conservative whole-lineage admission. During contention only the owner may finish its prior private upload. INFO reads published counters. STAT and reads that may update atime pass the guard. |
| FILE_VIEW, delegated capabilities | The loop advances a delegated client one step per turn while continuing to handle other sessions and revocations. Read authority remains limited to the selected object. |
| Private views and maintenance | Admission before execution and deferred cleanup while reserved. A dropped private copy is reconciled after release when the engine state allows it. |
| Block driver | Existing 6F/6F.1 single writer and separate DMA domain. Applications receive file capabilities only. |

**Progress fixes.** The legacy delegated-view loop occupied the service until the delegate closed. An active holder could then depend on a response that the same executor could no longer handle. T3 interleaves the views. A three-client guest also exposed a skipped liveness check on empty nonblocking receives. Revocation is now observed independently of incoming messages. An uploader cannot enqueue behind its own staged write. A full reply endpoint cannot prevent F2 or reservation release.

Removing an object pinned by an open handle used to return BUSY while retaining X. Closing the handle could itself depend on X. The service now ends the attempt as ABORTED, returns REPLAN and promotes eligible waiters. A host test checks promotion and original file contents. Each instrumented guest attempts to remove an open file.

## Evidence and limitations

The guest tests use USB keyboard input, the shell, distinct application processes, the file service and a real guest block driver. An independent reader checks both files after VM termination. Replaying a private write adds no generation. Client-death tests combine an actual process exit, a revoked owner observed by the service and the offline disk result. The observation messages are nonblocking. Only the prepare-death variant drops its cache to observe an actual disk read during plan reconstruction.

Native Darwin ARM64 and x86_64 under Rosetta each run 70 crossed reader/writer schedules per sector size with an independent serial-order oracle. Two disjoint writers starting from the same head still conflict after the first publishes. The matrix includes wait edges and negative results. Exclusive host timings and guest traffic counters cover different boundaries.

Fairness assumes the scheduler, IPC delivery and the block backend make progress. An earlier incompatible writer retains its rank. Turn-based leases bound idle ownership. The finite test gives no universal scheduling-latency bound. A decision can finish without any client reply credit. A permanently stalled block request can halt the single executor for its lineage. Ambiguous publication freezes future mutations pending safe reconciliation.

The profile supports private reads, writes and selected namespace mutations. Transactional paginated directory enumeration, a dynamic ACL authority, cross-volume batches, a durable decision authority and an independent generic VFS remain outside the implemented profile. The qualified media are disposable guest volumes. Physical authorization A8 remains closed.

## Regression evidence and profile scope

| Check | Reference outcome |
|---|---|
| Native Darwin ARM64 and Rosetta x86_64 | Per ISA, 12 service tests and one injected allocation-failure test. The serializability test exercises 70 schedules for each sector size. |
| T1 and T2 | 23 T1 counterexamples replayed on each ISA. 62 library tests and 9 T2 integration tests per ISA. Both historical evidence inventories were checksum-verified. |
| 6F and 6F.1 | Offline verification of 38 functional cells and 22 reference checks in 6F. The 6F.1 archive supplies 10 boots, 40,416 interrupts, 647,075 translations and 210 WAIT completions. New guest T3 observations have their own archive. |
| Public contract | Registry validated with 207 entries, 17 domains, 48 selectors and 12 bilingual card pairs. The legacy service without the extension also builds for both bare targets. |

Decision, claim and action budgets are administrative quotas of this experimental profile. The arbiter constructor accepts different values. Operator configuration and qualification at larger scales remain open. The guest fixture admits two explicit sessions and one file-v2 delegate. The 16-holder campaign exercises the host arbiter. The 48-byte write fragment follows the message layout. CoW plan budgets belong to the storage engine implementation. Scaling and the 4 MiB workload require separate qualification.

On a preliminary T3 ArmVirt build after 20 copies, the next write, the recovery deletion and a subsequent create all returned FULL (23). The offline P9 reader checked both anchors and the committed contents of the retained image. The archive separates this observation from the 21 final T3 boots and the two rebuilt historical controls. [Full-volume counterexample](evidence/enospc-armvirt-preliminaire.zip)

[Arbiter](../../../../novaOS/user/novafs/transactions.rs) · [Service admission](../../../../novaOS/user/novafs/files/transactions.rs) · [Native SDK](../../../../novaOS/libs/nova-system/src/files/transactions.rs) · [Verifiable public archive](evidence/qualification-t3.zip)

## Archived campaign results

Of 23 boots, 21 exercised the T3 service. Two control boots used the rebuilt 6F ArmVirt and 6F.1 Q35 profiles without the extension, both with 512-byte sectors. An independent P9 reader reopened all 23 final volumes. The Q35 trace replay counted 59,281 interrupts, 872,093 translations and 252 completed WAITs. The ArmVirt observations confirmed 77 storage unmaps. Protected media counters stayed at zero in the instrumented intervals. All four full volumes refused the next write. A deletion followed by a creation recovered space in 3 of those four final cells. The final ArmVirt 512-byte run returned FULL (23) on both deletion and creation.

The preliminary ArmVirt counterexample retains its final volume, serial log and kernel digest. The private binary archive contains the ten final kernels and their boot media. The preliminary executable itself is unavailable.

[Independent verification](evidence/verification.json) · [Archive checksums](evidence/SHA256SUMS)
