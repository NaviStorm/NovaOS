# NovaFS P9 · T1 transaction authority qualification

**Decision for engineering review.** Accept T1 within the finite domains below. Atomic admission, a reserved completion credit and head validation support a first T2 host prototype with one publication per batch. T2 requires a separate decision. An attested profile, a format change and production integration need separate authority. [French report](README.md) · [Q01–Q18 coverage](matrix.en.md) · [Reproduction and digests](reproduction.md)

Audit base `12385ec5d730ac3edb6fe2096d95f8b12d693df9`. The Python laboratory models all effects in memory. Its records are synthetic host evidence. NovaFS v0.9.13 P9 and the 6F campaigns retain their original qualification scope. [Original audit](../README.md) · [Executable sources](../../../lab/transactions_t1)

## Results on 29 November 2026

| Experiment | Domain explored | Result |
|---|---|---|
| Historical S/X admission | Three actors, two objects, eight possible footprints per actor, fixed arrival order | 512 configurations, 5,508 cumulative states, original count reproduced |
| Four-actor extension | All 4,096 four-tuples over the same two objects | 69,404 cumulative states, 108,936 transitions, every path terminates |
| Named scenarios | 52 graphs including variable ranks, conversions, credits, trees, histories with up to three transactions and faults | 33,947 cumulative states, 53,115 checked transitions, 3,356 terminal states. The reference models pass all checks |
| Namespace reservations | 76 operation descriptions, all unordered pairs including the diagonal, four views | 11,704 comparisons against an independent calculation, checked in both directions |
| Replay | 12 seeds per scenario and 28 named checks including a comparison across histories | 624 schedules replayed per architecture |
| Negative controls | 23 scenario/faulty-model combinations | All 23 failed the intended property. Minimized witnesses replayed on the other architecture |

Counts belong to separate experiments. A graph merges identical full states. Each scenario contributes its own states to the sum. Terminal counts include expected conflicts, cancellations and frozen outcomes. [Detailed results](evidence/results.json) · [Reachability certificates](evidence/certificates.json) · [Seeded schedules](evidence/schedules.json)

## State and transition specification

**Admission.** A request declares its entire set of (canonical resource, S or X). Two requests conflict when they overlap and at least one asks for X there. `New → Queue → Owned` grants the whole set and a completion credit in one step. Two shared owners may coexist. A disjoint request may proceed ahead of an older one while leaving the reserved last credit available. `Owned → Closing → Done` can finish after the client dies or its reply channel fills. Cancellation, expiry and revocation before commitment release the footprint. Conversion S→X and extension release everything and enqueue the changed set with a new rank. A retry of the same authority and footprint retains seniority. The envelope model rejects a synchronous wait through another delegation of the same executor if it depends on the executor's own reservation. [Admission](../../../lab/transactions_t1/admission.py) · [Wait oracle](../../../lab/transactions_t1/lease_oracle.py) · [Retry model](../../../lab/transactions_t1/retry.py)

**Namespace.** The initial writable lineage has seven objects. Keys distinguish data, metadata, ancestry links, names within parents and directory entry sets. A whole-file reservation covers data, metadata and the link. A directory reserves its entries and metadata. A subtree covers current descendants and detects later insertions through parent entry sets. Moving an object claims both names, parent entry sets, the moved link and relevant ancestry. An old handle, an alias and a delegation to A keep the same object identity across rename. Read-only authority refuses mutation. The two resolvers walk parents and descendants respectively. The pairwise check also runs after creation and moves. The fixture defines its identities, lineage and admitted names. [Resolver](../../../lab/transactions_t1/namespace.py) · [Pairwise matrix](../../../lab/transactions_t1/namespace_matrix.py)

**Transactions.** An implicit call contains one logical operation. An explicit batch can contain several operations on one lineage. A pessimistic transaction acquires its set first. An optimistic one records a head and builds its private changes. Each access respects granted exclusions and older conflicting requests, then the full set is validated. An access beyond the planned set returns `ReplanRequired` and discards the private prefix. Reads within a batch see preceding writes by that batch. Versions and the authority incarnation are checked before commitment. The first model compares the entire head generation. Two disjoint writes may therefore require a retry. [Coordinator](../../../lab/transactions_t1/transactions.py) · [Serial oracle](../../../lab/transactions_t1/serial_oracle.py)

| State | Condition or transition checked |
|---|---|
| `Active` | Reads the admitted view and stages private changes. Cancellation or client loss before commitment yields `Aborted`. |
| `Ready` | Validation and reservations obtained. An obsolete version yields `Conflict`, a revoked policy incarnation yields `Aborted`. |
| `Publishing` | The service owns completion. In the coupled projection its executor obtains F1, submits the anchor and waits for F2. At most one publisher per lineage. |
| `Committed` | F2 confirmed. The entire batch becomes visible. A read-only publication keeps its generation. IPC delivery may still fail. |
| `Aborted` / `Conflict` | A proven local decision releases the attempt. A failed F1 excludes anchor submission in the model and freezes potentially outstanding resources. |
| `Indeterminate` | Possible publication, unassignable outcome or lost receipt. Query never repeats the mutation. |
| `RecoveryRequired` | Torn pair on reopen. Ordinary admission and reuse remain suspended. |

**Knowledge of outcomes.** A live-incarnation receipt recovers `Committed` after a reply is lost. Losing the receipt yields `Indeterminate`. Once the anchor has been submitted, the device can retain the old head, the new head or a torn pair. Two histories produce the same restored old image and the same observable state for the reopened service. Only one had already delivered a durable success to the original client. That client may remember its answer. The restored disk and empty local receipt table cannot reconstruct that history. Both “authority absent” and “authority unavailable” fixtures refuse attested read/write admission. Independent freshness protection remains a proposal. [Fault model](../../../lab/transactions_t1/recovery.py) · [Outcome oracle](../../../lab/transactions_t1/recovery_oracle.py)

## Invariants and independent checks

| Invariant | Independent check |
|---|---|
| I1. All-or-nothing grant | Each waiter holds an empty set and no completion credit. Each admitted owner has its requested set and a credit. No incompatible owners coexist. |
| I2. Order and progress | Younger conflicting requests cannot overtake older ranks. Reconstruct dependencies on holders, predecessors, credits and completions and test each reachable state for cycles. The completion executor can finish independently of the client. |
| I3. Authority and scope | Aliases and old handles resolve to canonical identities. Each operation stays within its rights, incarnation and footprint. Delegated waits, extensions and conversions cannot borrow another ticket's privileges. |
| I4. Private visibility | Every transition outside publication preserves the public image and generation. Terminated attempts release active reservations. Frozen uncertain resources remain quarantined. |
| I5. Strict serializability | The oracle runs all permutations of published transactions from an independent initial image. Some order must yield every recorded read and the final image, while respecting every publication completed before another call began. Checks include own writes, negative names, enumeration and metadata. |
| I6. Uniqueness and outcome knowledge | An identical duplicate returns the recorded outcome. Another holder, digest or out-of-incarnation token is refused. Success requires F1, submission and F2. A missing receipt leaves the outcome open. An exhausted counter stays exhausted. |

In `joint-f2` a pessimistic transaction writes A and B while an optimistic reader observes the pair. One step both confirms F2 and publishes the pair. The oracle checks the public image on all **483 transitions** across **408 states**. One witness loses the IPC reply, observes (2, 2) on the reader and later queries `Committed`. Another admits a possible new device head and keeps the lineage frozen. Other combinations of faults and scenarios are limited to the stated projections. [Coupled model](../../../lab/transactions_t1/joint.py)

## Deadlock, progress and counterexamples

Breadth-first search checks every enabled transition including edges into previously visited states. A topological pass measures longest paths and longest continuous time queued, including the step that leaves the queue. A reachable loop refutes termination of that graph. Faulty versions yield a shortest violating prefix or shortest prefix plus loop. Each witness replays from reset, with its proper prefixes checked. Partial grant has two independent probes. One detects the first partial reservation. The other isolates resource dependencies to observe the actual cycle. [Explorer](../../../lab/transactions_t1/explore.py) · [23 counterexamples with final observations](evidence/counterexamples.json)

| Scenario | Bounded observation |
|---|---|
| Readers and writer | Four freely arriving requests. Maximum continuous waits by actor were 9, 7, 9 and 9 transitions. Readers arriving behind a waiting writer yield to it. |
| Two conversions | Either actor can release S while its peer still owns S. The new X request waits empty. At most three continuous queue steps per actor. |
| Symmetric retries | Three actors and at most two external head changes. 29,298 states, 45,947 transitions, at most 20 steps per path, nine continuous queue steps and two retries per actor. |
| Lost client | With one credit, a submitted owner can finish despite a full inbox and client death. Its peer can then progress. Policy expiry of an idle holder is distinct from device completion. |
| Faulty witnesses | Two partial grants suffice for A/B–B/A, three for the three-actor cycle. Four transitions reproduce a two-actor synchronized retry livelock. Faulty validation yields a lost update, write skew, fractured reads, phantoms and a real-time order violation. |

In the lost-update witness both increments read 1 and the final value is 2. In the write-skew witness both reads return 1 and both files end at 0. The fractured reader observes (1, 2) during an atomic update from (1, 1) to (2, 2). The phantom introduces `new` between two listings in the same batch. The real-time witness still reads 1 in a call begun after publication of 2. These minimal traces span 14, 14, 14, 13 and 12 transitions respectively.

Bounds assume finite arrivals and disturbances, service of enabled work and independent completion or an explicit freeze. An unscheduled holder, unlimited arrivals and a permanently silent device lie outside the progress proof. Steps count logical transitions. Last-credit protection favors seniority and may delay disjoint requests. Reads returned before an aborted batch were provisional. The serial guarantee applies to publications.

## State growth and host memory

Every concrete fixed-rank configuration is explored in a flat projection. A second traversal exercises the full authority once per distinct conflict matrix. For this fault-free fixed-order workload the matrix determines the transitions. Every configuration must agree in states, edges and terminal counts across traversals. [Growth calculation](../../../lab/transactions_t1/growth.py)

| Actors | Configurations | Cumulative states | Cumulative edges | Distinct matrices | Python peak per group ARM64 / x86_64, bytes |
|---:|---:|---:|---:|---:|---:|
| 1 | 8 | 24 | 16 | 1 | 42,684 / 42,684 |
| 2 | 64 | 396 | 408 | 2 | 36,158 / 36,158 |
| 3 | 512 | 5,508 | 7,232 | 8 | 113,068 / 113,068 |
| 4 | 4,096 | 69,404 | 108,936 | 64 | 543,893 / 543,893 |

Darwin CPython 3.9.6, ARM64 native and x86_64 under Rosetta (`sysctl.proc_translated` 0 and 1). Instrumented wall times were 4.344 s and 7.902 s. The largest scenario, `fair-retry`, peaked at 27,922,095 and 27,922,099 traced bytes. Whole-process peak RSS reached 87,506,944 and 102,436,864 bytes. Small measurements include interpreter allocations and differ in warm-up state across groups. These values size the host explorer. Service RAM, latency and IPC costs remain to be measured. The four semantic evidence files agree byte for byte across both execution modes on the same Mac. [ARM64 measurements](evidence/metrics-arm64.json) · [Rosetta measurements](evidence/metrics-rosetta.json)

## Proposed T2 gate

1. Retain one writer per lineage and one private CoW plan for the whole batch. Bind every handle, alias, absent name, traversal and policy change to a precondition and canonical order. Define ownership of pages, metadata, reserved blocks and credits through proven release.
2. Begin with whole-head validation. The `disjoint-conservative-conflict` witness shows a conflict on independent A and B. Count such refusals before considering object-level validation. Release and re-admit on any extension.
3. Couple abstract visibility to the real P9 publication point. Observe dependencies, F1, anchor submission, F2 and reply separately. Use an independent reader on disposable copies. Check parity, both sector geometries, anchor corruption, allocation and leak-free abort. A prepared anchor alone supplies no decision.
4. Keep an autonomous completion executor. Test fairness, false-conflict cost and disjoint-request delays under credit pressure. Provide incarnation-bound local receipts, idempotent queries and an explicit freeze on uncertain evidence. Attested availability needs a further mandate.
5. Before integration, exercise historical readers and SDKs, actual revocation, IPC queues and block resources. Track both 6F gaps separately, **5,796 round trips for 4 MiB** and **one failed saturation recovery in three** for the historical profile. T1 leaves their observed values and qualification status intact. [Plan and exit gates](../qualification.md) · [T1 coverage](matrix.en.md)

The API registry check found 206 functions and 48 selectors. Historical observers re-read 38 cells, 22 suites or witnesses and two kernels for 6F, then 10 boots for 6F.1. Both archive checksum manifests were verified. T1 used host tests only. A8 remains closed.
