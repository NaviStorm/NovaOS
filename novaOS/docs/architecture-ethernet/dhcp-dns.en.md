# Automatic network configuration and DNS resolution

The private `net-auto-lab` profile configures interface 1 of the existing IP service on Q35 and ArmVirt. The `nsh` terminal and a second application have independent IPC channels. Resolution returns an address and its TTL. An answer grants no transmission right to that address. [Français](dhcp-dns.md) · [Qualification and captures](../validation/dhcp-dns/README.en.md)

## Commands

| Command | Result |
|---|---|
| `netctl show`, `netctl route show` | Addresses, prefixes, static or DHCP origin, generation and effective routes. |
| `netctl lease 4`, `netctl lease 6` | Phase, address, remaining usable lifetime, time to T1 and T2 in seconds. |
| `netctl renew 4`, `netctl release 6` | Starts the operation. Read the lease to see its outcome. Both commands accept 4 and 6. |
| `netctl prefix 6` | Delegated IA_PD prefix and remaining lifetime of the combined configuration. |
| `netctl dns show` | Ordered name servers, their source, or an explicit empty-list message. |
| `netctl dns set 192.0.2.2 2001:db8:1::2` | Validates and replaces the whole list. Rejected input leaves the previous list in effect. |
| `netctl dns auto` | Uses the servers supplied by current leases. |
| `resolve node.test A`, `netctl resolve node.test AAAA` | First address of the requested type and remaining TTL. The query type is independent of the transport family. |

`man netctl`, `man resolve`, `--help` and `--version` use the terminal language. Local release restores the original static configuration for that family. Release both families before manually editing addresses or routes in this profile.

## Leases and link policy

The user IP service sends and receives through Ethernet v1 and the existing UDP codec. The VirtIO-net driver retains hardware authority. Ethernet and the kernel transmission guard validate the same envelope before publication. The launcher grants OBSERVE, CONFIGURE and RESOLVE to the shell, and OBSERVE and RESOLVE to the second application. Both use only their delegated IPC channels. The kernel retains its 48 selectors.

NCFG v1 replies to INTERFACE4 and INTERFACE6 return the address, origin and generation together. The `value` field is 0 for a static address and 1 for an active lease. OBSERVE authorizes this read.

- **IPv4.** DISCOVER, OFFER, REQUEST and ACK lead to a lease. T1 starts unicast renewal and T2 starts broadcast rebinding. The client handles an identified NAK, expiry and RELEASE. It checks the server, transaction, MAC, cookie, option lengths and duplicate options. The admitted mask is /29. The lab offers .1 and .4 on 192.0.2.0/29. Option 121 takes precedence over option 3. The only admitted routed destination is 198.51.100.0/24 via 192.0.2.3. A router in option 3 grants only this policy-approved route. [DHCPv4](https://www.rfc-editor.org/rfc/rfc2131.html) · [Classless routes](https://www.rfc-editor.org/rfc/rfc3442.html)
- **IPv6.** SOLICIT, ADVERTISE, REQUEST, REPLY, RENEW, REBIND and RELEASE run on the private link using `ff02::1:2` and ports 546/547. The client checks the on-link server address, client DUID, selected server DUID, XID and IAIDs. IA_NA assigns ::1 or ::4 on the 2001:db8:1:: lab network. The on-link /125 prefix is provisioned separately. IA_PD can delegate 2001:db8:100::/56. Reporting the prefix does not enable downstream forwarding. DHCPv6 supplies no IPv6 default gateway. Router advertisements and SLAAC remain separate. Option 23 carries DNS server addresses. [DHCPv6](https://www.rfc-editor.org/rfc/rfc9915.html) · [DNS option](https://www.rfc-editor.org/rfc/rfc3646.html)
- **Publication.** An offer prepares a selection. Only a validated final answer after request transmission can publish its address, route and name servers in one turn of the service that owns the table. Invalid answers cannot extend or replace a lease. An incomplete renewal keeps the valid configuration until its deadline. Address and optional prefix are withdrawn together at the earliest preferred or valid deadline to avoid using a deprecated resource. Discovery then restarts. Timers use the guest clock. The service refuses a backward clock step. Conflicting static configuration commits are denied during dynamic management.
- **Release and resources.** IPv4 sends RELEASE to the admitted server. IPv6 withdraws the local address and prefix independently of the server acknowledgement. It can retry confirmation for eight seconds. Configuration changes invalidate obsolete queries and cached answers. Application bindings whose local address or next hop loses validity are retired.

## Resolver and SDK

This profile allows four servers in total, two neighbours per family. The isolated bench delegates their MAC addresses. The service sends UDP to port 53. It checks the interface, server address and MAC, query source port, random identifier, canonical question, class and type. Randomized resolver ports range from 49168 to 65535 and are isolated from application socket allocation in this profile. A silent server triggers failover after two seconds. A server error may also trigger failover. [DNS wire format](https://www.rfc-editor.org/rfc/rfc1035.html) · [Matching replies to queries](https://www.rfc-editor.org/rfc/rfc5452.html)

ASCII names support labels of 1–63 bytes and up to 253 bytes in dotted form, with an optional trailing dot. The parser bounds-checks lengths and compression references. A CNAME chain may trigger up to eight further queries. The answer TTL is bounded by the lifetime of every alias followed. Each principal has two cache entries and one outstanding query. Zero-TTL answers and failures are never cached. The resolver returns the first usable A or AAAA address. Truncation returns an explicit error. The profile uses cleartext DNS and provides no cryptographic authentication of answers.

| Interface | Call |
|---|---|
| Rust | `Session::from_launch()?.0.resolve("node.test", false)` returns `Result<(IpAddr,u32),u64>`. |
| C11 | `nova_dns_v1_resolve(&session, name, length, 1, address, &ttl)` after `nova_net_v1_discover`. |
| C++ | `session.resolve("node.test", 9, true, address, ttl)` after `discover`. |

C and C++ take a 17-byte output buffer. Byte 0 is 4 or 6. The address follows in network order. The TTL is in seconds. Outputs are written on success. The SDK serializes requests on a channel, including fragments needed for long names. The service binds fragments to the caller, record type and consecutive tags. Main errors are 3 for invalid arguments, 5 for denied access, 6 for quota, 7 for a request in flight, 8 for a timeout, 10 for revocation or a superseded generation, 41 for a missing name or record, 42 for server or alias chain failure, 43 for truncation and 44 for an empty server list. [NAUT v1 wire protocol](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/net_auto.rs) · [Rust SDK](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/src/network.rs) · [C11 header](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_net_v1.h) · [C++ interface](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/libs/nova-system/include/nova_net_v1.hpp)

Qualification covers one isolated QEMU segment with delegated servers and resources. Leases and cache reside in RAM. MAC, DUID and transaction checks restrict accepted responses on the isolated link. DHCP server identity has no cryptographic authentication in this profile. Production use, DHCP relays, search suffixes, IDNA, DNS over TCP fallback, DNSSEC and encrypted DNS remain outside qualification. Physical admission A8 remains closed.
