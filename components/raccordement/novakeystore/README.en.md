# NovaKeyStore 09B · Document integration

[Français](README.md) · [Assembly](../README.en.md) · [Replay](replay.md) · [Manifest](SHA256SUMS)

**The integration checks pass. Full catalogue verification still fails on the historical baseline and the candidate.** Both contracts are pre-stable proposals. This work qualifies no key custody, implementation or guest execution.

## Sources and access

Pinned public reading · [FR](https://github.com/NaviStorm/NovaOS/blob/23a80e9e43ec57871b0205628e01f20d03eb3257/novaOS/docs/novakeystore/contrat.fr.md) · [EN](https://github.com/NaviStorm/NovaOS/blob/23a80e9e43ec57871b0205628e01f20d03eb3257/novaOS/docs/novakeystore/contrat.en.md) · [Registry](https://github.com/NaviStorm/NovaOS/blob/23a80e9e43ec57871b0205628e01f20d03eb3257/novaOS/docs/api-publiques/registre.csv) · [08C context](https://github.com/NaviStorm/NovaOS/blob/23a80e9e43ec57871b0205628e01f20d03eb3257/components/raccordement/README.en.md)

Assembly requires access to the [private NovaKeyStore repository](https://github.com/NovaOS-Foundation/NovaKeyStore/blob/435c7db3051354460eed9dd3ee752c371e109763/README.en.md). The [09B lock](../../novakeystore.lock.json) pins release `435c7db3051354460eed9dd3ee752c371e109763` (tree `5fe55ffd65ec60af9c00a02c9ca407acb63f53f1`) and projection `8262966181de767859a74d637e6228d1f2bed515` (tree `377ef584334a442370a94f81e1ba1215f0ac481a`).

Only `novaOS/docs/novakeystore/contrat.fr.md` and `contrat.en.md` are imported, both mode 100644. All 29,386 bytes match. Tracked copies are excluded before export. The 09A guides and verifier stay with that release. NovaSDK remains the sole MIT notice provider. NovaOS owns both cross-component contracts, the registry and native history. Receipt checks bind their bytes and modes to the integrator tree. Its local checksum assumes a trusted workspace and provides no signature.

The first commit `73f96604bc3d48fdf009a7f29d1fabcfbffc5b60` adds the lock and NovaKeyStore reader. It updates assembly, Make, the registry and the shared tests. NovaAuth and NovaKeyStore now share neighbour tree verification in projection_source.py. Business logic and the eight previous locks are unchanged. Raw Python, Cargo or rustc calls outside checked entry points do not guarantee provenance.

## Differential checks

The baseline is `23a80e9e43ec57871b0205628e01f20d03eb3257`. Versioned evidence covers `d52ab2c650c8574c712674fefdd30b61a50cb0d4` (tree `69a3b9e617e463993e52ac82c81cb76c4c45322d`). That second commit adds shared guides and three evidence tools. The final commit is confined to the review directory. Receipts depend on the NovaOS SHA. Replay against the tip and compare receipts within each revision.

| Check | Result and scope |
|---|---|
| [Comparison](evidence/comparison.json) | 8,248 files match in mode and content at the measured revision, including 1,181 source, header and build inputs selected by extension. All differences are listed. |
| [Admission](evidence/admission.json) | 64 refusals, four positive interceptions and one full assembly. The test store lacks both historic blobs and has no alternates. Receipts match within the revision despite a decoy provider checkout. |
| [Shared suite](evidence/qualification.json) | Nine tests passed on the first commit. Parallel Make and registry checks stop before the monitored tool. Reaching a sentinel only demonstrates passage through the gate. |
| [Registry](evidence/registry.txt) | Nine ABI checks, 48 existing selectors and five card tests. The private index covers 862 source paths and verifies both contracts. |
| [Historical edition](evidence/anchor.txt) and [cycles](evidence/cycles.txt) | cc4f8009 retained, 22,509 observations, 9,387 identifiers and fifteen passing tests. |
| [Full catalogue](evidence/catalogue.txt) | **Historical failure** on both trees. Generated pages remain unverified. |

In reference_model.py, order looks up an edition missing from natif.REVISIONS. Four v0.25.0 lab editions account for 35 UDP, 51 TCP, 30 configuration and 14 automatic rows. Complete traces match after normalizing only the assembly prefix. The public rendering also abbreviates the common interpreter and standard library paths. The direct command exits 1 and the combined gate exits 2. No row was excluded, expectation changed or page regenerated. Carry this limitation into 09C and consolidation. Repair requires a separate decision.

[Principal input hashes](evidence/inputs.json). The comparator also recomputes the digest of 3,602 selected documentation and check inputs. New Darwin ARM64 checks cover import and readers. No earlier binary result is claimed here. No compiled source change warrants rebuilding kernels or x86_64 and AArch64 products. No Rosetta, guest, hardware, performance or cryptographic run. Earlier limitations remain open.

## Proposed decisions for 09C

[Per-file inventory and pinned navigation](evidence/readers.json). Retain both copies in 09B. Before removal, verify restoration and local and suspended readers again, then ensure public navigation independent of Foundation access. Eight secondary trees lack these paths and one holds two different versions. None was adapted.

- **FR** is required by registry evidence validation for fifteen proposals and identity.crypto. The bilingual test also reads its table.
- **EN** is explicitly opened by that test even though registry rows cite French. Both language links must keep working together.
- All fifteen proposals remain designs without a selector or qualification. keystore.audit identifies proposal:keystore.watch. identity.crypto remains in the identity domain.

At baseline, 23 links without fragments across 14 documents, 18 generated files, two CSVs and four historical inventories mention the paths. Twelve of these 38 files have explicit digest references. Preserve evidence and manifests at their SHA. The 33 script leads are static. Earlier harnesses stay at their recorded revisions. Two SDK links and three NovaFS links require system composition. Check each version independently. Preserve generated data and lateral catalogue objects, including `cc4f80099881c580d7c8d3632b55a0ee641fa7be`.

## Preservation and rollback

The independent 09A restoration is reused after checking encrypted hashes and the verified release graph. Its coverage ends at its baseline and excludes 09B commits and non-exportable secrets. Private 09B records preserve logs, commands and recovery state. No source was removed. Use the public baseline separately for earlier recipes. To undo integration, propose inverse commits for the three lot commits in reverse order without rewriting history. Reassemble with eight providers and check the registry. Leave personal main untouched.
