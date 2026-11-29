# T6 · Final qualification of native NovaFS P9 transactions

**Recommendation to the project authority.** Close T1–T6 within the experimental profile and consider the cumulative transaction branch for integration. All four cells met the acceptance criteria. T6 ran the T5 binaries from commit `7677bdf0090d9f559d508e4930253a11d8cc14dd`. Its changes cover qualification tooling, evidence and documentation. [French report](README.md) · [Q01–Q18 matrix](matrice.md) · [Reproduction and checksums](reproduction.md)

## Delivered architecture and evidence

| Lot | Result and scope |
|---|---|
| [T1](../t1/report.en.md) | Atomic admission of the complete S/X reservation set and a completion credit. All 4,096 four-holder configurations terminated. The oracle detected all 23 faulty controls. Progress assumes responsive scheduling and storage. |
| [T2](../t2/report.en.md) | A private CoW plan supports read-your-writes. Dependencies precede F1, one P9 anchor precedes F2, then confirmation becomes possible. Of 720 simulated cuts per host ISA, independent remounts recovered 632 old states and 76 new ones, and rejected 12. Tests covered shared blocks and both generations. |
| [T3](../t3/report.en.md) | The user-space authority admits implicit file-v2 and explicit transactions on one writable lineage. It checks owner, rights, canonical object and head. Conflicting requests wait with an empty reservation set. Existing handles, aliases and delegations pass through the same authority. The Rust, C11 and C++20 SDKs share the negotiated extension. An engaged publication can finish after client death. |
| [T4](../t4/report.en.md) | 44 scenarios across 64 QEMU boots distinguished volume state, ticket outcome and freshness after service/relay death or a lost acknowledgement. Eight in-flight retirements completed and eight losses of isolation led to quarantine. A missing receipt leaves the outcome uncertain. |
| [T5](../t5/report.en.md) | The private command directory and owner marker are created atomically. Command admission reserves 64 additional 4 KiB blocks alongside the 128 maintenance blocks. The extensible plan can publish 4 MiB and a second file in a single generation. Grouped transfers reduce synchronous exchanges in the vi profile. |
| T6 | 16 fresh QEMU boots, four per cell. Two HID/nsh boots exercise the shared authority. Two UART boots exercise the reference vi save and full in-guest readback following restart. Both independent T4 readers produced identical reports for all 16 stopped images. [Recomputed observations](evidence/verification.json) |

## Measurements on 29 November 2026

One measured save per cell, under the shared QEMU lock in an exclusive slot. The saturation workload copies 64 KiB files on a 2 MiB volume. The explicit transaction writes a destination and an eight-byte marker. Repeating COMMIT returns the same decision inside the original service incarnation.

| Guest | Sector (B) | Copies before FULL | Unlink then create status | Explicit generation | vi wall time (ms) | Guest time (ms) | Async deposits | Bytes recovered after restart |
|---|---:|---:|---|---|---:|---:|---:|---:|
| ArmVirt | 512 | 16 | 0 then 0 | 80 → 81 | 404.688 | 392.339 | 22 | 4,194,305 |
| ArmVirt | 4,096 | 16 | 0 then 0 | 80 → 81 | 410.093 | 397.640 | 20 | 4,194,305 |
| Q35 | 512 | 16 | 0 then 0 | 79 → 80 | 456.000 | 443.309 | 26 | 4,194,305 |
| Q35 | 4,096 | 16 | 0 then 0 | 79 → 80 | 445.940 | 435.682 | 26 | 4,194,305 |

**Recovery and confinement.** After FULL (23), the sixteenth copy could be removed and `/reprise` created. The readers verified both anchors, surviving data, the P9 graphs and the absence of the removed and refused files and private name. The same boots exercised mandatory reservations, shared holders, private reads, a queued client, wake-up after client death, three SDKs and a historical file-v2 client. In the eight HID boots the protected witness counters and hashes remained unchanged. The verifier independently replayed the Q35 VT-d traces and the ArmVirt storage mappings separate from the keyboard domain.

**Durable save.** The editor inserted one byte at the start of an existing 4 MiB text and saved to a free name. Wall time includes transfer and confirmed publication, excluding operator think time. Each measured save used 4 editor/shell, 8 shell/filesystem, 25 filesystem/relay and 25 relay/driver round trips, plus 2 acknowledged capability grants, totalling **64**. Separate counters recorded 2,095 PUTs, 2,095 TAKEs, 1,041 device reads, 1,048 writes, and **2 FLUSH** completions. Async EOF and notification counts were zero. Mailbox retries are in the JSON. Observed editor residency including stack was 352, 416 and 480 KiB. Per-boot emulator peak host RSS is in `exclusive.jsonl`. T5 supplies the five historical measurements per version and cell. [T5 measurements](../t5/mesures.md)

**Cold-boot verification.** The first guest exited. The SHA-256 of its stopped data medium equalled the input to a second QEMU process. In the second guest, `cp /c4194304 /temoin6` created a previously absent witness and `wc -c` counted it. On the second stopped volume the T4 reader remounted the same lineage, verified both graphs and compared every byte of the original, saved file and witness with their expected contents. The saved and copied files both hashed to `989a9cec2aabbbca9b9bd1a0a5733514b3d2a9a05d987a1526483d137565915f` in every cell. This copy and its verification were outside the timed save.

## Residual risks and integration decision

- One writer owns each writable lineage. Whole-head validation can reject disjoint plans. Fair admission depends on the documented scheduling assumptions. Starvation under arbitrary load and contention p99 remain open.
- Receipts belong to the live incarnation. A coherent restored image cannot establish freshness. A torn anchor can require mount refusal or explicit read-only salvage on a copy. Physical power-loss durability remains unqualified. A8 is closed.
- Guest transactions read their 4 MiB payload through a reserved readable file on the same lineage. Direct submission of 4 MiB of entirely new guest RAM data remains unqualified. The historical cp path retains its costs. The vi threshold covers this UART workload and edit pattern. Per-actor CPU/RAM in concurrent HID editing and a loaded tail-latency distribution remain deferred.
- On an already under-provisioned old volume, pinned blocks, quotas or exhausted maintenance credit may still prevent unlink. Stop new writers, reconcile tickets, freeze a copy and inspect both generations. If maintenance cannot fit, preserve the original and salvage verifiable content read-only to a newly provisioned destination. Verify that destination and assess metadata, keys, clones and snapshots separately. [Recovery procedure](../t5/reproduction.md)

**Integration recommendation.** Review T1 through T6 as one cumulative lineage. Before approved integration, compare the destination with the audited base, particularly file-v2 authority, all 48 selectors, both P9 v0.9.13 barriers and 6F/6F.1 leases. Recheck interfaces where the destination has diverged. Retain the experimental profile and its evidence. The engineering authority decides integration. A new transaction lot requires an explicit project owner decision.
