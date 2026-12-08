# Native TCP stream sockets v1

Two NovaOS processes can open and accept IPv4 or IPv6 connections on the private QEMU link. They share the existing user-space IP service, ARP/NDP cache, Ethernet v1 port and VirtIO-net driver. The launcher selects stream mode with `tcp-lab`. UDP retains a separate launch profile. [Français](tcp-natif.md) · [Qualification and captures](../validation/tcp-natif/README.md)

## Using the SDKs

The launcher gives each application two directional IPC capabilities. Create one SDK session for that pair and serialize its calls. Each handle belongs to its originating session. Its grant identifies the permitted ports and peers. The lab connection quota reserves buffer space on admission.

| Operation | Contract |
|---|---|
| `Session::new`, C/C++ `init` | Borrows both IPC endpoints for the lifetime of the session. |
| `socket`, `bind` | Creates a handle with RX, TX or both and binds an exact local address and port. A second root socket returns `LIMIT` under the measured profile. |
| `listen`, `accept` | Listening requires RX. After the handshake, accept returns a distinct child handle and the remote address and port. Earlier attempts return `WOULD_BLOCK`. |
| `connect` | Starts an active open with TX. Wait for `WRITABLE` or `TERMINAL` and inspect the state. Local admission precedes network establishment. |
| `send`, `recv` | Transfers a prefix of 1 to 88 bytes per request. Advance by the actual byte count. Receive returns zero after delivery of all bytes preceding FIN. An open, empty queue returns `WOULD_BLOCK`. |
| `wait` | Observes read, write, accept or terminal readiness. Zero ticks polls immediately. The maximum readiness wait is 15,000 ticks at 250 Hz. Expiration preserves data and pending connections. |
| `shutdown` | Finishes the sending half. The service sends queued bytes followed by FIN. Reads remain available. |
| `close` | Invalidates the handle. Closing an established stream with unread input sends RST. Closing a listener preserves an already accepted child. |
| `status` | Returns state, rights, last recorded request error, retransmission timeout in seconds and retransmission count. Bound and listening states are 256 and 257. |
| `revoke` | Invalidates handles and discards this grant’s state. Its supervisor can independently withdraw both IPC roots. Other sessions continue. |

Rust returns `Result<T, u64>`. C11 and C++ return zero on success and place results in output parameters. A successful write confirms local acceptance of the reported prefix. TCP acknowledgement and remote application processing occur later. Losing an IPC send response leaves uncertainty about the accepted prefix. An unconditional retry can duplicate application bytes. Timeouts apply to IPC waits. Sending the request, scheduling and discarding an older response can add latency. [Rust SDK](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/src/tcp.rs) · [C11 header](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_tcp_v1.h) · [C++ SDK](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_tcp_v1.hpp)

Common results include `BAD_ARGUMENT=3`, `DENIED=5`, `LIMIT=6`, `WOULD_BLOCK=7`, `TIMED_OUT=8`, `REVOKED=10` and `REFUSED=12`. Revoking a capability can also produce `DENIED` at the kernel IPC boundary. Socket status distinguishes reset, network timeout, half-close and TIME-WAIT. The C11 example preserves the accepted prefix across a later timeout. [Rust client](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/user/ethernet/tcp_app.rs) · [C11 writer](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/tests/ethernet_v1/tcp_client_c.c) · [C++ server](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/tests/ethernet_v1/tcp_app_b.cpp)

## Transport and isolation

The engine tracks modulo-2³² sequence numbers, cumulative acknowledgements, out-of-order bytes, advertised windows and closure in either direction. It honours the peer MSS and permits one outstanding data segment per connection. RTT samples from segments sent once feed a seconds-resolution timer with exponential backoff and a 60-second ceiling. Six unsuccessful retries terminate the connection. A zero window triggers a probe. FIN-WAIT-2 and TIME-WAIT expire after 120 seconds. The session authority also imposes a 120-second quiet period before reuse of a released route in the same address family. [Engine](../../user/ethernet/tcp_stream.rs) · [TCP](https://www.rfc-editor.org/rfc/rfc9293) · [Retransmission timer](https://www.rfc-editor.org/rfc/rfc6298)

A connection whose neighbour remains absent or outside its grant for 30 seconds times out, including before its first SYN. Each other connection retains its own timers.

Only the `tcp-lab` TX profile admits IP protocol 6. The guard checks the four-tuple, MACs, lengths and applicable IP/TCP checksums before transmission. Receive is tied to the ARP/NDP-confirmed neighbour and port owner. Applications borrow only their channels. The DMA leases, interrupts, Ethernet port and 48 selectors retain their existing authorities. The qualified link uses a private Unix socket pair. [TX guard](../../kernel/src/hardware/block/net_trames/v1.rs) · [Session authority](../../user/ethernet/tcp_session.rs)

The lab routes are 192.0.2.1 ↔ 192.0.2.2 and 2001:db8:1::1 ↔ 2001:db8:1::2. Local ports 42101 and 42102 belong to different principals. The granted remote port is 43100. Each lab grant reserves one connection or pending child, 768 bytes per direction and out-of-order tracking. Duplicate SYNs reuse the existing state. Each active or passive open derives an ISN from two successful samples of the profile’s randomness source. On x86 the service checks CPUID for RDRAND. On Arm the harness explicitly admits FEAT_RNG for the QEMU max CPU. An Arm build without admission refuses to open. Missing samples or two identical samples also cause refusal. The host and its entropy source belong to the lab trust boundary.

The v1 IPC contract uses the existing bounded envelope, a distinct `TC` discriminator and twelve operations. Tags increase for each request on the principal’s channel. The service checks message shape, grant, handle and state. A newer ticket disarms its predecessor’s wait. [IPC contract](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/tcp.rs) · [Registry](../registre-abi.md)

Window scaling, SACK and timestamps are not negotiated. The decoder validates these offers on SYN and supports MSS. URG, ECN, fragmentation, IPv6 extensions, simultaneous open and ephemeral ports are outside the profile. Timeouts use the lab UTC clock and reject an observed rollback. The single-segment congestion window limits throughput. The evidence covers experimental sockets on a private link. Internet qualification, heavy-load resilience, connection tuple reuse across restarts, cryptographic peer authentication and physical machines remain open.
