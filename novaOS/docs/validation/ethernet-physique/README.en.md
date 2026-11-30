# PCI Ethernet driver qualification · 30 November 2026

The same x86_64 Live image selects two Rust driver families. Its user ELF binaries exchanged frames through Ethernet v1 in the laboratory. The 82574L also ran against the independent QEMU controller. Killer E2400 B0 and I219-V13 TGP have model evidence. The recommended decision is to keep A8 closed for physical Ethernet. [Français](README.md) · [Driver scope](../../ethernet-physique/README.en.md) · [A8 dossier](../../ethernet-physique/a8.en.md)

## Exact artefact

| Item | SHA-256 |
|---|---|
| 68 MiB GPT image, 71,303,168 bytes | `298759e59200a6e616203918eadbba65a03a8436f1c9051e95658f779f62403d` |
| Compressed image | `24b37ee7d077667db0c502751884b5b326b2b09d497f87b9270c64793a0d7a77` |
| `EFI/BOOT/BOOTX64.EFI` | `534af5bff075acdf191d0306d1ccb8da2503341fc04439745b1c757f47770039` |
| ALX ELF, 33,256 bytes | `32317b0abb4a807dadbe0e295fbf1f06ee2c6a2ef651833d96752690d68e72c9` |
| e1000e ELF, 33,256 bytes | `8a25e4d10449d9bc859250b39cf89ac0233e01b1157212aa0eb760da7c562723` |

Two separate builds produced identical bytes. Independent FAT32 inspection found the removable EFI and licences in NOVAOS and 24 empty preallocated files in NOVALOGS. The inner signatures use public laboratory vectors. The Live image performs passive selection. The Ring 3 harness launches the same ELF binaries under the instrumented guest kernel. [Download](novaos-ethernet-x86_64-68mio.img.gz) · [Manifest](image.json) · [Evidence checksums](SHA256SUMS)

## Results and limitations

| Test | Observation | Scope |
|---|---|---|
| Linux tables and signed catalogue | 113 e1000e and 7 ALX IDs. Ten implemented device/revision pairs match the signed manifests. Remaining entries stay inactive. | Three profiles. Selection coverage alone cannot qualify related silicon variants. |
| Native Darwin ARM64 and Rosetta x86_64 | 11 driver and 11 EFI tests per architecture. 520 TX/RX cycles per profile per architecture. Ring wraparound, saturation, replayed and foreign writeback, mapping rights, PHY identity, errata, RX errors and revocation covered. | Host memory and descriptor representation. |
| Four Ring 3 processes on Q35 | Three profiles and two Ethernet transports, each with 288 round trips, 1,728 total. Eight injected failures refused. Derived channels were unusable and CPU resources returned. 5.176 s for the suite. | Separate synthetic broker/device. Faults cover revision, PCI/PHY identity, ownership, sequence, IRQ cause, incomplete handover and link timeout. |
| Q35 82574L and isolated peer | 36 frames each way, 28,332 bytes each way. Sizes 60 and 1,514 bytes. The capture confirms the transformed peer reply. 221 private messages, 0.8506 s of broker handling. Outgoing/reply intervals in the PCAP were 42/79/130 µs minimum/median/maximum. | One TCG run. Intervals describe the peer at the capture point. The laboratory QTest broker has authority over the device. |
| Memory and VT-d | ALX budgets 259 × 4 KiB (1,036 KiB), Intel 258 × 4 KiB (1,032 KiB). Three independent page-table walks on 82574L recovered 128 read-only TX, 128 write-only RX and two mixed descriptor pages. SATA domain 2 remained closed with identical hashes. Eight RX buffers were still posted on shutdown. All 258 DMA pages stayed pinned until VM teardown. | IPC uses 8 or 11 CPU pages depending on transport. DMA page reuse and concurrent active SATA traffic remain unqualified. |
| Cold 82574L | One 114-byte frame each way, actual PHY restart, ICR `0x80000083`, INTx transitions and local MAC reset. Zero SATA reads, writes or FLUSH during driver testing. | QEMU device, inert vCPU for this fixture. Device line transitions do not establish physical interrupt-handler delivery. Remapped MSI was modelled only, MSI-X is refused. |
| VirtIO-net on Q35 and ArmVirt | Seven runs per architecture, 14 total. Historical Ethernet v1, ARP/NDP and ICMP, IPv4/IPv6, TCP4/TCP6, UDP, configuration and DHCP/DNS. 49 additional host network tests per architecture. Independent PCAP replay. | The Q35 witness was intact. The ArmVirt volume was read back identically. ARM profiles exposing read counters recorded 448, 513 or 525 reads, with zero writes. |
| ABI | Generated registry checked, 48 selectors, 9 registry tests passed using Apple Clang. | The first attempt with Homebrew LLVM 23 picked up incompatible Darwin C++ headers in freestanding mode. Apple Clang 21 compiled the same tests for both targets. |

OVMF presented two Intel controllers in a single boot. The diagnostic selected the 82574L `8086:10d3`, reported an unknown profile for the 82540EM `8086:100e`, refused activation and completed its inventory. The second link captured zero frames from reset. [Journal and counters](efi/deux-familles.json) · [Capture of the refused controller](efi/hors-famille.pcap.gz)

The independent 82574L device exposed two issues. Extended RX descriptors need the matching RX control mode. TXQE can accompany TXDW. The driver now selects the required mode and requires DD on the expected descriptor before returning a TX credit. The retained Ring 3 runs and captures use the corrected binaries. [Guest models](modeles/invite.json) · [Integrated 82574L](82574/integre.json) · [Peer capture](82574/integre.pcap.gz) · [Cold controller](82574/froid.json) · [Network regressions](virtio/resultats.json)

## Secure Boot outcomes

| Q35 OVMF policy | PE | Observed outcome |
|---|---|---|
| Secure Boot off | Exact PE in the image | 82574L selected, activation refused, inventory completed, CPU halted. Separately, an altered ALX manifest signature or Intel package both caused internal refusal 6 and halt. |
| Secure Boot on, original 5O store | Same intact PE | USB `Access Denied`, SATA fallback attempted, no bootable option. NovaOS did not enter. |
| Secure Boot on, disposable store with its sole additional Authenticode digest | Same intact PE | EFI admitted, Secure Boot on reported, internal signatures checked, profile selected, activation refused, inventory completed, CPU halt observed. |
| Same disposable policy | One changed byte in the embedded ALX signature | Different Authenticode digest. USB `Access Denied` before EFI entry, SATA fallback and no bootable option. |

The only added `db` entry is `db41cef3751a9e5aa95be7c6fbc09192b0ed4ddea72f684a0f0809d2136f5ff8`. All six variables and their metadata were compared. The 540,672-byte store differs in 189 serialized bytes. The sole policy change is the additional SHA-256 entry. `PK`, `KEK` and `dbx` retained their contents, attributes and timestamps. All four policy databases were read back after every boot. The original compressed 5O fixture retains its hash. The modified flash is disposable. [Before/after and trials](efi/secure-boot.json) · [Original policy rejection](efi/secure-initial-refus.txt) · [Substitution rejection](efi/secure-modifie-refus.txt)

For both admitted boots, the firmware performed six SATA reads (4,608 bytes) before EFI entry. Counters did not change from entry to halt. Recorded events showed no SATA, USB, Ethernet or PCI/VT-d write activity in that interval. Six APM writes from firmware services occurred during the STANDARD diagnostic. Both Secure Boot rejection paths produced **58 SATA reads, 46,592 bytes, zero writes** during firmware fallback. The storage witness remained intact. OEM Secure Boot admission, protection of memory before loading and physical storage I/O on the MSI and Dynabook remain unqualified. [STANDARD](efi/live.json) · [Internal refusals](efi/refus.json) · [Fallback counters](efi/secure-modifie-qmp.jsonl.gz)

## Reproduction

Run the following command at the repository root to verify the image, its payloads, hashes, packet captures and raw QMP counters offline. Host tools include Python and tcpdump. Rebuilding uses stable Rust 1.99.1, the Darwin/ELF/UEFI targets and QEMU 11.1.3. The Linux source checkout is read-only. Each stage requires a fresh directory within the same private OS-build subtree. The harness takes the shared NovaOS QEMU lock. [Reproduction commands](../../ethernet-physique/reproduction.md)

```sh
python3 -B novaOS/tests/ethernet_pci/preuves.py
```

The private guest kernel builds use `48f4367cefcf1d483a1f46a85c1c5d679702f85c` as their base. All 14 VirtIO `commit_sources` fields identify this revision. The DHCP/DNS summary retains its collector’s historical comparison base `2fa57e6…`. The shipping kernel, ABI, version manifest, NovaFS and existing network profiles were preserved. Instrumentation is applied to an isolated build of the guest kernel. The compressed Live image is the only retained campaign disk image. It identifies the exact artefact admitted by hash. The scripts, packet captures, observations and hashes reproduce the other disposable fixtures.

## Laboratory cleanup

The campaign intermediates occupied 3,913,560 KiB allocated (3.73 GiB). Their private OS-build directory was removed after verifying the 53 sealed files in the Git index, checking open files and releasing the shared lock. Offline replay then passed from the delivery alone. The internal volume reported 522.61 GiB free at the start, 514.98 GiB before cleanup and 520.55 GiB immediately afterwards. APFS measurements include other activity on the volume. The disposable OVMF stores were removed. The original published 5O store remains the reproduction input.
