# Common passive Ethernet candidate for MSI and Dynabook

**1 December 2026.** The same x86_64 image reached the passive verdict and local halt on Q35 with Secure Boot on and off. Independent observations covered the first EFI instruction, both userspace contexts, SATA counters and displayed pixels. Passive and active A8 remain closed on both PCs. [Français](README.md) · [Per-machine operator procedures](../../ethernet-physique/admission-passive.md#english-operator-procedures) · [Active hardware gates](../../ethernet-physique/admission-reseau.md#english-acceptance-record)

## Delivered image

| Artifact | SHA-256 |
|---|---|
| Full Kingston image, 4,005,560,320 bytes | `fc1bbe42a3b14d71c9a4c66056065a439d72555a76f1efe072ebc1ea5b81da58` |
| Uncompressed reference, 71,303,168 bytes | `e16202e5e8fe65509b9db590a80100bd91e597f7e9899b1072b4b988d5801c59` |
| Entire first EFI file | `372dd3c3eb63966c2fa853c8542dd5fdc06e257dbb5273d60fee1fbe9af8473b` |
| PE Authenticode digest | `6105e61053e93632094bfd1bc89d6bce9e251db3bc928377c9d34e5c4793e473` |
| Kernel including manager, catalogue and both drivers | `ca836de3e4d12edd6a9b136ad4520b3d49f0a0c3ff2c8c5356358d7341dcdb69` |

Two independent builds from Limine 10.8.5 and the source tree produced byte-identical full-size images. Reconstruction from the compact reference also matched byte for byte. Checks cover primary and backup GPT, both FAT32 filesystems, the removable EFI boot path, every NOVAOS file and all 24 empty NOVALOGS slots. The sparse delivery file is held in the sibling directory `OS-archives/a8-developpement-physique/novaos-a8-developpement-4005560320.img` until an approved replacement supersedes it. [Compact image](novaos-developpement-68mio.img.gz) · [Evidence checksums](SHA256SUMS)

## Trust policy and fixes

| Profile | Admission and trust |
|---|---|
| Development, Secure Boot off | Firmware hands over without authenticating the first EFI. The loader checks its configuration and kernel. The manager checks policy, Ed25519 manifests, permissions and the driver ELF. The display explicitly reports reduced trust. Successful userspace identification admits only the passive verdict. |
| Development, Secure Boot on | Firmware must admit the first EFI. The OVMF lab copy admits only one additional PE digest in db. The internal checks and denial of hardware activation are identical. Indeterminate boot state or an inconsistent inventory fails closed. |
| Production | Secure Boot compatibility is required for v0.30.0. OEM admission of the exact PE, a distinct production authority, rotation, revocation and version policy remain outstanding. Microsoft certification is deferred. The laboratory store and roots remain limited to QEMU. |

The old kernel reported a Secure Boot failure even after a driver had been successfully identified with Secure Boot off. The corrected verdict reflects driver identification and reports boot trust separately. The kernel refuses an inventory with no compatible driver identified. Limine 10.8.5 also called SetVariable for `LimineLastBootedEntry` during autoboot despite `remember_last_entry: no`. That call was removed from the candidate loader. Its BLAKE2b-bound configuration covers the entire kernel. In both modes the manager verifies the driver package against the same immutable bytes subsequently executed at Ring 3. [Loader](../../../boot/preparation-a8/limine.patch) · [Kernel admission](../../../kernel/src/admission_a8.rs)

## Observations

| Scope | Results and remaining limits |
|---|---|
| Q35, TCG, 384 MiB, one vCPU, xHCI USB, internal SATA witness | Manager and e1000e 82574L `8086:10d3` executed at CPL3 with matching executable segments in both boots. Unknown `8086:100e` remained unclaimed. Zero activations and zero frames on either NIC. Independent framebuffer decoding recovered 20 lines with Secure Boot on and 21 with it off. HLT, WP and NXE were observed. |
| SATA and PCI | Six firmware SATA reads, 4,608 bytes, before EFI entry. Zero additional reads, writes or flushes through halt. The SATA witness retained its digest. Two xHCI PCI COMMAND writes occurred inside ExitBootServices, both writing 7 over 7. VT-d translation was off on this profile. Previous attribution identified the firmware callback; an earlier rejected PE led to 58 fallback reads. These are Q35 observations. [Historical attribution](../a8-diagnostic-final/README.en.md) |
| Flash | The active copy contained OVMF’s `certdb=04000000` and `VendorKeysNv=01` by the first EFI instruction. Both already existed in the reused inactive copy. PK, KEK, db and dbx stayed in their approved state. An execution breakpoint on SetVariable recorded zero calls from EFI entry to halt. In each final run, the entire flash file matched at first EFI entry and after halt. |
| Host tests and regression | On each of Darwin ARM64 and Rosetta x86_64, 11 driver, 12 catalogue/console, three handoff and five capability tests passed. VT-d replay covered three contexts and four leaves; IRQ replay covered eight snapshots. Nine ABI tests verified the existing 48 selectors. Twelve Python guard tests passed. ArmVirt evidence was re-read against the archived guest and capture, 20 frames to the peer and 32 back, with an unchanged protected volume. The changed x86_64 loader did not require a new ArmVirt boot. |
| MSI and Dynabook | Host tests exercise selection of ALX E2400 and Intel I219-V13. Execution on those physical controllers, PHY ownership, IRQs, DMA isolation and internal I/O require per-machine evidence. A remapper can cover both NIC and storage. Resolve requesters, aliases, protected pages and IRQ routes and prove independent draining, invalidation and revocation before activation. Keep uncertain resources quarantined. |

The earlier inactive run used an intermediate PE. It exposed Limine’s write and two OVMF authenticated metadata creations and remains a counterexample to the policy in force at that time. The later approval covers the stated values, GUIDs and attributes. The reused inactive copy retained its old Limine variable unchanged. The active copy contained no such variable. A first observation attempt on the corrected inactive PE missed its load address on the reused store. The complete observation was taken on that same store at the measured address. Both temporary stores were deleted after checking original hashes, recorded flash entries and open readers. These observations apply to the pinned firmware and observed boots. [Counterexamples](contre-exemples.json) · [Active admission](admission-active.json) · [Active boot](actif.json) · [Inactive boot](inactif.json) · [Cleanup](fin-magasins.json) · [EDK II initialization](https://github.com/tianocore/edk2/blob/edk2-stable202408/SecurityPkg/Library/AuthVariableLib/AuthVariableLib.c)

An offline single-byte mutation in the final PE executable section produced a different Authenticode digest from the only admitted addition. This PE has no embedded signature. The firmware rejection of a modified PE was observed on the previous candidate. [Final PE mutation](mutation-pe-hors-ligne.json)

## Offline reproduction

From the repository root, use a fresh regular file under OS-build and the font8x8 0.3.1 glyph source. Reconstructing the image and reading the evidence require no VM. A new live campaign requires destination-bound, single-use approvals for store preparation and execution, one private bank per profile and the shared QEMU lock. The builders do not issue approvals. [Q35 harness](../../../boot/preparation-a8/developpement.py) · [Candidate builder](../../../boot/preparation-a8/candidat.py)

```sh
(cd novaOS/docs/validation/a8-developpement-physique && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/boot/preparation-a8/geometrie.py --developpement --octets 4005560320 ../OS-build/candidat-neuf.img
python3 -B novaOS/boot/preparation-a8/relire_developpement.py --police "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
python3 -B novaOS/boot/preparation-a8/relire_final.py
```

MOE recommendation: review the MSI passive dossier first and the Dynabook dossier second using the same image. Each run needs independent authorization. Closing v0.25.0 requires successful Ethernet qualification on both physical computers.
