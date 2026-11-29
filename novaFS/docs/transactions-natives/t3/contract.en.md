# Experimental T3 NovaFS service contract

[Français](contrat.md) · [Report](report.en.md) · [Wire definition](../../../../novaOS/abi/file_tx.rs) · [Rust reference](../../../../novaOS/docs/api-publiques/fiches/storage/transactions/en.toml)

## Lifetime and authority

One user-space service holds the block lease for one writable P9 lineage. Its event loop owns the arbiter. The admitted endpoint pair identifies the principal. The session number in a request must match this pair. HELLO returns the 32-byte kernel-issued service instance identity. ID_NEW binds a monotonically increasing ticket, one decision credit and the full starting head to that instance and principal. Repeating ID_NEW before BEGIN returns the issued ticket. Keep the ticket before sending mutations.

The service resolves session-local handles into P9 object identities and follows ancestors to the root. Different keys naming one object can conflict. A directory reservation covers the complete subtree including absent names, metadata and enumeration predicates. Removal checks pinned handles. A private plan that makes the parent binding ambiguous requires fresh admission. An exclusive ancestor reservation cannot grant file write rights. Restricted delegated views continue using their allowed file-v2 operations and cannot negotiate explicit transactions.

Removing a pinned object returns REPLAN and releases the entire reservation set. The holder may reapply after the handle closes. The portable plan allows 64 CoW pages, including at most 17 simultaneous private data pages.

## Wire operations

Each request occupies 128 bytes on the existing IPC path. All integers are little endian. Bytes 0–7 carry file-v2 version 2, opcode 29, suboperation, status (zero on request), two-byte body size, extension version 1 and a reserved zero byte. The session starts at 8, ticket at 16, two u64 arguments at 24 and 32, instance identity at 40 and up to 56 body bytes at 72. Request padding and unused fields are zero. A successful ticket response returns the state at 24. A confirmed commit includes the generation at 32 and its complete 48-byte P9 reference in the body.

| Call | Arguments and effect |
|---|---|
| HELLO, ID_NEW, BEGIN | Negotiate on a mounted session with zero instance bytes in HELLO. ID_NEW issues a ticket. BEGIN opens declarations. |
| DECLARE | First argument is the local handle key. Second contains the exclusive bit (1) and subtree bit (2). Files accept S or X. Directories require the subtree bit. |
| RESERVE, QUERY | The complete set is admitted atomically. WAITING holds its queue rank and zero reservations. QUERY reports the state without resubmitting the mutation. |
| READ, WRITE | Arguments are a sequence starting at 1 and a file handle. Body contains a u64 offset followed by a u8 read count (0–56) or 1–48 write bytes. Reads see earlier private changes. |
| CREATE, MKDIR, REMOVE_FILE, REMOVE_DIR | Sequence and parent handle. The body is a single UTF-8 name fitting the 56-byte payload. Empty, dot, dot-dot, slash and control characters are rejected. |
| RENAME_FREE | Sequence and source parent handle. The body contains the destination parent handle (u64), source name length (u8), then both names. The destination must be free. |
| PREPARE | Revalidate rights, pinned objects and the head, rebuild the private T2 plan and enter READY. The holder can still abort. |
| COMMIT | Requires READY and repeats validation. The sole writer publishes dependencies, F1, one anchor and F2. A no-effect batch can retain the head. Duplicate confirmed commits return the retained receipt. |
| ABORT, ACK | ABORT releases a private plan before commitment. ACK matches the complete receipt for a committed ticket or an empty body for abort/conflict. After collection QUERY returns HISTORY. |

A numbered operation can be repeated with identical bytes while its private result is retained in ACTIVE. A substituted operation or a sequence gap is rejected. Late extension or S→X conversion after RESERVE requires abort and readmission. A change to any object in the lineage can make the complete head stale. Once publishing, the service finishes its own decision independently of the client.

## Credits, limits and errors

The profile budgets 16 decision slots, 8 per principal, one live ticket per principal, 32 declarations and 64 private actions per ticket. Entries allocate on demand. Sixty-four writes at 48 bytes each carry up to 3,072 payload bytes. The T2 plan budgets also apply. Admission and staging enforce budgets before publication. A reservation lease uses service turns (default 4,096). QUERY renews a waiting ticket. A competing reservation gives a previously staged file-v2 transfer up to 2,048 turns to finish or discard. Expiry retires the staging handle so late SYNC fails. Time in turns depends on scheduler and device progress.

| Status | Interpretation and response |
|---|---|
| 3, 5, 6, 13 | Invalid request, insufficient authority, profile limit, memory exhaustion. Check QUERY for an open ticket. |
| 20, 23, 24, 25 | Missing object, insufficient space, busy, unsupported extension. A legacy uploader may have to complete first. |
| 31 STALE, 32 REPLAN | Query and acknowledge the conflict or abort. Submit the entire declaration on a new ticket. |
| 22 UNCERTAIN, 33 HISTORY | Keep the ticket. QUERY on the original session may resolve an accepted commit. A missing receipt, an acknowledged decision, client closure or a different incarnation cannot establish an abort. |
| 21 CORRUPT, 26 IO | The service may freeze lineage mutations. An anchor that may have been submitted requires independent reconciliation. |

Rust provides `Session::transactions` and handles bound to session and incarnation. The C11 session borrows the exclusive endpoint pair, retains its own cursor and uses a 128-byte reply and a caller-retained ticket. Do not copy a mounted cursor or share the pair without serializing access. The C++20 wrapper is noncopyable and its destructor performs no implicit publication. Reconcile asynchronous C PREPARE or COMMIT by querying the same ticket. A transport error does not establish a decision. Unnegotiated clients use file-v2. The decision register disappears with the instance. A consistent whole-volume rollback may be locally undetectable. Durable external freshness requires separate approval.

[C11 header](../../../../novaOS/libs/nova-system/include/novafs_t3.h) · [C++20 wrapper](../../../../novaOS/libs/nova-system/include/novafs_t3.hpp) · [Compiled Rust example](../../../../novaOS/docs/api-publiques/fiches/storage/transactions/exemple.rs)

### Experimental language bindings

| Binding | Operations and ownership |
|---|---|
| Rust | `Session::transactions` borrows a mounted session. `Transactions` issues tickets, declares handles, reserves, reads, writes, prepares, commits and queries. Use `call` for the remaining documented suboperations. |
| C11 | `nf_t3_mount` negotiates the pair. `nf_t3_open` and `nf_t3_close` manage handles. `nf_t3_id_new` returns the ticket. `nf_t3_call` dispatches the identified operation and copies the reply. `nf_t3_submit_prepare` and `nf_t3_submit_commit` submit asynchronously. Pointers must denote valid, correctly aligned, disjoint ranges for their types. |
| C++20 | `novafs::experimental::transaction` borrows the C session. `issue()` obtains a ticket, `ticket()` exposes it to its holder and `call()` returns a status code. Retain the ticket to reconcile an asynchronous submission. |

The C and C++ examples are compiled, linked and executed together in a separate guest process. The Rust shell also publishes and reconciles the batch. [C11 witness](../../../../novaOS/tests/novafs_t3/reader.c) · [C++20 witness](../../../../novaOS/tests/novafs_t3/reader.cpp)
