# Early kernel memory refusal and PCI inventory

The common passive image is **4,005,560,320 bytes**, full SHA-256 `2d20959e0038442ab5c37fc4ec473f4c308cce63911856c19884dce1d1a29ae0`. The archive is `OS-archives/correction-r02-inventaire-pci/novaos-passif-4005560320.img` alongside the repository. Two disk builds from the same staged inputs matched byte for byte. Physical network admission remains closed.

## Memory handoff

The last published “Limine topology” milestone precedes the call to `Memory::init` on the bootstrap processor. R02 is emitted when that function returns an error. Reading the initial handoff has a separate R01 code. NovaOS scheduler entry and secondary processor startup occur later. Both menu entries use the same hash-checked ELF. Standard adds `sans-qr`. Before ExitBootServices the QR path collects extra PCI records, allocates a trace buffer and publishes an extra Limine response. Display timing occurs after kernel memory setup.

On the historical Q35 candidate with 384 MiB and APIC IDs 0/2/4/6, both unmodified handoffs booted. Each real map contained 40 entries. Only indices 21 and 22 differed. QR used 8,192 additional bytes of bootloader-reclaimable memory in place of usable RAM. The executable range stayed at 0xCD17000 with length 6,254,592 bytes.

The lab split an existing executable/modules descriptor at offset 4,224 while preserving its type, total physical range and contents. In the old kernel both fragments rounded to the same 4 KiB boundary page. The second HHDM insertion failed with `Occupied`, producing R02. The subsequent image check also required a whole page within one descriptor. The fix groups contiguous same-type ranges before rounding and checks page coverage across fragments. Translation, permissions and alias checks still apply. The Limine protocol permits unaligned executable/modules descriptors. [Limine memory map](https://github.com/limine-bootloader/limine-protocol/blob/trunk/PROTOCOL.md#memory-map-feature)

The physical MSI photo does not contain its Limine map or the inner error. The injected cause is proven under Q35. The reason that QR succeeded on the MSI remains unconfirmed. A future authorized physical run should record the operation, error and address on the new R02 screen and compare both entries on the same medium.

## Physical inventory

- MSI 8086:1910 rev 07, PCIEXBAR E0000001, MCHBAR FED10001. The Intel Sunrise Point-H SMBus function 8086:A123 at 00:1f.4 has Windows resources DF32A000–DF32A0FF and F040–F05F (I/O). The failing operation was global PI GCD validation. The old loader retained the last function and BAR detail 0424 (index 4, configuration offset 0x24). The new loader clears this attribution, refreshes the EFI map after PCI pool operations and reports the global substep.
- Dynabook 8086:9A14 rev 01, PCIEXBAR C0000001, MCHBAR FEDC0001. Intel SPI 8086:A0A4 at 00:1f.5 has Windows allocation FE010000–FE010FFF. Stage 16, detail 0010, cause 8 identifies BAR0, offset 0x10, and End Tag without the required memory resource. The Windows allocation cannot prove boot-time ownership. Previous EFI prefixes (17/25 and 23/30 pages respectively) end before the relevant functions. The new photo includes both BAR words and the first two readable descriptor bytes. No SPI, SMBus or flash probing was added.

GCD subcodes 1–5 identify duplicate/null table, header or CRC, inaccessible entry point, map call and array access. Codes 6–10 identify type, zero length, ordering/overlap, overflow and EFI map refresh. For code 2 the raw fields give readable bytes, signature and header size/CRC when available. For 6–9 they give base, length and index/type. Failure data cannot grant an MMIO range. Both physical admissions need additional evidence.

## Qualification

Both menu entries reached the passive verdict with the split map and APIC IDs 0/2/4/6. Q35 ran 1, 2, 4, 6 and 8 vCPUs. The six-CPU topology had IDs 0/1/2/4/5/6. Eight vCPUs exercised x2APIC. Other nominal profiles exercised xAPIC. The bench compared terminal pixels, captured QR pages and verified USB, SATA and NVMe counters and disk hashes. At 192 MiB Limine exhausted its high memory allocator during ELF loading, before kernel entry. The one-vCPU test succeeded at 384 MiB. ArmVirt/GICv2 ran the scheduler and rendezvous on 1, 2, 4 and 8 vCPUs. The lab checked trust databases around each boot and removed temporary variable stores. Native ARM64 and Rosetta ran the C EFI fixture and 29 Rust tests each. ABI generation and the 48-selector count passed.

Follow the previous build procedure and add `--r02` to the Q35 runner. The historical disk is read-only input. The debugger changes only the synthetic Limine description in the disposable guest. Use this candidate’s hash for any future authorized operation. No physical test was performed. [Build procedure](../vtd-collecte-decodeurs-physiques/reproduire.md)
