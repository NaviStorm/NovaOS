# Cross-component public contract · English

This contract covers every public interface in the ecosystem, including interfaces between third-party drivers and services. The register identifies each function’s provider and maturity. Proposed entries describe design requirements. Only the project owner (MOA) may grant an exception. [Français](contrat.fr.md) · [Register](registre.csv)

## Boundaries and authorities

| Layer | Owner and contract |
|---|---|
| Kernel gate | The v1 TOML register owns the 48 selectors, registers, status values, return values and layouts. The kernel verifies local capability, rights, version, size and the entire address range before copying. Hardware operations require their broker. |
| IPC | Each protocol owns a family ID, version, operations and statuses. Messages specify their byte representation and cross the boundary without local pointers. Shipped formats retain their bytes and bounds. |
| Services and drivers | An inventory service may publish a redacted view. Isolated drivers provide samples and units. The responsible authority rechecks mutations at effect time. Read, subscribe, control and delegate may each require a distinct right. |
| Public library | Exported functions use the C ABI for the target ISA. The library negotiates with services, checks arguments and releases loans. The existing source-level Rust SDK keeps its own qualification scope. |
| SDKs and applications | C headers, link library, safe Rust wrappers, C++ RAII wrappers, examples and a per-architecture symbol manifest. Applications declare requirements and handle unavailability both at startup and during operations. |

A CPU load query starts with an observation handle, goes through the metrics service and reaches the authorized source. The client receives only the delegated scope and precision. Subscriptions retain that scope across ownership changes. Revocation closes the stream and invalidates derived rights. [Native gate](../../abi/syscalls.toml) · [IPC](../ipc-security.md)

## Requests, measurements and events

- Discover versions and features through a handle. Select the highest common version within both accepted ranges, check mandatory features and explicitly refuse when no match exists. Discovery grants no rights. Avoid disclosing confidential data through enumeration and aggregate counters.
- Use opaque pagination cursors bound to scope, generation and snapshot. Concurrent addition or removal either restarts at a new generation or continues a documented snapshot. IDs can be sparse or reused after re-incarnation. Never size a table by the largest hardware ID.
- Each sample states units, scope, source, window, clock, applicable precision and measured or estimated provenance. Distinguish unavailable, unsupported, unknown, stale and denied. Cumulative counters report width and reset epoch. Compute rates between compatible samples. Zero remains a valid measurement.
- Synchronous calls state blocking behavior and monotonic deadline. Async operations return an opaque instance-bound ticket. Specify commitment point, ordering, idempotence, backpressure and collection rights. Cancellation acknowledged before commitment precludes the effect. After commitment, reconcile using the receipt. Timeouts with uncertain effects preclude automatic retry of a mutation.
- Specify queue bounds, arming, sequence numbers, coalescing, loss markers and snapshot recovery for each subscription. Document the race between initial read and subscribe. A proposed pattern opens a stream at the snapshot sequence, retains following events and refreshes after a gap. A full queue must not stall a privileged producer.
- Native and service status codes retain their namespaces and values. Bindings preserve unknown numeric causes, their origin and their final, transient or uncertain character. Localized text is separate from stable codes. Document error precedence to avoid unauthorized presence probes.

## C ABI and ownership

The proposed library profile uses ELF64 little-endian, LP64, System V AMD64 on x86_64 and base AAPCS64 on AArch64. Ordinary x86_64 functions pass the first six integer arguments in RDI, RSI, RDX, RCX, R8 and R9, with scalar results in RAX. AArch64 passes the first eight in x0–x7 and returns scalar results in x0. Keep 16-byte stack alignment according to the psABI (RSP+8 is aligned at ordinary AMD64 function entry). Preserve callee-saved registers. The baseline avoids vector calling variants, varargs and public structure returns by value. Build x86_64 without a red zone per the NovaOS SDK. Kernel calls retain their separate three-word convention. [AMD64 psABI](https://gitlab.com/x86-psABIs/x86-64-ABI) · [AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst) · [Distributed SDK](../sdk-rust-v0.20.0.md)

Export stable prefixed and versioned C names. Use fixed-width integers, opaque handles and buffer/length pairs. Specify nullability, alignment, UTF-8 encoding, byte order and valid ranges. FFI pointers are valid only in the client address space. State required and produced byte counts and output state after each error. Provider-owned allocations require a matching release function from that provider. Define whether a borrow expires on return, next use or handle closure. Concurrent close retains outstanding operations until reconciliation. Test double close and stale generations.

A callback specifies its ABI, executing thread, reentrancy, ordering, context lifetime and unsubscribe barrier. Forbid C++/Rust unwinding across C, and calls into user code under an internal lock. In-flight callbacks retain their context until closure completes. C++ wrappers use move-only ownership. Rust wrappers expose borrowing rules and review Send and Sync individually. Keep Rust enums, Vec, String, trait objects, C++ exceptions, STL and private allocators out of the public representation. Future Swift, Python, Go and Zig bindings call the same facade. CPython remains scheduled after the first stable release.

### SDK distribution

Prepare a self-contained versioned package containing `include/nova/` (headers), `lib/<isa>/` (link library and startup), generated low-level Rust definitions, safe crate, convenience C++ headers, examples, license and hash manifest. Provide tested target, panic, exception and alignment options, ELF link script and toolchain versions. Extraction must suffice for offline builds. Package, C ABI, syscall ABI and service protocols have independent versions. The manifest must identify compatible combinations explicitly.

One implementation per contract owns negotiation, error decoding and right acquisition. Rust and C++ wrappers may express ownership and waiting differently. They preserve the same capabilities, commitment points and uncertain outcomes. A static library supports the existing loader. Freeze the IPC dialogue compiled into any old static binary as well. With every stable release, retain a client for each language and ISA built from the archive, its rights manifest and expected traces. Execute that same binary and scenario on the next release.

## Security and scalability

The compatibility libraries run in userspace and consume only public native APIs with the caller’s capabilities. Record per-symbol differences in rights, behavior and representation. Qualify demand loading, shared code pages and first-use cost separately. [External catalogue](catalogue/README.en.md)

The historic process observation restriction (“PROCESS_OBSERVE” in the mandate) applies to `terminal::PROCESS_SAMPLE`, 0x10045. The main launcher thread requires `OBSERVE_SESSION`. Index 0 selects the caller; index 1 selects its child while covered by the wait right. An absent child returns 0 without copying. Success returns 1 and writes three little-endian u64 values in 24 bytes (PID, alive flag and private 4 KiB pages). A displayed PID, a different session or an affinity request confers no additional authority. Future system-wide observation requires separate authority and a MOA decision. [Contract and errors](../abi.md#observation-de-la-session-depuis-v0163)

CPU withdrawal serializes topology updates, retains at least one operational CPU and checks affinity, ISA, extended state and valid destinations. Stop admitting new work, migrate tasks, timers, interrupts and local resources. Wait for acknowledgements from owners and the CPU. Publish the new state and generation only at completion. Refuse when pinned work, an IRQ, a hardware lease or a context cannot migrate. Abort must preserve or restore an observable safe state. Uncertain completion prevents reassignment. Test simultaneous removals, the last CPU, SMT and bringing a CPU back online.

Discover resources and allocate proportionally. Check additions, multiplications, narrowing conversions and alignment. Document hardware, normative, implementation, administrative and tested bounds separately. Allow pagination and evolution of address and counter widths. Include small systems and sparse spaces in acceptance. Session, queue and telemetry quotas are explicit and justified. The pre-stable target of 1,024 CPUs is a minimum qualification threshold. [Permanent rules](../principes-extensibilite.md)

## Binary compatibility and deprecation

Starting with pre-stable v0.30.0, each native application distributed for the frozen public ABI must continue to run without rebuilding on subsequent releases for its architecture, within its contract and granted rights. Freeze symbol names and versions, C calling conventions, types, alignment, enum and error values, ownership, observable ordering, error behavior, protocols and libraries. Preserve paths used by static binaries and their old protocols. If shared libraries are admitted later, retain major name/SONAME, symbols and version resolution. The current reference loader distributes static ELF files. A loader change requires its own acceptance tests.

Add new functions and operations under new IDs. Extensible structures carry size and version, accept documented older prefixes and initialize optional fields to compatible defaults. Never read beyond the declared size. Specify treatment of unknown flags, mandatory extensions and overflow. Retain old symbols or adapters when new semantics require a new interface. Run frozen, hashed executables from every stable release on both ISAs using their historical rights. Include error paths and communication with updated servers. A rebuild cannot establish that property.

Published deprecation keeps an API functional for **at least 24 calendar months** from the public bilingual announcement. Record date, last supported version, prospective removal date or version, replacement, FR/EN migration guides, notification channels and decision. After the interval, source-level retirement may be reviewed. Existing binaries keep their contract, for example through a compatibility adapter. Elapsed time alone never authorizes a break. Any exception, including for a critical vulnerability, requires justification, affected-binary analysis, explicit MOA decision, FR/EN advisory and migration tracking. Never reuse retired IDs.
