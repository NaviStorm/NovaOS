# R05 · Physical results, 5 December 2026

[Français](physique.md) · [Evidence replay](controle-photos.md) · [Memory matrix](memoire.md) · [Earlier Q35 comparison](qualification.md)

The owner confirmed six successful passive boots of `6fee4ac8744d958c6cc84b1846a53cbb058d5f7b`. Reading the entire archived image again yielded 4,005,560,320 bytes and SHA-256 `e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5`. The owner supplied the association between this image and the trials. Individual stick identity, full stick readback and return to Windows were unreported. Integration awaits the final MOE decision. A8 remains closed.

| Machine | STANDARD | Zstd QR | Raw QR | PCIe | Readable DRHDs | Verified unmaps |
|---|---|---|---|---:|---:|---:|
| MSI GE62 6QC | IMG_5722 | IMG_5723 | IMG_5724 | 16/16 | 2/2 | 4,999 |
| Dynabook TECRA A50-J | IMG_5725 | IMG_5726 | IMG_5727 | 21/21 | 4/4 | 8,857 |

Both STANDARD pages agree with the QR sheets on shared fields. Zero uncertain unmaps and zero active drivers. The left edges of the compressed photographs crop the start of the verdict but show its successful ending. The owner confirms modes and results. The QR payload carries the PCI records and native appendix. Timings, the R05 witness and SMP masks are outside this payload.

## Physical watchdog evidence

In IMG_5722 a bootstrap processor timer interrupt observes **34,361,347,280 cycles** at withdrawal **4,362**, exceeding the former global threshold of 2³⁵ by 1,608,912 cycles. The previous calculation would have refused this run. The [corrected monitor](../../../kernel/src/suivi_inventaire.rs) credits distinct verified unmaps within the deadline. Inventory reaches 4,999 unmaps and the passive verdict. All three modes succeed. This confirms the practical effect of the watchdog defect and its correction on the physical path after reproduction on Q35.

The first guest change exposing the defect was `5ed7763d`. Isolated reads beyond the GM107 veto extend the work preceding secondary CPU launch. Alias searches took about 16.98 seconds in this run. Timings are inclusive. Withdrawal 4,362 belongs to the corrected run. IMG_5721 lacks cycles and an internal cause. The original estimate of one to two seconds remains unexplained against 14.91 seconds at the historical clock rate. Exclusive attribution of that earlier stop remains uncertain.

## SMP evidence

The [passive path](../../../kernel/src/main.rs#L147) waits for the full ONLINE mask of discovered CPUs. Each secondary signals entry into the [scheduler](../../../kernel/src/sched/mod.rs#L648). [Admission](../../../kernel/src/admission_a8.rs#L1052) rechecks the mask, calibration and at least two local interrupts. Secondaries must acknowledge parking down to the bootstrap CPU alone before display. The six successes confirm this synchronization for the discovered set.

The STANDARD photos show pages 2/3 and 3/4. The first page with actual count and live mask is missing. Earlier counts of four and eight imply expected masks `000F` and `00FF` if rediscovered. This path terminates in `executer` before the separate [smp_test call](../../../kernel/src/main.rs#L332). These boots therefore never exercise the [worker rendezvous](../../../kernel/src/sched/smp_probe.rs#L84) with ARRIVED and DONE. QEMU cannot supply those physical measurements.

## VT-d readings and activation limits

| MSI unit | Stable decoder read twice | VER | CAP | ECAP | GSTS / FSTS |
|---|---|---|---|---|---|
| FED90000 | GFXVTBAR FED90001 | 10 | 01C0000C40660462 | 0000007E3FF0505E | 0 / 0 |
| FED91000 | VTVC0BAR FED91001 | 10 | 00D2008C40660462 | 0000000000F050DA | 0 / 0 |

Values are hexadecimal. Enabled decoders match both DRHDs. GFX covers integrated graphics at `00:02.0`. VTVC0 covers 15 functions including discrete graphics, Ethernet, xHCI and storage. Both advertise VT-d 1.0, SAGAW 04, 39-bit MGAW, queued invalidation and interrupt remapping with extended IDs. Capabilities differ, including ECAP.DT on GFX alone. Future configuration must use each unit’s own capabilities. [Intel VT-d 5.0, chapter 11](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=243)

On MSI, TES, RTPS, QIES and IRES read zero. STANDARD reports absent root, queue and interrupt table addresses. Zero FSTS describes that sample. The evidence covers isolated CPU reads. Both bridges show ACS CAP 000F and CTL 0000. Aliases, peer routing, RMRRs and GM107 VSEC effects require resolution before ownership transfer. The hardware veto still bars DMA, IRQ and USB handoff.

Dynabook retains all four reads. FED90000 reports 40 and FED91000, FED84000 and FED85000 report 10. All show GSTS 40000000 with RTPS set, a root present, TES clear and zero FSTS. Root ownership and contents remain unknown. The exact PI owner of xHCI BAR0 remains unresolved. Both USB reports show an unconfirmed LUN and prohibit physical writes. Both PCs require separate evidence of containment, handoff and revocation before activation.

This documentation update reuses the critical qualification of the same binary. No additional boots, test media writes or image builds.
