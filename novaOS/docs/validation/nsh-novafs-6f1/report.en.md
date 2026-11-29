# NovaOS v0.25.0 — Phase 6F.1 — Keyboard and storage on Q35

[Français](rapport.md) · [Reproduction and operator console](reproduction.md) · [QEMU observations](qualification-6f1.zip) · [Binary hashes](artefacts.json)

**The native USB HID keyboard and the NovaFS P9 volume run together on x86_64 Q35 with 512-byte and 4,096-byte sectors.** Input travels from the emulated xHCI keyboard through the userspace input driver and shell to the namespace service, NovaFS and the block driver. A fresh VM remounted the volume for both geometries. An independent NovaFS reader recovered identical binary and UTF-8 contents.

Git base `34c0e63661c83bbdb5be5d5acb13910f095b7dc0`. The new profile is `input-usb-nsh-6f1-us` with the `nsh-novafs-6f1` Cargo feature. The kernel retains the official version and all 48 selectors.

## Why Route was returned

The 6F `focus::admit` guard rejects a native keyboard on Q35 before probing the disk. The 6D verifier expects the entire VT-d root to belong to the keyboard, with one context and `GSTS=0xc4000000`. The standalone block driver expects an available unit where it can install its own root and interrupt table. Removing the guard alone would leave competing owners. The historical 6F profile ran again on the delivered kernel and rejected both geometries before any sector I/O. [Volume admission](../../../kernel/src/hardware/block/focus.rs) · [Keyboard verifier](../../../kernel/src/sched/process/ipc/input/native/vtd.rs)

## Lease contract

The QEMU harness owns the VM, its regular files, the private memory bank and handoff mailboxes. It establishes translation, queued invalidation and interrupt remapping before vCPU execution. After 5J PIO firmware initialization it hands the keyboard its USB route and ten pages. The kernel checks the profile type, epoch, requester and tables before accepting common ownership. Storage requires its own valid 6F grant, matching geometry and VirtIO `GET_ID`. Each lease keeps its original owner and scope. [VT-d authority](../../../kernel/src/hardware/block/shared.rs) · [6F volume lease](../../contrat-volume-6f.en.md)

| Observed resource | USB HID keyboard | NovaFS volume |
|---|---|---|
| Requester and domain | RID `0x10`, DID 6 | RID `0x30`, DID 1 |
| DMA memory | Ten 4 KiB pages in the NVDIMM bank | Seven separate pinned frames in system RAM |
| Device permissions in increasing IOVA order | R, R, R, W, RW, R, R, R, W, W | R, R, RW, R, W, W, R |
| Interrupt | MSI-X 0, IRTE 5, vector `0x54` | MSI-X 0, IRTE 4, vector `0x51` |
| Source and destination | Exact source ID validation, fixed delivery to CPU0 | Exact source ID validation, fixed delivery to CPU0 |

The root, QI ring and IRTA keep their addresses. The supervisor serializes updates and verifies both owners and each page's permissions. The keyboard requires a new interrupt and the matching submitted TRB before delivering a report. The block driver retains its interrupt completion path. Bounded status reads check hardware acknowledgements. Userspace actors retain their existing IPC capabilities. [Block routing](../../../kernel/src/hardware/block/vtd.rs) · [Native input](../../../kernel/src/sched/process/ipc/input/native.rs)

Withdrawal stops submissions and completes the accepted transaction. The harness stops the xHCI endpoint, disables its slot and confirms the controller halt. The kernel independently reads the halt indication, masks the source, checks its PBA, removes the individual IRTE, waits for a hardware `WAIT` completion and checks local IRR and ISR. Storage reuses its own drain, block-function reset, mask and purge. Translation removal targets the requester's context and its domain IOTLB with read and write drain. Each batch has an increasing completion sequence in a page inaccessible to the devices. Missing evidence leaves affected resources pinned. [Intel VT-d descriptors](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf) · [QEMU intel-iommu model](https://qemu-project.gitlab.io/qemu/system/invocation.html)

The input driver also queues end and detach records on the session's private FIFO. In an early keyboard withdrawal test, the end record could time out while the foreground shell was waiting for NovaFS. An already accepted command can now finish after input closes. The owner retains the ability to revoke storage separately.

## Results on 29 November 2026

| Test | Independent observation |
|---|---|
| Nominal path, both sector sizes | Command status, navigation, copy, rename, deletion, pipeline, script and FR/EN manuals. Two boots per geometry. Both P9 anchors verified and all three file digests recovered after remount. |
| Disk withdrawn first, both geometries | The keyboard kept its ten pages and route. A fresh `cat /marque` returned 11. `echo SURVIVANT` succeeded. The retired volume's counters stayed constant. On explicit exit, `nsh` returned 5 when its final filesystem `CLOSE` reached the revoked capability. Both hardware withdrawals completed. |
| Keyboard withdrawn first, both geometries | A running 4 MiB copy completed on the same volume. After withdrawal with 4,096-byte sectors, QMP counted 2,588 additional reads, 4,161 writes and 1,036 flushes. The independent reader recovered identical source and destination files. |
| Withdrawal during a real IRQ handler, 4,096-byte sectors | Two additional boots. A TCG execution breakpoint captured the first instruction of the correct handler. At the withdrawal request, LAPIC showed `ISR=[84]` for the keyboard or `ISR=[81]` for the disk. After withdrawal the source was masked, PBA empty, the vector absent from IRR and ISR, and the peer progressed. |
| Admission denials | Stale boot epoch, foreign RID, wrong volume identity, NOVALOGS storage type, missing profile marker and a NOVALOGS receipt presented to the keyboard. The data volume saw zero sector operations before admission. |
| Missing evidence | An unexpected keyboard source mask stopped the session and pinned the seven disk frames. Withholding the controller halt notice retained all ten keyboard mappings in quarantine and allowed independent disk retirement. |
| Operator console | A foreground pseudoterminal sent real keystrokes through xHCI. `cat`, `cp`, `df` and end of input succeeded with host exit 0. Operator input stays in memory. |

Offline replay of the ten positive boots reconciled **40,416 interrupts**, **647,075 translations** and **210 WAIT completions** with table snapshots, emulator events and guest IRQ counters. These are counts from the archived runs. Each boot used 45 descriptors including 21 WAITs. After the initial handoff, the only VT-d register writes advanced the QI tail. The internal SATA disk, separate VirtIO NOVAOS/NOVALOGS disk and unattached backend kept their hashes and zero read, write, FLUSH and UNMAP counters. [Offline verifier](../../../tests/nsh_6f1/verify.py)

**Regression coverage.** ArmVirt ran the native path and remount for both geometries, with seven acknowledged page unmaps on retirement. The existing Q35 serial-input profile kept its volume isolated and its second medium intact. The 6D and 6E guest witnesses passed on both architectures. The 6B.1 and 6C profiles reached R00 with four vCPUs. 6C rejected NOVALOGS without a lease. Those two historical profiles already showed 12 firmware reads before their observation interval and no additional internal I/O during it. Host suites ran 29 Rust tests under native ARM64 Darwin and another 29 under Rosetta, the ABI registry checks, six 6F contract tests and five new observer test groups. The 6F archive replay covered 38 cells and 22 reference suites or witnesses.

## Resources and limits

The harness reserves a 2 MiB NVDIMM. Common metadata occupies 13 pages or 52 KiB, including both domains' page tables, the IRTA, QI ring and completion page. The ten keyboard pages use another 40 KiB inside the reservation. The seven disk frames add 28 KiB in system RAM. Monitored free disk space exceeded 333 GiB across 17 functional cells. The monitors observed no external QEMU process in these cells. Counters characterize functional behavior. Performance and transaction semantics retain their 6F scope.

Qualification covers the Q35 laboratory topology, one vCPU, one VT-d remapper, xAPIC, 4 KiB pages and ATS disabled. QEMU owns the initial handoff and xHCI lifecycle. The separate NOVALOGS medium was protected without an active lease. Three simultaneously active leases, readmission after quarantine and physical hardware remain unqualified. A8 stays closed. The trace observes the permissions cached in the translation entries. Withdrawal was exercised in both orders and with each IRQ in service. An indefinitely blocked foreground application can require explicit storage withdrawal or service supervision.

The qualified Q35 medium has SHA-256 `769974e285bc1d583d20c72689148605d59d9292fd4bade7243d8bbb9d2875a9`. The durable archive retains the kernels, userspace actors, media and verification results. [Archive inventory and hash](artefacts.json)
