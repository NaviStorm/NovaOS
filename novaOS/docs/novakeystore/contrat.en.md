# NovaKeyStore · pre-stable architecture contract

**MOA decision, 28 November 2026.** NovaKeyStore is the native key and secret custody service required before v0.30.0. NovaAuth authenticates the principal and session. NovaKeyStore decides whether this instance may perform this operation with this key version. System administrators, including root, initially have zero rights over the store. This mandate delivers the specification. Implementation, wire identifiers and per-provider qualification require later mandates. [Français](contrat.fr.md) · [Cross-component public contract](../api-publiques/contrat.en.md)

## Objects, identity and trust

NovaKeyStore centrally manages policies, operations and receipts. Each provider retains its entrusted keys inside its own protection boundary. A logical key has an opaque identity and immutable versions. An alias is a name within the authorized namespace. Record type (asymmetric private key, symmetric key, opaque secret or public data), owner, permitted uses, provider, required and achieved assurance, dates, state, backup rules and destruction policy. Do not reveal an object’s presence outside the authorized view.

A local handle binds the principal, calling service instance, session when required, key version, permitted operations and parameters, policy generation and validity period. NovaAuth authentication alone yields no handle. Check rights at admission and before a queued operation commits. Reject stale handles after reboot, revocation, service recreation or generation change. Delegation cannot widen its parent’s scope.

| Distinct authority | Effect |
|---|---|
| Read | Inspect permitted metadata. Obtain a public part or certificate under the appropriate authorization. Private keys are non-exportable by default. An opaque secret ordinarily used inside its provider requires an explicit disclosure policy and recipient for any authorized plaintext read. |
| Use | Authorize per key, version, service, operation, algorithm and context. A TLS signing grant does not authorize package signing, decryption or key-byte disclosure. Bound calls, bytes, time and concurrent operations. |
| Administer | Create policies, delegate or revoke within the received scope. Separate policy administration, backup custody, recovery, destruction and audit reading. An update cannot make a key born non-exportable retroactively exportable or grant its administrator use outside delegated authority. |

## Proposed native operations

These names identify versioned IPC operations available through the C facade and official Rust, C and C++ SDKs on both ISAs. Validate every length, buffer, handle, version and request nonce before effects. Lists are paginated and references opaque. Asynchronous tickets have one collecting owner, a monotonic deadline and a cancellation rule. Wire numbers and public symbols await ABI freeze.

| Operation | Inputs and result | Effect, refusal and completion |
|---|---|---|
| `describe`, `list` | View or handle → filtered metadata, capabilities, per-key assurance, cursor or absence. | Read without an out-of-scope existence oracle. Refuse incompatible policy at open. |
| `providers` | Delegated view, key class and operation → eligible providers and verifiable properties. | Compare requested and advertised levels, then verify the actual level on the generated key. Discovery confers no provider access. |
| `read` | Handle and requested public part, or explicitly releasable secret → bounded buffer. | Verify type, recipient and read grant. Refuse access to private material of a non-exportable key, including for an administrator. |
| `generate` | Template, purposes, minimum assurance, backup policy → handle and version. | Generate inside the provider with admitted entropy. Never publish partially on failure. Refuse when hardware is required but unavailable. |
| `authorize` | Key, version, service identity, operation, parameters, deadline → attenuated lease. | Verify identity and delegation right. Audit the grant. The lease inherits no other purposes. |
| `use` | Lease, operation, context and bounded buffers → signature, authorized result or new handle. | Provider performs the operation. Check algorithm, purpose, parameters and nonce handling. A confidential derivation can return a child handle in place of the derived value. |
| `rotate` | Expected version, policy and operation token → new version and receipt. | Prepare the new version and publish atomically. Define the window for verifying or decrypting old data. New encryption and signing use the active version. |
| `revoke`, `expire` | Key or lease, generation, reason or deadline → status and filtered event. | Stop future uses and derived leases. Reconcile receipts for committed work. Inadequate clock trust precludes a use that depends on an absolute expiry. |
| `backup`, `recover` | Per-key policy, protected destination, recovery authority → sealed envelope or receipt. | Permit only the chosen mode: none, provider-bound envelope, or an explicitly provisioned recovery mechanism. An immovable key may require issuance of a different key. Verify integrity, freshness and current policy before publication. |
| `destroy` | Version, generation and separate authority → final receipt or destruction pending. | Revoke, drain, destroy provider objects and wipe transient copies. Inventory backups and clones. State the exact provider evidence. A usable external copy prevents any claim of global destruction. |
| `watch`, `receipt` | Audit view or ticket → events or final outcome. | Report loss, saturation, withdrawal, rotation and expiry. Elapsed time alone establishes neither success nor failure. Read the receipt before retrying a mutation. |

States include private creation → active → rotation/retirement → revoked or expired → destruction pending → destroyed with evidence. Persist intent before a durable mutation and bind its outcome to request ID and version. Refuse conflicting generations without effects. After interruption or provider unavailability, reconcile tickets before reuse. An old P9 byte image can reproduce an internally coherent earlier state. An independent freshness authority is required to guarantee that restoring a backup cannot resurrect revoked rights. [NovaFS recovery limits](https://github.com/NaviStorm/NovaOS/blob/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS/docs/novafs-recovery.md)

## Calls, errors and availability

On both ISAs the SDKs use opaque handles, stable status values, explicitly sized buffers and operation tickets. Table names are proposed functional operation names. An implementation mandate must freeze FFI structures and sizes. Services never send addresses between address spaces. Synchronous callers retain buffers until return. An asynchronous call copies an authorized input or takes a documented bounded loan and requires completion before release. Rejected outputs leave zero bytes of secret data with the client.

Key creation publishes a version only after persisting its state and rules. Rotation checks the expected version to serialize concurrent writers. The alias switches once and consumers resolve the specific version within its permitted interval. Revocation can stop new calls but cannot undo a signature already delivered. Closing a local handle only releases that reference. Destroying a key is a separate mutation. Deadlines, queue bounds, unsubscription and reentrancy follow the public contract.

Distinguish these outcomes: **denied**, **invalid parameter or version**, **stale generation**, **revoked or expired key**, **insufficient clock assurance**, **incompatible recovery policy**, **unavailable custody assurance**, **quota reached** and **uncertain outcome**. Unauthorized views return indistinguishable results for absent and existing objects. Assign wire status numbers when freezing the protocol. On channel or memory exhaustion, document the commitment point and absence of partial output. Service latency, memory budgets and availability have yet to be measured.

Acceptance example: an authenticated TLS service obtains a use lease for the active server key version, requests a signature in its TLS context and closes the handle. An SSH service presenting the same opaque identifier is refused. If rotation occurs after commitment and before the response, the TLS service queries the original ticket in its instance. It must not blindly sign again. Also qualify revocation during that lookup.

Persistence, providers and transports can fail independently. Define per-owner queues and quotas. Store refusal stops the dependent operation while independent services remain available. Specify metadata and policy backup even for keys whose material cannot be backed up. Test restoration to another machine, loss of a provider, replay of an old coherent copy and loss of a factor protecting a secret. Disclose unrecoverability before key creation.

## Providers, memory and DMA

- TPM, HSM and secure-element adapters advertise, per key, their algorithms, sizes, operations, attestation, backup options and verified guarantees. Generate and use keys inside the provider when required by policy. Version and check the freshness of evidence. Identify hardware-enforced and software-enforced properties. A device ID or emulated TPM is insufficient to establish physical assurance. [TPM 2.0 Library](https://www.trustedcomputinggroup.org/resources/documents/tpm-library-specification)
- The software provider must encrypt and authenticate storage using an explicitly provisioned root, separate wrapping keys from data, minimize copies, exclude secret pages from dumps, telemetry and plaintext paging, and wipe them before release. Unlock-root provisioning, entropy and freshness require qualification. Disclose limits under kernel or store compromise. Report software assurance explicitly. When requested assurance exceeds available guarantees, refuse before unwrapping or generating a key.
- Exclude unauthorized DMA reads and writes from every page carrying a secret. Identify owners, loans and mappings. Reserve only the buffers needed by the isolated provider. Verify directions, bounds, drain and invalidations before reuse. Uncertain ownership or release requires refusal and quarantine. CPU protection alone is insufficient. This contract changes no DMA rights.
- Log an authorized principal or pseudonym, operation, policy version, assurance, result, duration and limited correlation. Exclude keys, secrets, PINs, application data, input/output buffers, envelopes and unnecessary sensitive identifiers. Control readers, retention, integrity and behavior on a full log. Where durable audit is mandatory, refuse before commitment if it cannot be guaranteed.

Android Keystore provides a functional precedent for non-extractable key use, purpose restrictions and querying achieved assurance per key. Android documents two relevant limitations. A compromised authorized application may still request permitted operations even if it cannot extract the key. Many hardware providers also cannot enforce civil-time expiry by themselves. NovaKeyStore therefore checks each use and separately establishes the trustworthiness of its expiry clock. If the requested hardware provider lacks the operation, changing the assurance level requires explicit per-key policy. Capability reporting and attestation must identify which properties hardware enforces. NovaKeyStore conveys authority through NovaOS capabilities and separates session identity from custody. No Android or commercial dependency follows. [Android Keystore](https://developer.android.com/privacy-and-security/keystore) · [Android attestation](https://source.android.com/docs/security/features/keystore/attestation)

## Consumers and delivery criteria

| Client | Required demonstration |
|---|---|
| NovaAuth | Fresh authentication evidence at open. Refuse after session closure or instance substitution. The authenticator receives no general access to the store. |
| NovaFS | Bind volume key to authorized volume and view. Exercise rotation, permitted old reads and recovery on a copy without reviving a grant. Preserve P9 format. |
| WireGuard and IPsec/IKEv2 | Distinct keys per peer or association and scoped derivation operations. If a consumer requires raw secret bytes, adapt the provider or report the integration unavailable. Test rekey, withdrawal and refusal of cleartext traffic. |
| TLS and SSH | Bind signature to authorized server/client identity and protocol. Test cross-protocol misuse, certificate rotation and host key retirement. |
| Applications and services | Rust, C and C++ clients on each ISA obtain a result through a handle. Refuse a different principal, a different operation and an administrator without delegation. |

Before acceptance in each guest, exercise authorized and denied access, a non-exportable secret, mid-operation revocation, expiry and clock rollback, duplicate request, interrupted rotation, stale backup, partial destruction and absence of leakage in authorized logs. Measure p50/p99 latency by provider and operation, resident and temporary memory, queues, quotas and saturation behavior. Report separate evidence by assurance level. Software and simulated TPM results retain their provenance. Open decisions include root provisioning, durable freshness authority, admitted providers and recovery profiles, and budgets. All FR/EN, ABI, historical-binary and deprecation gates apply.
