# Configurable IPv4/IPv6 network qualification

On 30 November 2026 the user-space service and `netctl` command ran on Q35 x86_64 and ArmVirt AArch64. The integrated TCP baseline is `396b6ae51be8f6557d9b080a284404fd081cbac6`. Each result identifies the executed ELF. These results cover the candidate on `codex/reseau-configurable`. [Français](README.md) · [English manual and contracts](../../architecture-ethernet/reseau-configurable.en.md) · [Per-scenario results](resultats.json)

## Executed scenarios

| Scenario | Observations on each architecture |
|---|---|
| `config4`, `config6` | Two application processes have separate channels to the same service. The Rust client and C++ server with C11 calls use TCP and UDP concurrently. The direct TCP IPv4/IPv6 roles are reversed between trials. Every boot also carries two outbound TCP streams and IPv4 and IPv6 datagrams across the gateway. |
| Allocation and revocation | Binding port zero returns a delegated port. Seventeen TCP bind/close cycles before exposure reuse a port from the sixteen-port delegation. Revoking B’s two capabilities allows A’s transfer to continue. Configuration without a grant and a configuration commit with a live socket are rejected. |
| `config-shell` | Eleven commands entered in the actual `nsh` process change both address families, install and delete routes, request help and display the version. The second process has observation rights only. The link stays silent. |
| `config-shell-fr` | The same ELF runs a different twelve-command script without a rebuild. The French manual is displayed. The invalid address returns status 3 and the unauthorized gateway returns status 5. The generation stays at 1 after both refusals. Two successful changes advance it to 3. |
| `config-shell-icmp` | On that same ELF, after `netctl show` confirms both address changes, the peer sends four Echo requests. Both current addresses reply. Both former addresses stay silent. The PCAP contains all four requests and both replies. |
| `reseau`, `udp`, `tcp4`, `historique-88b5` | The historical oracles independently check each profile’s capture. The dual-stack scenario covers Echo, ARP, NDP and rejection paths. The original Ethernet filter remains effective. |

**18 QEMU boots** and **38 host tests on each Darwin ISA**. The host suites cover configuration (8), datagrams (9), streams (14) and the IP service (7). A host test exercises two concurrent configuration authorities. Each guest profile grants configuration to a single principal.

## Measurements and isolation

Each data boot carried 226 frames on the first link and 24 on the second. The independent oracle correlates MAC addresses, TCP sequence numbers, datagram contents, checksums and the TTL or Hop Limit decrement across both PCAPs. The remote endpoint runs in a separate process on a second private Unix link. `tcpdump` replays all eight routing captures. It reports the deliberately injected bad checksum on each upstream capture and none downstream. [Capture oracle](../../../tests/ethernet_v1/relire_config.py) · [Evidence archive](preuves.tar.gz)

| Guest | Profile | Direct UDP RTT (µs) | Routed UDP RTT (µs) | Application requests | Session memory (bytes) |
|---|---|---:|---:|---:|---:|
| Q35 x86_64 | `config4` | 67–120 | 109–186 | 370 | 14,760 |
| Q35 x86_64 | `config6` | 74–112 | 110–171 | 370 | 14,760 |
| ArmVirt AArch64 | `config4` | 64–122 | 127–164 | 370 | 14,760 |
| ArmVirt AArch64 | `config6` | 63–98 | 130–163 | 370 | 14,760 |

UDP RTTs measure six transactions per boot at the peer link. The IPC counters separate SEND, RECEIVE, PUT, TAKE, FEATURES and other calls for each actor. A single interaction can be counted at several boundaries. The memory measurement covers the service’s session and configuration objects. The build manifests also give loadable segment sizes and page counts for each application.

On Q35 the SATA witness retained its hash and recorded zero reads and zero writes. The VT-d trace checks directional leaves during traffic, bus mastering off at termination and removal with an empty root. On ArmVirt a readback reproduced the boot volume. Boot reads were counted and writes remained zero. RX pages lacking sufficient evidence remain quarantined. The data scenarios returned all eight Ethernet credits. Physical admission A8 remains closed.

## Replay and reproduction

At the repository root, the first command verifies the manifest, archive members, captures, console transcripts, host results and sources offline. It requires Python and tcpdump. The second repeats the qualification using a private temporary directory in `OS-build` and writes to a new evidence directory.

```sh
python3 -B novaOS/tests/ethernet_v1/preuves_config.py --sources --tcpdump
sh novaOS/tests/ethernet_v1/reproduire_config.sh ../OS-build/preuves-reseau-configurable
```

Full reproduction uses Darwin ARM64 with Rosetta, stable Rust with both NovaOS targets, Clang, QEMU and the existing witnesses and bootloaders in `OS-worktrees`. Each guest takes the shared lock. Each `construction.json` records build parameters, toolchain versions and kernel, service and application hashes. TCP randomness and timestamps are boot-specific. [SHA-256 manifest](SHA256SUMS) · [Source SDK and standalone build instructions](sdk-source.tar.gz)

For operator-defined input, run `qualifier_ipv4.py` with a fresh output directory under `OS-build`, `--arch q35` or `--arch arm`, `--cas config-shell` and `--commandes FILE`. The file contains synthetic ASCII commands, one per line, ending in `exit`. Use `--elf-qualifie PATH/observation/novaos.elf` to reuse a verified terminal binary and its adjacent manifest. The harness records its test console. [French example](../../../tests/ethernet_v1/commandes_config_fr.txt)

## Scope

The lab grants one VirtIO-net interface, two principals, one directly attached peer, one gateway and one downstream host. The range 49152–49167 belongs to this lab profile. The allocator accepts configurable bounds. Configuration is volatile. Integration into `main` awaits MOE approval.
