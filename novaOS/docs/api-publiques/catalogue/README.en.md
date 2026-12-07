# External API catalogue and source portability

[Expanded catalogue and observed coverage](inventaire-integral.en.md) · [Measured before and after coverage](bilan-integral.en.md) · [Qualification evidence](integral/qualification.json)

[Offline API reference](../reference/index.en.html) · [Native Markdown manual](../reference/manuel.en.md) · [Coverage and regeneration](../reference-locale.md)

The target is every documented public API of Linux, POSIX, macOS and Windows, together with the main frameworks and standards their applications use. Developers can use the catalogue to plan a source port and native maintainers can use it to assess missing contracts. The initial sample covers **26 symbols**, including methods, an operator, a type and a constant. Eight reference editions and seventeen open-ended domains establish the starting scope. Completeness requires evidence for each edition, profile and module. [Français](README.md) · [Symbol matrix](entrees.csv) · [Domains and prospective providers](domaines.csv)

The inventory mandate has delivered collectors, edition snapshots and lifecycle lookup. The original 26-record sample remains the reviewed seed. [Results and queries](constitution.en.md) · [Reproduction and release policy](reproduction.md) · [Bilan français](constitution.fr.md)

## Scope and identity

Classify the authority defining each contract. POSIX and Vulkan are independent standards. Linux-specific interfaces, AppKit and Win32 belong to an operating system. Qt and glibc have their own publishers and releases. Bundling a library with an OS preserves its upstream identity. Link a POSIX contract to each vendor profile, including extensions and differences. Inventory documented file-based, message, object, language, framework and protocol interfaces. Add domains as publishers document additional public surfaces. Private interfaces fall outside the public inventory. The libc wrappers for Linux extensions such as `eventfd` describe the application interface here. During extraction distinguish the libc declaration from the kernel UAPI contract. [Versioned sources and publishers](sources.csv) · [Open taxonomy](domaines.csv)

Assign stable identifiers independent of edition. Identify language, namespace, overload and conditional variants when assigning an ID. Keep the identifier for a signature change and record explicit predecessor relationships for renames. The initial declarations are simplified manual observations. Reconcile continuously updated reference pages with the pinned edition’s bytes before claiming coverage. Full records will document options, calling convention, availability, deprecation, units, ownership, errors, side effects, concurrency and security guarantees. [Fields, states and bilingual vocabularies](schema.toml)

## Reading the mapping

Join each symbol’s `source_id` to the source registry, `domain` to domains and each `native_ids` to the NovaOS register for provider, precise native API and current native status. A dash denotes a missing target. `authority` and `cost_model` reference bilingual descriptions. Contract differences are recorded in both languages. A needed native API that is still proposed retains its design identifier. An incompatible entry must describe the conflicting behavior or security requirement. [Native register](../registre.csv) · [External matrix](entrees.csv)

| Field | Meaning |
|---|---|
| `mechanism` | Prefer a direct alias for equivalent contracts, followed by checked parameter/type conversion, then behavior adaptation. Use `none` or `unassessed` for an unavailable or undecided mechanism. |
| `assessment` | Direct equivalence, adaptation needed, partial subset, missing functionality, justified incompatibility or pending review. |
| `implementation` / `qualification` | Two decisions independent of the documentary assessment. All 26 entries have no delivered adapter and no executed compatibility tests. |
| `lifecycle` | Upstream state. Investigate missing observations. Require publisher evidence to confirm removal. |

For example, the native file operation takes the explicit offset required by `pread`. Signed conversions and errors still need tests. `read` also requires shared cursor semantics. Vulkan enumeration and a Qt method are already catalogued while their native providers await development. [Symbol matrix](entrees.csv)

## Library contract

NovaCompatPOSIX covers POSIX sources and declared Linux extensions. NovaCompatDarwin covers macOS APIs and NovaCompatWin32 covers Windows APIs. These optional userspace libraries call public native APIs exclusively. Unchanged source should recompile when every dependency is covered. Executing foreign binaries lies outside this contract. A third-party framework can reuse several native providers and a single port across operating systems. The kernel retains its native contracts.

Preserve capability checks, revocation, ownership, lifetime, isolation, concurrency and each operation’s error conventions. A foreign PID, file descriptor, handle or administrator identity grants no capabilities. Specify POSIX errno, directly returned pthread errors, CF errors and per-function Win32 error behavior as appropriate. Refusal must propagate to the caller. Reuse NovaFS, NovaAuth, NovaKeyStore, NovaGPU, NovaWM, NovaUI and future components according to ownership. Avoid duplicate system services.

Load user modules on demand. An application using no layer incurs zero attributable allocations, mapped pages, TLS, threads or initialization IPC. Consumers share physically identical executable, read-only code pages without writable aliases. Account separately for private mutable state allocated on first use. An unused layer starts no resident service. The historical ELF loader has a static linking profile. Link-time removal of unused code alone cannot establish demand loading or physical sharing. Require evidence before advertising either property. [Library and loader contract](../../reconciliation-v0300/contrat-rust-threads.md)

## Extraction, licensing and change tracking

1. **Pin inputs.** The starting versions are deliberate comparison baselines. For each release record official origin, version, architecture, SDK, profiles, feature options, SHA-256 input digests, applicable rights and extractor versions. Keep restricted SDKs local. Commit redistributable metadata, references, original summaries and required notices. Review licence terms per file, module or registry. Hold publication where rights remain uncertain and count the gap.
2. **Enumerate independently.** Reconcile documentation indexes with public declarations. For Linux use architecture-specific generated UAPI, ABI documentation, libc and protocol metadata. For POSIX index XBD, XSH and XCU with options and corrigenda. On macOS combine headers, modules, Swift/Objective-C interfaces and DocC availability. For Windows combine headers, IDL, WinMD, COM/WinRT metadata and Learn. Other publishers supply XML registries, specifications, operator sets, QDoc, signals, properties or module indexes. Review an exported symbol without a documented public contract.
3. **Normalize and retain evidence.** Traverse ASTs and metadata under recorded macro/ISA profiles. Preserve structured signatures, types and fields, constant values or expressions, units, layout, alignment and variants. Keep identity separate from content hashes. Deduplicate equivalent declarations and separately represent conditional variants and overloads. Anchor documented behavior to versioned references and write French and English summaries. Human review covers semantics that headers omit.
4. **Compare snapshots.** Keep normalized inventories, extraction manifests, tool versions, exceptions and review results in Git. For matched scopes compare additions, absences, signatures, types, constants, availability, deprecation and semantics. A release number change alone establishes no behavioral change. Preserve withdrawn entries and migration links. The offline comparator emits JSON differences for the initial format. Automated acquisition and ecosystem-specific extractors belong to the inventory mandate.
5. **Measure coverage.** Per edition, module, profile and symbol kind report expected counts from official indexes, extracted, matched, undocumented, awaiting review and licence-blocked records. Reconcile discrepancies in both directions and record conflicts between sources. An exhaustive claim requires a reproducible denominator, reviewed exclusions and review sign-off. Report implementation and qualification separately.

## Delivery and acceptance

| Milestone | Evidence |
|---|---|
| Dedicated catalogue mandate | Reproducible extractors and inventories per edition. Start with the server profile while indexing framework modules. Expand across all domains including AI, multimedia, accessibility, printing and parallel computing. |
| Before autonomous pre-stable v0.30.0 | Select representative server applications and development tools, pin sources and dependencies, derive the POSIX subset they use and distinguish Linux extensions. Compare source hashes, compile and run the same workloads on both ISAs. Record source adjustments and blockers. |
| After v0.30.0 · extended POSIX/Linux, Darwin and Win32 | Qualify individual subsets as providers become available. Console calls can precede graphics. Metal and D3D need NovaGPU, window and event APIs need NovaWM, widgets and assistive features need NovaUI. Full external coverage spans subsequent releases. |
| Resource and acceptance gates | Compare one native application without an installed module, the same binary with the module installed and unused, a port on first use and after warm-up, and two processes sharing code. Freeze workloads, regression thresholds and repeat counts before measurement. Report unique/shared/private physical pages, allocations, CPU, IPC, throughput and p50/p95/p99 latency. Exercise capability refusal and revocation, check functional results and publish per-ISA profiles. |

From the repository root, `python3 -B novaOS/scripts/catalogue_api_externes.py` checks local inventory data. `python3 -B novaOS/scripts/catalogue_api_externes.py old.csv new.csv` compares inventories of the same schema. [Official roadmap](../../reconciliation-v0300/proposition.md)

The experimental UDP v1 profile adds 35 declarations extracted from Rust, C11, C++ and the IPC operation list. The observations cover both lab architectures. Stabilization and release dates remain open. [UDP observations](udp-v1.csv) · [Contract and qualification](../../architecture-ethernet/udp-natif.en.md)

```sh
python3 -B novaOS/scripts/inventaire_externe/udp_natif.py verify
python3 -B novaOS/scripts/inventaire_externe/historique.py list novaos v0.25.0-udp-lab --status lab
```

The TCP v1 catalogue records 51 declarations for 13 SDK operations, including local construction, and 12 IPC messages. [TCP observations](tcp-v1.csv) · [Contract](../../architecture-ethernet/tcp-natif.en.md)
