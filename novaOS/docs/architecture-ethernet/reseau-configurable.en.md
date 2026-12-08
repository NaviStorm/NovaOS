# Configurable networking and netctl

Under the QEMU `net-config-lab` profile, an application discovers its network service at launch. The native `nsh` terminal displays interface addresses, installs routes and reads back the resulting configuration in the same session. Two independent test applications use TCP and UDP concurrently on the service. [Français](reseau-configurable.md) · [Qualification, reproduction and captures](../validation/reseau-configurable/README.en.md)

## Terminal commands

| Command | Result |
|---|---|
| `netctl show` | Display the interface, active IPv4 and IPv6 addresses, prefixes and generation. |
| `netctl route show` | List directly connected prefixes and static routes with their gateways. |
| `netctl address set 192.0.2.4/29` | Change the IPv4 address and update the connected route. |
| `netctl address set 2001:db8:1::4/125` | Change the IPv6 address and prefix. |
| `netctl route add 198.51.100.0/24 via 192.0.2.3` | Install or replace the route for this prefix. |
| `netctl route add 2001:db8:2::/64 via 2001:db8:1::3` | Install the IPv6 route. |
| `netctl route del 198.51.100.0/24` | Remove the IPv4 route from this profile. |
| `man netctl`, `netctl --help`, `netctl --version` | Read command documentation in the shell language. |

The delegation covers `net1`. Changes live in the service until it closes. The evidence archive includes both Q35 and ArmVirt nsh transcripts. Historical profiles and file commands in nsh have separate launch requirements. [Command](../../../components/shell/netctl_command.rs) · [Running your own commands](../validation/reseau-configurable/README.en.md)

## Service and capabilities

The launcher gives each process two directional IPC capabilities. The SDK reads its NCFG v1 descriptor and queries the service. The service identifies the caller from the channels. A request cannot name another principal. Configuration, UDP v1 datagrams and TCP v1 streams share this application lane. VirtIO-net, Ethernet v1, credits and DMA mediation retain their respective owners. [Rust discovery](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/src/network.rs) · [Wire contract](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/net_config.rs)

| Right | Operations |
|---|---|
| OBSERVE (1) | Read interface state and enumerate routes at the requested generation. |
| CONFIGURE (2) | Stage private changes, validate them together, publish or abort. |
| LISTEN (4) | Request UDP reception or TCP listening on an admitted port. |
| TRANSMIT (8) | Request UDP transmission or an active TCP connection to an admitted peer. |

`DISCOVER` returns session rights and the current generation. `BOUND_PORT` returns the caller’s bound TCP (6) or UDP (17) port. `CLOSE` ends the session, revokes its sockets and discards its draft. Individual sockets use their own close operation. Other principals retain their channels. The terminal profile grants OBSERVE and CONFIGURE to nsh and OBSERVE to the witness. The two data profiles exercise B with and without observation rights. [Authority](../../user/ethernet/config_service.rs) · [Multiplexing](../../user/ethernet/config_hub.rs)

## Configuration and routing

Each netctl mutation begins a draft at the observed generation, stages a change and commits. An application may group multiple changes between BEGIN and COMMIT. The service validates addresses, address families, canonical prefixes, on-link next hops, rights and the route budget. It compares generations at publication. A live socket or a closing stream defers a commit. An accepted update clears the old generation’s ARP/NDP neighbors and pending requests before further use. The shell aborts its draft after a refusal. [Routing table and longest-prefix lookup](../../user/ethernet/routing.rs)

| Lab resource | IPv4 | IPv6 |
|---|---|---|
| Initial and alternate local address | 192.0.2.1 or 192.0.2.4, /29 | 2001:db8:1::1 or ::4, /125 |
| Direct peer and gateway | 192.0.2.2 and 192.0.2.3 | 2001:db8:1::2 and 2001:db8:1::3 |
| Authorized routed peer | 198.51.100.2 | 2001:db8:2::2 |
| Delegated static prefix | 198.51.100.0/24 | 2001:db8:2::/64 |

An admitted prefix does not delegate every host within it. The service checks the final peer and next-hop MAC. The lab router’s two links use private Unix sockets. The routed application runs in another process. Delegations cover remote ports 43000/UDP and 43100/TCP and the respective principals’ fixed local ports 42001/42002 (UDP) and 42101/42102 (TCP).

Binding port zero reserves an ephemeral port per local address and transport. The allocator receives its bounds at construction. **49152–49167 is the range delegated by this lab.** Host tests also exercise a range starting at 30000 and wraparound at 65535. A port below 1024 requires an explicit privilege which the lab does not grant. Exposed tuples have a 120-second reuse delay in this profile. A TCP port released before exposure can be assigned again immediately. [Port ownership and allocation](../../user/ethernet/port_pool.rs)

## SDKs and errors

In Rust enable the `network-v1` Cargo feature of `nova-system`. Call `network::Session::from_launch()`, then `request(Frame::new(Op::Interface4))`. Pass the capacities from `channels()` to `udp::Session::new` or `tcp::Session::new`. Enable `udp-v1-ffi` and `tcp-v1-ffi` for the corresponding C transport APIs. In C11 open with `nova_net_v1_discover`, construct a request with `nova_net_v1_message` and call `nova_net_v1_request`. In C++, `nova::network::session` provides `discover`, `request` and `channels`. [Read-only Rust client](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/user/ethernet/config_observer.rs) · [Rust socket client](../../user/ethernet/config_app.rs) · [C11 example](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/tests/ethernet_v1/config_client.c) · [C++ example](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/tests/ethernet_v1/config_client.hpp) · [C11 header](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_net_v1.h) · [C++ header](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_net_v1.hpp)

NCFG uses a 64-byte frame. Multibyte control words are little-endian. IP addresses use network byte order. Reserved bytes must be zero. The generated registry lists all twelve service operations and the kernel selectors separately. Each outstanding call owns the lane until its response or timeout. The SDK shares request numbers across the three protocols in a process and discards stale responses. [ABI registry](../registre-abi.md) · [Public API registry](../api-publiques/registre.csv)

Rust `Frame` methods encode, decode and validate control messages locally. The C helpers `nova_net_v1_message`, `nova_net_v1_generation` and `nova_net_v1_value` construct a frame and read its fields. In C++, `native_handle()` borrows the C descriptor for the lifetime of its owning session. These local operations preserve the caller’s rights.

| Status | Interpretation |
|---|---|
| BAD_ARGUMENT (3) | Invalid frame, operation, address or prefix. |
| DENIED (5) | Insufficient delegation for the interface, route, port, operation or peer. |
| LIMIT (6) | Port, route, socket or correlation-number budget exhausted. |
| WOULD_BLOCK (7) | Live socket at commit, concurrent request or pending transport progress. |
| TIMED_OUT (8) | IPC or transport wait expired. Read the generation again after a lost commit reply. |
| REVOKED (10) | Stale capability, handle or generation. Read current state using a valid delegation before a new update. |
| REFUSED (12) | Incompatible state, occupied resource or missing draft. |

This profile qualifies one NIC, two principals and, per principal, one UDP socket and one TCP lane supporting a listener and an accepted connection. The lab provisions eight static routes and 32 tuple reservations. These budgets and implementation limits are distinct from the protocol port space. Supporting additional callers and concurrent connections requires tables sized for delegated resources. Qualification covers static configuration under QEMU. Physical admission A8 remains closed.

### Observing the Q35 hardware port

On the qualified 82574L service, `netctl port` queries the session's port. The Rust SDK exposes `Session::port_status(generation)`. The call requires delegated channels and OBSERVE. The command discovers the generation before reading. Speed and duplex were sampled when the link opened. RX counts frames received by the port and TX counts completed transmissions in this incarnation. Reading preserves both counters. A stale generation returns REVOKED. An observer attempting configuration receives DENIED. Other service implementations may reject the operation.

NCFG v1 retains its 64-byte header. A successful operation 13 appends 24 little-endian bytes. Bytes 0–1 contain speed in Mbit/s, byte 2 contains duplex (0 or 1), bytes 3–7 are zero, and bytes 8–15 and 16–23 contain RX and TX respectively. The service enforces capabilities and the SDK validates length and generation. Errors use the existing header. Qualification covers Rust, the bilingual command and its use from nsh. [Evidence and limitations](../validation/vtd-mmio-physique/README.en.md)
