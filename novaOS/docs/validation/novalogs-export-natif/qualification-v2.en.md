# Native NOVALOGS v2 on Q35 · 2 December 2026

**After ExitBootServices, the kernel automatically wrote BOOT0001, verified all five files and reached its terminal halt.** The x86_64 lab image is byte-identical to the previous campaign. This change adds the bench authority and independent measurements. The hardware diagnostic reached its own refusal because this Q35 configuration has no compatible Ethernet driver. Persistence succeeded. [Français](qualification-v2.md) · [Synthetic evidence](preuves-natives-v2.zip) · [Reproduction](reproduire.md)

## Three observations on the same boot

1. **Before handoff**, the bench identifies the USB load from the ESP and checks the PE, ELF, VM, exclusively held backing file and its continuity on direct port 1, LUN 0. All 2,393 inherited transactions have completed. The xHCI controller is halted and VT-d tables match. From the successful EBS return to the terminal breakpoint, the debugger monitors all 43 Boot Services function entry addresses published by this Q35 firmware. None was reached.
2. **At the kernel’s request**, the bench checks the current challenge and lease, verifies that BOOT0001 is entirely blank, then signs in the Ed25519 domain `NovaOS/QEMU/NOVALOGS/post-EBS/v2`. The signature binds the challenge, epoch, VM, backing-file incarnation, component digests, DMA loans and tables, rings and generation. Three signed LBAs and five fixed lengths in this version determine the exact extents. The guardian checks them against both GPTs and FAT copies. The logging service receives neither the signing key nor a general-purpose block address.
3. **After consuming the receipt**, the kernel checks CSW completion, tags and byte-for-byte readback. The NBD guardian performs fsync and checks the hash of each chunk read back before accepting the next write. It verifies all four SHA-256 digests before accepting the final marker. QEMU’s SCSI decoder records opcodes and LBAs, the USB trace records submission and completion, and QMP provides device counters. The offline verifier replays captured sectors on a private memory view of the initial image and checks the entire disk digest.

| Nominal boot measurement | Result |
|---|---|
| Logical file lengths | RAPPORT.JSON 4,095 bytes, JOURNAL.TXT 1,719, COLLECTE.BIN 5,254, MANIFEST.JSON 164, SHA256SUMS 316. Total **11,548 bytes**. |
| BOT transport | **8 WRITE(10), 8 SYNCHRONIZE CACHE(10), 8 READ(10)**. 14,336 bytes written and read back. All 24 commands completed. |
| Changed 512-byte sectors | **70706–70713, 70770–70773, 70898–70908, 72947–72951**, inclusive. The marker occupies the final LBA 72951. All other sectors match, including GPT and NOVAOS. |
| Complete 71,303,168-byte disk SHA-256 | Before `a4fac80fe582fa03aca297258e08340f3ee31c232d87878dca4802ca73686964`. After `198e59ffa1b04e8c548338faf50181620df590f2aaca10cdf524d1b4d14942aa`. |
| Host timing | **95.7 ms** from the first WRITE to final readback at the guardian. **142.8 ms** from handoff to the terminal breakpoint, including debugger overhead. One observation. |
| Drain | Both bulk endpoints advanced by 32 TRBs. The event index advanced from 366 to 430, consuming 64 events. No transfers remained in flight. Next TRBs were unpublished, the controller was halted and the DMA root and tables remained unchanged. |
| Interrupts and storage | The global xHCI interrupt enable was clear. Local IMAN retained its inherited value of 3. SATA and NVMe witnesses recorded zero reads, writes, flushes or unmaps. Their contents were also checked byte for byte. |

## Refusals and integrity

| Lab case | Outcome checked |
|---|---|
| Replay of the nominal receipt | The challenge changed, no sectors were written, QR fallback ran. A second consumption at the issuing authority was also refused within the nominal session. |
| Expired receipt or corrupted signature | Two separate boots, zero writes and QR fallback. |
| Contradictory incarnation at handoff | The scope observer withheld the receipt. The kernel reported an absent lease. Every sector was unchanged. |
| Replacement after signing | The bench detached the original medium and attached a clone at the same port before consumption. Revocation and QR fallback followed. The clone recorded zero I/O. Both media retained their initial digests. |
| Occupied BOOT0001 | A new VM booted from a copy of the complete nominal post-export image. The bench refused to sign for the occupied slot. The existing report was unchanged. |
| First FLUSH failed | The guardian returned an error before fsync. Four sectors of the first data chunk remained visible. The slot was interrupted, the marker sector remained blank and the kernel displayed QR fallback. |

One temporary inactive 5M OVMF store served the eight sequential boots of the final campaign. All four trust databases were checked before and after each boot and the original was checked when the temporary store was removed. The kernel, port and public key belong to the lab profile. The 17 guardian host tests passed on native Darwin ARM64 and x86_64 under Rosetta. Both historical 6C boundary tests passed and the 28 archived historical-domain boots were independently verified.

**Bench correction.** During a preliminary replacement test the verifier tried to read final QMP statistics for the detached USB backend. QEMU removes that backend on device_del. The corrected verifier uses its last counters before detachment, a full comparison of the backing file still held by the guardian, and the final counters and digest of the clone. The guest had already reported refusal and completed QR fallback.

**Limits.** The observation covers one Q35 VM, one admitted medium incarnation and one slot. The bench keeps the pages pinned after halt. Invalidation for reassignment to another owner remains unqualified. The durability boundary is the backing file’s fsync. Boot Services monitoring covers the entries published by this OVMF. No physical medium was prepared. Physical Ethernet A8 remains closed.
