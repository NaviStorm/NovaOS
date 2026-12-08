# Native datagram sockets v1

Two NovaOS applications can exchange IPv4 and IPv6 datagrams with the peer on the private link. Qualification covers separate Rust and C++ executables, including a C11 check, on Q35 x86_64 and ArmVirt AArch64. Payloads can contain arbitrary bytes, including an empty datagram. The user-space IP service owns the transport and socket table. It uses the existing VirtIO-net driver, Ethernet v1, ARP and NDP. [Français](udp-natif.md) · [Results and reproduction](../validation/udp-natif/README.md)

## Using the SDK

The launcher grants two directional capabilities to each application. A single `nova_system::udp::Session` borrows its fresh pair for the lifetime of the grant. Serialize all calls on that instance. Each application gets a separate pair. A numeric socket handle grants no rights by itself. The lab grants one local port per holder and address family, one unicast peer and one open socket at a time per session.

| Rust operation | Input and result |
|---|---|
| `Session::new(requests, replies)` | Borrows the request-send and reply-receive capabilities. Construction is local. |
| `create(rights)` | Returns an opaque handle. Request `RX`, `TX` or both within the holder’s grant. |
| `bind(socket, local)` | Binds the exact permitted address and port on the interface. Wildcards and the other holder’s port are rejected. |
| `send_to(socket, dest, bytes)` | Sends one indivisible datagram, up to 1,472 IPv4 or 1,452 IPv6 bytes at MTU 1,500. Success confirms local transmission. |
| `recv_from(socket, out, ticks)` | Returns the source address and port together with the byte count. A zero-length result is a valid datagram. A short buffer leaves the packet queued. |
| `capabilities(socket)` | Returns rights, payload limit, FIFO capacity and occupancy, overflow drops and the last recorded service error. |
| `close(socket)` | Clears private RX and TX storage and invalidates the handle. A previously bound family remains reserved for the lifetime of that grant to discard late traffic. |
| `revoke(socket)` | Permanently surrenders the current application grant. Its authority can also withdraw both IPC roots directly. |

With `ticks = 0`, the call inspects the queue without waiting for a packet. A value from 1 to 15,000 uses the kernel’s 250 Hz timeout for data readiness. IPC copying and cancellation synchronization take additional time. A timeout disarms the read. A service-side guard uses a clock with one-second resolution and cancels a wait if this clock moves backwards.

Rust returns `Result<T, u64>`. Common errors are `BAD_ARGUMENT=3` (malformed message, address or timeout), `DENIED=5` (rights, port or peer), `LIMIT=6` (length, buffer or quota), `WOULD_BLOCK=7` (empty FIFO or neighbour resolution pending), `TIMED_OUT=8` and `REVOKED=10`. A revoked root can also return `DENIED` at the IPC boundary. RX overflow drops the incoming packet and increments the holder’s counter. The head remains queued until explicit consumption. Loss of the final consume or transmit acknowledgment leaves that operation’s outcome uncertain. Check for success before using the receive buffer. The application owns its retry policy.

The C ABI provides eight `nova_udp_v1_*` functions. Enable the SDK’s `udp-v1-ffi` feature for the linked symbols. Ports use host byte order and address bytes use network order. Zero reserved fields and unused IPv4 bytes. The session, endpoint and capability information occupy 24, 20 and 24 bytes respectively on both architectures. Pointers must reference valid, aligned, non-overlapping process-local storage. A null data pointer is allowed for an empty buffer. The C++ wrapper owns the handle, supports move construction and attempts close on destruction. Call `close` explicitly when the outcome matters. [Rust SDK](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/src/udp.rs) · [C11](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_udp_v1.h) · [C++](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_udp_v1.hpp) · [Rust application](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/user/ethernet/udp_app.rs) · [C++ application](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/tests/ethernet_v1/udp_app_b.cpp) · [C example](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/tests/ethernet_v1/udp_app_c.c)

## Transport and authority

The lab allocates ports 42001 and 42002 to the applications and 43000 to the peer. Local addresses are 192.0.2.1 and 2001:db8:1::1. Remote addresses are 192.0.2.2 and 2001:db8:1::2. The lab uses a private Unix socket pair. Each delivery checks IP and MAC addresses, the resolved neighbour, the port and the session rights. The UDP checksum covers the pseudo-header and payload. IPv4 accepts a zero checksum as omitted. IPv6 rejects it. An arithmetic checksum of zero is transmitted as 0xffff. Fragmentation and IPv6 extensions are outside this profile. UDP provides no cryptographic peer identity, delivery guarantee or ordering. [RFC 768](https://www.rfc-editor.org/rfc/rfc768) · [RFC 8200, §8.1](https://www.rfc-editor.org/rfc/rfc8200#section-8.1)

An authorized read on a bound socket can trigger ARP or NDP on its first call, including with an RX-only grant. The application can wait for the first datagram without sending data. Frames received before neighbour confirmation can be lost. The service polls Ethernet on read demand and during resolution. Between polls, receive capacity also depends on the NIC queue.

The profile budgets two RX datagrams and one TX staging buffer per holder. The driver retains its Ethernet credits. Applications receive only the two IPC capabilities. The service uses existing Ethernet PUT/TAKE or DATA transport. Revocation clears private state and rejects old handles and request sequences. Endpoint reuse is prevented for the lifetime of a grant. Boot-to-boot isolation relies on a fresh private lab link.

## IPC v1 contract

Each message occupies 40 to 128 bytes. Bytes 0–1 are `UD`, byte 2 is the version, 3 the operation, 4 the status and 5 the address family (0, 4 or 6). Offsets 6, 8, 16, 32 and 34 hold the port (u16), handle (u64), address (16 bytes), value (u16) and offset (u16). Integers are little-endian. Reserved bytes 36–39 must be zero. Up to 88 payload bytes follow. IPC tags strictly increase on each channel. The recipient checks the version, operation-specific shape and handle. TX chunks must be contiguous and complete before publication. [Twelve IPC operations](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/udp.rs) · [Interface register](../registre-abi.md)

The profile requires explicit service startup and delegation of two channels. Public service discovery, ephemeral port allocation and physical network interfaces remain outside qualification. The existing 48 ABI selectors and driver permissions apply.
