# Cross-component audit of system APIs and SDKs

[Offline API reference](reference/index.en.html) · [Native Markdown manual](reference/manuel.en.md) · [Coverage and regeneration](reference-locale.md)

**Reconciled on 30 November 2026.** The [full bilingual reference](reference-locale.md) preserves the catalogue release of **1,521,083 identifiers and 4,737,688 observations**. The [current native register](registre.csv) covers **212 operations or families in 17 domains**, maps all 48 selectors and links to 12 pairs of French and English reference sheets. It includes keyboard, terminal and storage work through T6 and the private QEMU [IPv4/ARP and IPv6/ICMPv6/NDP profiles](../architecture-ethernet/socle-reseau.en.md). The two counts describe different populations. Each register row records implementation and qualification separately.

**Audited revision** `e1b799332863f0d058bebcebbe6aa5203e82b86d`, branching from 6C. The register covers **196 functions or operation families in 16 domains**. Each of the 48 native selectors maps to a main function while retaining its canonical source. **150** entries are retained, **33** deferred and **13** explicitly excluded with reasons. The 15 NovaKeyStore entries are v0.30.0 pre-stable requirements. [Rapport français](README.md)

| Deliverable | Evidence |
|---|---|
| External API and framework catalogue | [English contract](catalogue/README.en.md) · [FR](catalogue/README.md) · [Per-symbol mapping](catalogue/entrees.csv) · [Versioned sources](catalogue/sources.csv) |
| Observation, control and notification | [Domain matrix](couverture.md) · [CSV records and evidence](registre.csv) · [Schema 1 and decision reasons](schema.toml) |
| Functional comparison | [Linux, macOS, Windows, FreeBSD, Solaris and illumos](comparaison.md) |
| C ABI, IPC, SDKs, compatibility and deprecation | [English contract](contrat.en.md) · [FR](contrat.fr.md) |
| Native key custody and integrations | [NovaKeyStore EN](../novakeystore/contrat.en.md) · [FR](../novakeystore/contrat.fr.md) |
| Languages, portal, offline manual and CI | [Documentation and acceptance gates](recette.md) · [Reference card and compilable example](fiches/process/self/en.toml) |
| Checks performed in this audit | [Commands, checks and limits](validation.md) |
| Autonomous pre-stable release, scope freeze and risks | [Decision and exit evidence](../reconciliation-v0300/jalon-prestable.en.md) |
| Follow-up mandates | [Pre-stable roadmap](../reconciliation-v0300/proposition.md) · [Server requirements](../reconciliation-v0300/exigences-serveur.md) |

## Reading the results

An entry may group operations with the same provider, contract and milestone. O denotes observation, C control and N notification or an observable wait. These columns overlap. Each row records external analogues, the existing API or design identifier, authority, source, documentation status, target and qualification. The `native_selectors` column assigns each selector once for traceability. Other functions can use the same transport. Lowercase rights in design entries describe proposed authorities and grant no capabilities. Historical uppercase rights refer to source definitions. Services can require no dedicated selector. [Canonical ABI](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/syscalls.toml) · [Existing protocols](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/services.toml)

- **Implementation at baseline.** Seven entries shipped within their stated scope, 38 partial, six laboratory-only, 132 proposed and 13 excluded. Boot counters, laboratory samples and public telemetry have different scopes. Partial success, for example framebuffer output or a child’s private page count, does not qualify an entire domain.
- **Documentation.** `design` indicates the scope is described here. `scoped-source` and `reference` point to existing material. `not-assessed` means parity has yet to be established in that language. The paired card for `process.self` is exercised. `validated` requires review and all gates. A historical v0.23.0 campaign demonstrates bilingual help and native manuals for 37 commands. Server SDK acceptance is still outstanding. [CLI qualification](../documentation-v0.23.0-phase2.md)
- **Qualification.** A row’s ISA list is its target scope. Actual execution profile and limits appear in `qualification` and `evidence`. `not-run` claims no acceptance of the full interface in this audit. An internal mechanism may have its own existing tests. Seventeen rows cite profile-specific historical qualification. This audit does not certify a stable release.

## Findings affecting delivery

| Domain | Demonstrated on the cited revisions | Next required evidence |
|---|---|---|
| Kernel, SDK and loader | Native ABI v1 has 48 gates on x86_64 and AArch64. Source SDK `nova-system` 0.2.0 covers threads, IPC and delegated file views. The generated C/C++ header describes constants and layouts. Two generations of ELF clients exercised unchanged bytes on two kernel generations. [SDK](../rust-sdk-phase2-v0.20.0.md) · [Historical binary test](../compat-rust-sdk-v0.20.0.md) | Supply the C library, symbol and linking profiles, C++ wrappers, SDK parity and native building from `nsh`. Freeze a usable static linking profile first. Decide separately on dynamic linking. |
| CPU, processes and memory | Physical SMP 6B.1 observations cover milestones on two machines. Session gate 0x10045 accepts two indices. Heap resizing and RAM observation do not provide a general load, affinity or temperature API. [CPU](../audit-cpu-6b1.md) · [Session scope](../abi.md#observation-de-la-session-depuis-v0163) | Deliver a metrics provider with units and provenance, CPU offline handling and notification loss reporting. Qualify heterogeneous CPUs, sparse IDs, NUMA, delegated PMU and the 1,024-CPU minimum. Reading a PID confers no control rights. |
| NovaFS, storage and drivers | File protocol v2 and P9 have distinct contracts. The engine preserves views and CoW publications under its stated profile. The Q35 NVMe driver and 6C USB log use different experimental leases. [Recovery](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/novafs-recovery.md) · [NVMe](../nvme-phase3-v0.19.0.md) · [6C USB](../live-noyau-6c.md) | Specify health, errors, events, view permissions, async completion and recovery to a separate target. Preserve P9, network/storage guard, directional DMA and quarantine. |
| Identity, keys and services | NovaAuth profiles exercised admission, withdrawal and loss of connectivity between guests. Service instances and configuration have dedicated contracts. The mandate assigns secret custody to NovaKeyStore. [NovaAuth](../novaauth-qualification-globale-v0.24.0.md) · [Services](../services-configuration-v0.22.0.md) | Deliver custody, facade, durable principals, recovery freshness and per-key policy. Qualify independent read/use/admin rights and recovery without restoring old grants on both ISAs. |
| Ethernet, IP and network services | Ethernet v1 exercised frames, credits and receipts in the lab. This layer alone does not supply sockets, DNS, filtering or remote services. [Ethernet port](../architecture-ethernet/phase3.md) | Apply all approved network milestones, including both roles for NFSv4.1/4.2 and SMB 3.1.1, SNMPv3 and eleven exclusions without fallback. Add observable contracts as milestones ship. [Frozen networking decision](https://github.com/NaviStorm/NovaOS/blob/39b4fd1a99b8591b317ac09a5633cd63ba524c6b/novaOS/docs/reconciliation-v0300/proposition.md#jalons-réseau-validés) |
| NovaGPU, NovaWM and NovaUI | Diagnostics can use a framebuffer. Public GPU compute, windowing, composition and accessibility APIs remain to be designed. [Framebuffer](../live-noyau-6a.md) | At each graphics release verify context and surface rights, per-engine cost/load where measurable, input and assistive events, language selection and binary compatibility. The text server retains its console and NovaTUI scope. |

## Open decisions and remaining coverage

1. Before the server freeze, define the C symbol set, async calling contract and queue budgets. Run real Rust, C and C++ clients in both guests. Grant clocks, tracing and cross-session observation only through explicit authorities. Specify refusal when hardware support is missing.
2. For NovaKeyStore, decide root provisioning and freshness evidence, eligible providers, per-key-class recovery and budgets. Delivery of the component is mandatory. [Contract and acceptance tests](../novakeystore/contrat.en.md)
3. For networking, retain the v0.25.0 objectives and approved v0.26.0–v0.29.x milestones from the separate Git lineage. Additional roles and parameters not yet ratified require decisions. Native Rust/C/C++ compilers and Cargo are required before v0.30.0 pre-stable. CPython and the native hypervisor remain post-stable.
4. Assign translation and acceptance owners, select a maintained portal toolchain and set memory/performance budgets before measurements. Launching a public portal requires separate approval.
5. Extend coverage to each new driver’s operations, provider-specific sensor/GPU output, crypto backends, audio, camera, printing, assistive formats and further bindings. The register records these scopes or dependencies. Foreign binary compatibility, unrestricted access by PID or MMIO and prohibited network protocols are outside this profile.

Submitted to the engineering authority (MOE) for future mandates. The v0.30.0 pre-stable gates also apply to libraries and future components.

The experimental datagram socket profile provides eight SDK operations and twelve IPC messages. [UDP v1 contract and examples](../architecture-ethernet/udp-natif.en.md)

Lab stream sockets expose 13 SDK operations and 12 IPC messages. [TCP v1 contract and examples](../architecture-ethernet/tcp-natif.en.md)
