# NovaOS v0.25.0 · NovaDrivers copy removal 05C

[FR](README.md) · [EN](README.en.md) · [Index](index.md) · [05B](https://github.com/NaviStorm/NovaOS/tree/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers) · [Assemblage / Assembly](../../README.en.md)

Driver paths refer to the verified assembly. Open a campaign record through the index to follow its original relative links. The six relocated documents link there to the three qualification records retained in NovaOS.

### Current access to sources cited by the roadmap, cryptography review and manager

[nvme_driver.rs](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/nvme_driver.rs) · [admission.rs](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/libs/catalogue-pilotes/src/admission.rs) · [devices.rs](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/devices.rs) · [device_inventory.rs](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/device_inventory.rs) · [Catalogue](https://github.com/NaviStorm/NovaOS/blob/9ac2510853d98149863b2eb6079dd919a4e34ca8/novaOS/libs/catalogue-pilotes/README.md)

## Decision for review

Exactly **165 copies** were removed on the review branch. All five locks and supplier repositories are unchanged. Review 05B and 05C together. No merge into main.

[Named decisions](files.json) · [Recovery and checks](checks.json) · [Comparison](comparison.json) · [Replay and rollback](replay.md) · [SHA-256](SHA256SUMS)

| Reference | Commit |
| --- | --- |
| Common base | `53b4f40a147224782073e83781da569dac354ca0` |
| Last revision with copies, 05B | `9ac2510853d98149863b2eb6079dd919a4e34ca8` |
| Tested removal | `a863a01b669991e73988872da5eaa3acf41ba210` |
| [NovaDrivers](https://github.com/NovaOS-Foundation/NovaDrivers/tree/e362d17a641f6885f64853c5bf73e39f9bcebe25) | `e362d17a641f6885f64853c5bf73e39f9bcebe25` |

The tested removal tree is `5da9aaae8370f93cf37bf9ff4963ca2c6562f1a4`. The closing commits affect only the evidence directory. The [tip verifier](verify_tip.py) reports its commit, tree and manifest digest without a circular reference. Each new revision changes the integrator field and local checksum of the [technical receipt](receipt.json).

## Recovery and consumers

- Targeted recovery from the independent SSD checked three encrypted files and restored the bundle into a separate repository without alternates. Full strict Git verification passed with 57 commits and 656 objects. All 200 release digests and 14 recovery files were checked. The 165 paths and notice match in bytes, Git modes and object IDs across 05B, projection, release and recovery. The private evidence checks covered 145 entries from 05A and 80 from 05B. The earlier global restore remains the evidence for other histories. Local permissions and macOS provenance metadata were recorded privately. Git does not restore OS-managed attributes.
- Removed 131 sources or recipes, 26 vectors or package items, two attribute files and six documents. No blocked path. The [vector checks](vectors.json) agree across originals, recovery and assembly. All 11 Ed25519 signatures verified under the pinned example keys and all 11 mutations failed. Profiles, dependencies, ELF payloads and machines, two DATA vectors and reserved bytes were checked. No signing or new admission. [Effective attributes](export.json) and both Git exports match, including E2400 binary content.
- Kept `novaOS/LICENSE`, the catalogue’s `qualification-4b1.txt` and `qualification.txt`, and the manager’s `qualification.txt`. The SDK supplies the shared notice in the assembly. The index ends with eight direct links to the retained reports.
- Of 197 destinations, 12 current links were updated, 113 remain in indexed records, 69 originate in the six moved documents and three refer to the retained licence. Both line anchors were checked. The [index](index.md) provides usable targets even for pages protected by earlier digests. Relative paths in frozen documents may be absent from the current checkout. Cross-component links in isolated Drivers documents require the NovaOS context. No historical manifest was rewritten. Verify 05B at its original commit, including the build and test entry points updated since then. External sites were outside the link audit.
- The inventory separates potential readers from observed dependencies. It classifies 62 recipes, including 28 with Git references. Link numbers index the [05B matrix](https://github.com/NaviStorm/NovaOS/blob/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers/consumers.json) from zero. Revision comparisons, patches and historical campaigns retain their original context. The Linux identifier reader has a separate pinned Git input. Vector generators remain historical.
- Use Make or the checked `run` entry in the assembly. The 5E, 5W, catalogue, manager, 4D, model, E2400 and builder inputs keep their paths. Kernel-linked libraries, SDK clients and mixed identity, network, storage, session and test inputs retain their build order. No new cycle. The registry overlays three projections using its private index. The former 05B test read a checkout copy of `device_inventory.rs`. It now reads the immutable control object. The common fixture refuses to fill missing imports from the checkout.
- All nine secondary trees retain their own files and state. Inspection of links, recipe paths, dynamically built paths and open files found no suspended reader dependent on removed copies in the locations examined. The unrelated Time Machine SMB mount warning did not concern those local files.

## Differential qualification

| Coverage | AArch64 | x86_64 |
| --- | ---: | ---: |
| Source and dependency entries compared in 05C | 851 | 879 |
| Ordinary pairs from 05B including kernels | 55 | 57 |
| Witnesses and 4D actors paired in 05B | 3 + 2 | 12 + 2 |
| 05B rebuilds compared with 05A | 8 | 8 |
| Host binaries from 05A | 16 | 16 |

The two fresh assemblies share 8,108 identical files. Changes concern two test controls, navigation, evidence and receipt provenance. The [comparator](products.py) checks named inputs, directories, modes, 112 mixed inputs, 70 Cargo archives and Rust versions. It matches 40 generated dependencies per architecture to historical hashes. The [product list](https://github.com/NaviStorm/NovaOS/blob/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers/comparison.json) includes both kernels, the additional 5W PE witness and E2400 payload. The 179 binary results come from earlier fixed-path and fixed-profile comparisons. No affected product required a rebuild in 05C. Prefix changes may affect hashes.

New offline checks passed with all five suppliers. A [fixture](origin.json) lacking all 165 historical blobs assembled successfully and verified 7,021 other paths. Nine common tests passed. The [48 targeted cases](gates.json) match before and after removal, including seven positive controls and 41 refusals. Sentinel tools deliberately return nonzero when reached. Tested negative gates stop before tools, including parallel Make. A failed import publishes no valid receipt. The [registry](registry.txt) covers 862 paths, nine ABI tests including C/C++ headers, 48 selectors, 257 functions, 17 domains and five tests on 12 bilingual record pairs. An existing private timing filename interrupted the initial sequence. The previous record was preserved and the signature check succeeded under a distinct name.

The initial tip verifier (`37cef9af312d90c968e1712551bdb6a8a84af17b`) falsely rejected the attributes by comparing Python tuples with lists read from JSON. The fix compares serialized bytes with the unchanged original record. The [regression test](test_record.py) accepts that record and rejects a changed value.

Raw Cargo or rustc calls, scripts switching trees and hostile writers fall outside the checks. The local checksum detects accidental substitution and carries no signature. Use a private single-writer tree. The 152 host passes and one ignored test per architecture and tree in 05A remain historical results. Existing limits include the unexplained initial off-profile SIGTRAP, Homebrew libc++, 5U rustfmt, two unreproduced legacy SDK 0.2.0 ELF files and experimental profiles. No QEMU, hardware, performance or full historical replay. No activation or changes to ABI, capabilities, P9 or `build.rs`. A8 stays closed. The `33bfa7c6` freeze and suspended ports remain in effect.

One active migration. All 69 local branches, 50 GitHub branches and ten trees were retained to preserve history and suspended work. Initial free space was 515.01 GiB. The 30 GiB reserve was maintained. See the checks for interim measurements. Final remote identity and free space after disposal of intermediates are reported separately at closure.
