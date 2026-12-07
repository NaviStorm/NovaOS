# Partial pipe reads — OD shared change, outside main

[Français](ipc-pipes-partiels.fr.md). Thierry explicitly authorized partial reads retaining the unread suffix, an OD FR/EN documentation route without business capabilities or P9 writes, preservation of existing contracts, and a separate shared commit. Specific kernel qualification and MOE approval remain prerequisites for integration. NovaFS, rights, static roles, physical boot, Ethernet and NovaAuth R2 are unchanged.

## Additive contract

`IPC_PIPE_READ = 0x1003c` uses native ABI v1, with three arguments `channel, address, 184`, on both ISAs. RECEIVE on a dedicated pipe is required; ordinary IPC endpoints return DENIED. Reserved selectors 0x1002a, 0x1002b and 0x1002e..0x1003a remain reserved. Existing structures, return values and operations retain their contracts.

The descriptor is ReceiveV1, 184 bytes, aligned to 8, fully writable. version=1, size=184, reserved=0. **Only for the new selector**, options is the requested capacity, 1..128 bytes, with no flag bits. timeout ranges from 0 to 15,000, as for IPC_RECEIVE. Invalid capacity, size, version, range, deadline and reserved fields retain their corresponding native errors. An invalid output never consumes input.

Data returns `(OK,1)`, kind=1, len between 1 and capacity, tag/handle/aux=0 and zero padding. The unread suffix stays at the head with its original ordering rank. EOF returns `(OK,2)`, kind=2, len/tag/handle=0, aux=1 and a zero payload, only after draining and writer closure. An empty open pipe waits or returns WOULD_BLOCK according to timeout. Revocation, cancellation, closure and expiration remain distinct errors, never EOF. A raw zero-length or nonzero-tag message is rejected without consumption; ordinary pipe clients do not produce these messages.

A partially read deposit stays in its current slot. A partially received synchronous offer is fully admitted: its prefix is delivered and its suffix is retained in a dedicated channel slot. The writer receives the original full length; there is no falsely successful short transfer. Later cancellation cannot discard admitted bytes. Historical IPC_RECEIVE can drain the suffix before subsequent messages. Revocation and reader closure retain their capability effects; endpoint destruction releases resources.

## Bounds and compatibility

The 128-byte frame size follows the v1 binary contract. A suffix contains at most 127 bytes. Existing eight deposit slots and capability/wait quotas remain unchanged. The new operation uses one bounded suffix slot per pipe: at most eight deposits plus one suffix from a synchronous offer. It fits in the already provisioned Endpoint page, with no allocation per read. Ordering and sequence overflow checks count the retained suffix as occupied state. Evolving these implementation bounds requires quota and exhaustion qualification, never silent growth.

`process::pipe_read` and `Launch::read_stdin` retain their historical contracts. `process::pipe_read_partial`, `Launch::read_stdin_partial` and `Launch::with_input_partial` are additive entry points. On an older kernel UNKNOWN_CALL is propagated; no fallback silently consumes a full frame. File access through with_input_partial uses exactly the same delegation and path as with_input.

Library example, compiled by the OD adapter:

```rust
fn prefix(launch: &nova_exec_client::Launch<'_>) -> nova_cli::runtime::Result<usize> {
    let mut bytes = [0; 3];
    launch.read_stdin_partial(&mut bytes)
}
```

No existing operation is deprecated or removed, and no selector is recycled. The public 24-month compatibility period is not shortened. The extension stays on the OD branch pending integration approval; it is not promised on earlier kernels.

## Documentation without business authority

The shared catalogue exposes OD without a Program variant. `nsh` handles documentation before capability selection or P9 access; `man od` uses the existing catalogue and pager. The shared OD parser determines --help, --version, -- and preceding-error priorities. Help and version report the actual OD/NovaOS 0.24.0/MIT identity; the manual is the port's original document. The shared BCP47 validator selects French only for a valid primary language fr, English otherwise. The native terminal requires UTF-8: an option diagnostic containing an isolated UTF-8 byte is displayed with explicit replacement, without claiming arbitrary POSIX byte-stream equivalence.

## Reproduction and evidence

`livraison-od-0240/tests-shared.sh` exercises the real client facade, sentinels, 256 buffer capacities, errors and absence of fallback, the full catalogue, both languages, option priorities, historical ABI registry and NXEXEC01 decoder. Kernel probes in `ipc/probes/pipe.rs` run in actual EL0/CPL3: deposits, blocked offers, suffixes, ordering, legacy receivers, EOF, invalid capacity/range, a page removed while waiting, revocation, rejection of ordinary endpoints and memory restitution. The full IPC suite retains other families and clients.

`qualification-shared.py` uses OS-build and the common lock, one inactive variable-store copy per ISA, PK/KEK/db/dbx checks before and after each boot, and the existing audited lab loader changes disabling Limine variable writes. Temporary ISOs and store copies are removed after their processes stop, including failure paths. No physical firmware is used. Observed results and harness failures remain distinct; compilation or host witnesses do not establish native execution.
