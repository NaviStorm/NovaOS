# Cryptography before v0.30.0 · review of 4 December 2026

[Français](README.md) · [Critical path](../jalon-prestable.en.md) · [Standards and status](profils.md) · [Measurements and memory](mesures.md)

**Approved requirement.** Agility, ML-KEM-768 with X25519, ML-DSA-65 and dual signatures with Ed25519 are mandatory before the first pre-stable release. Cover hybrid SSH and TLS 1.3, certificates, executables, updates, NovaAuth and NovaKeyStore. Prepare the Secure Boot transition. Fully post-quantum firmware trust follows v0.30.0. PCIe Ethernet remains the immediate priority. Implementation choices await engineering approval. This review changes no keys, deployed API, trust policy or USB image.

## Current trust boundaries

Baseline `7519a841`. The [reproducible inventory](dependances.json) selects 48 package/version pairs across 24 tracked Cargo lockfiles. From the root, `python3.12 novaOS/docs/reconciliation-v0300/cryptographie/dependances.py` reads manifests in archives matching the locked SHA-256. Null means an unavailable archive or licence declaration. The locks list potential dependencies. Check linked features, transitive packages, C/assembly archives, advisories and each target's SBOM before selection. No production hybrid path has been demonstrated.

| Evidence | Consequence and proposed change |
|---|---|
| [Candidate](../../../boot/preparation-a8/candidat.py), PE, Limine, BLAKE2b configuration and kernel digests | Firmware and enrolled keys govern the first PE. Digests depend on a trusted verifier. Prepare a stage checking both manifest signatures, images and version policy before execution. Report the remaining classical boundary. Separate OEM, production, test and recovery roles. |
| [Driver catalogue](../../../libs/catalogue-pilotes/src/admission.rs) and [ELF packages](../../../user/novaauth/src/paquet_elf.rs) | Strict Ed25519, 32-byte keys, 64-byte signatures. Retain applicable domains, lengths, epochs, rights and revocation. Revisit the 16 KiB catalogue limit and the 840-byte maximum pkg01 manifest (images up to 4 MiB). Version the encoding and verify the actual service and Ring 3 driver bytes. Freeze pages between verification and use. |
| [USB receipts](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/live_usb/bail.rs) | Fixed laboratory formats including the 840-byte v2 record. Preserve separate challenges, leases and historical denials. Stronger signatures alone establish no DMA property. Never promote QEMU keys. |
| [NovaAuth channel](../../../user/novaauth/service/src/bin/common/canal.rs) | Laboratory embedded-tls 0.19.0, bounded DER trust, two 2,070-byte buffers, 2,048-byte fragments. One ML-DSA signature exceeds a fragment. Reassemble across records, bound chains and check the full transcript. Qualify real servers and clients. This dependency establishes neither public hybrid TLS nor SSH interoperability. |
| [Recovery](../../../user/novaauth/recuperation/src/lib.rs) | Classical HPKE 0.12 X25519/HKDF-SHA256. Captured envelopes face future decryption. Preserve two-party control. Version and locally rewrap using a distinct standard profile, renew exposed secrets, test restore, then retire old readers under policy. Rotation cannot protect prior copies. |
| [NovaFS](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/src/crypto.rs) | Argon2id, HKDF and XChaCha20-Poly1305 protect symmetric data. Track wrapping paths and secret sizes separately. Preserve P9. |
| [Transport randomness](../../../user/ethernet/alea_transport.rs) | Laboratory CPU sources serve network sequences. Keys need a qualified entropy source, unpredictable initial state, separate uses and reseeding after clone or resume. Fail closed without entropy. |

## Proposed contract and threats

1. Version policy by purpose with an allowlist of suites, variants, contexts, sizes and dates. Bind domain, format version, component, architecture, rights, content length and hash, epoch, suite, both key identities and policy floor in one canonical envelope. Sign the same object independently and require **both** checks. Reject stripping, duplication, ambiguous ordering, cross-application substitution, wrong prehash mode, integer overflow, unknown suites and trailing bytes. Use protocol-defined combiners. Follow the [profiles and registries](profils.md), FIPS 203/204 and 205 for any SLH-DSA use.
2. Distribute new anchors through an authenticated path while old ones are trustworthy, with independent bootstrap evidence, dated overlap, emergency revocation and rotation of both keys. Bind update metadata, chunks and manifest, verify before atomic publication, exercise crash and signed recovery. Maintain monotone floors independently of restorable images. Without them report unknown freshness and deny protected use. Prevent boot or recovery reverting to an older verifier. Document the risk while an older classical PE remains admissible. OEM state stays untouched.
3. X.509 needs distinct key usages, exact OIDs and parameters, bounded paths, name checks, trusted time, validity and revocation. Test wrong issuers, unknown critical constraints, truncated chains, unavailable revocation and renewal. Distinguish classical, PQ and composite paths. In SSH and TLS test authenticated negotiation, offer stripping, fragmentation, policy-bound resumption, legacy peers and closed failure. Hybrid exchange addresses future confidentiality under its assumptions. Assess identity signatures separately. No automatic downgrade.
4. [NovaKeyStore](../../novakeystore/contrat.en.md) takes opaque handles and encapsulation, decapsulation, signing or verification requests scoped to service, key and operation. Return a derived-secret handle. Private keys default to non-exportable. Check authority and generation per operation and on return. Clear temporary material on all paths. Protect memory, DMA, logs and backups. Root has no implicit grant. Report actual hardware or software assurance for each component. NovaAuth owns identity. Retain FIDO2, PIV and YubiKey with accurate assurance, migration and second factors. A classical token retains its classical status.
5. Plan documented Rust, C11, C++ SDKs and IPC with capability queries, lengths checked before allocation, typed policy/input/quota/expiry/revocation/unavailability errors, cancellation and version compatibility. Avoid observable secret-dependent errors and timing, including ML-KEM implicit rejection. Prevent decapsulation oracles. No new selector proposed. Preserve old binaries as contracted and the 24-month deprecation period. Explicitly separated legacy policy cannot meet a hybrid request.

## Providers under consideration

Use maintained libraries. Dalek Ed25519 BSD-3-Clause, embedded-tls Apache-2.0 and hpke MIT or Apache-2.0 require applicable licences, attribution and notices. Compare pinned [mlkem-native](https://github.com/pq-code-package/mlkem-native) and [mldsa-native](https://github.com/pq-code-package/mldsa-native) with [RustCrypto ml-kem 0.3.4](https://docs.rs/ml-kem/0.3.4/ml_kem/) and [ml-dsa 0.1.2](https://docs.rs/ml-dsa/0.1.2/ml_dsa/). Both Rust pages offer MIT or Apache-2.0 and warn that these versions lack independent audit. For C and assembly, check MIT, ISC or Apache choices file by file, subprojects, proof coverage per routine and FFI safety. Require locked releases, provenance, independent review, target constant-time analysis, differential tests and a patch process. No provider selected. No local primitive implementation.

## Proposed schedule after engineering approval

Relative weeks for one experienced full-time engineer, sequential, excluding standards, procurement and external review delays or major remediation. Re-estimate at the first milestone. Require results on both architectures.

| Earliest window | Person-weeks | Exit evidence |
|---|---:|---|
| W1–4 | 4–6 | Selection, licences, entropy, official and negative vectors, memory/timing results, profile decision |
| W5–9 | 5–8 | NovaKeyStore, NovaAuth, SDK contracts, restore, revocation and classical tokens preserved |
| W10–15 | 6–9 | Versioned manifests, dual-signed executables and updates, roots, crash and rollback refusal |
| W16–20 | 5–8 | Certificates, interoperable hybrid SSH and TLS 1.3, downgrade and mix-up rejection |
| W21–24 | 4–6 | Cross-review, old binaries, saturation, bilingual tests and Secure Boot migration plan |

**Estimated total 24–37 person-weeks.** Key risks are transport signature maturity, monotone storage and early verifier memory. Engineering decisions remain on reviewed provider, exact profiles, measurement budget, freshness authority and root transition. Record any unmet dependency as a blocker before release. After v0.30.0 qualify firmware, obsolete PE revocation and end-to-end recovery before claiming fully post-quantum Secure Boot.
