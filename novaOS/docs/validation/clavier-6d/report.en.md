# NovaOS v0.25.0 · Phase 6D keyboard qualification

[Rapport français](rapport.md) · [Using the keyboard](../../clavier-6d.en.md) · [Reproduction](reproduction.md) · [Individual observations](resultats.json) · [Measurements](mesures.json)

On 29 November 2026, a virtual USB HID keyboard delivered text to a NovaOS session on x86_64 Q35 and AArch64 ArmVirt. In both native tests the keyboard, xHCI controller, IOMMU, kernel, user driver and focused client run in **the same VM**. The kernel posts interrupt IN transfers and reads completions. The Ring 3 or EL0 driver decodes the reports. The client composes text according to its layout. The interactive French witness displayed **qA€** and completed verified retirement.

The source base is `e1b799332863f0d058bebcebbe6aa5203e82b86d`. Both Cargo features are experimental. The native API register derives from `e64ab1282ad2d4ba2f9cc7bc56794dd290f93ae1`. References to historical documents absent from the 6C baseline resolve at their original Git revision. The bilingual `input.events` and `input.compose` entries bring the catalogue from 196 to 198 rows across 17 domains. The ABI retains 48 selectors. Keyboard and NOVALOGS tests use separate profiles.

## Authority and confinement

| Condition | Evidence and result |
|---|---|
| Controller ownership | QMP topology, PCI class and RID/StreamID establish the dedicated controller. Admission checks the exclusive port, slot, boot keyboard interface and interrupt IN endpoint. The keyboard-plus-storage ambiguity is refused before a kernel submission. |
| Lease provenance | After ExitBootServices, the kernel presents its boot epoch in a dedicated mailbox outside DMA. The supervisor locates the symbol in the exact kernel ELF. The kernel checks version, type `N6DHID01`, epoch, location and permissions. Expired epoch, foreign interface, OUT endpoint, inconsistent mapping and the type from a genuine storage receipt all caused quarantine with zero input submissions on both architectures. Trust in this profile comes from the exclusive QMP/qtest supervisor. |
| DMA scope | Full table walks at admission and retirement, leaf checks during activity and an independent translation trace bound ten 4 KiB frames to the controller. DCBAA, command ring, ERST, input context and transfer rings are device-readable. Event ring, descriptor buffer and report buffer are device-writable. Only the controller output context is read/write. IOMMU tables, the mailbox and userspace RAM lie outside these mappings. |
| Retirement | At most one IN is outstanding. The broker checks completion against the TRB, slot and endpoint. The controller acknowledges Stop Endpoint, Disable Slot and halt. Q35 checks RID context invalidation, domain IOTLB invalidation, WAIT descriptor, destination, hardware cookie and both indices. ARM checks CFGI_STE, TLBI_S12_VMALL, CMD_SYNC and actual consumption. Both kernels verify mapping removal. The bank remains reserved until VM teardown. |
| Uncertainty | Unplug/reconnect, an outstanding request without completion, permission loss while waiting and a contradictory final receipt cause quarantine. Replugging cannot recover the old lease. Four firmware DMA requests from an inherited ARM controller were blocked. The admitted ARM path reserves an empty port until firmware exit. |
| Session focus | A separate actor tried the exact numeric value of the client’s event handle and attempted console input. Both operations were denied in the actual user processes. The driver receives raw reports and has only SEND on the event stream. The client has RECEIVE on this stream and OUTPUT on the terminal. The productive actors own one IPC root each. The profile allocates no 4 KiB PUT mailbox. |
| Storage safety | QMP read, write, flush and unmap counters and independent medium contents showed zero change from the post-EBS input request to terminal halt in the native profiles. The second Q35 medium also remained at zero. Standard firmware control tests use READY as baseline and retain earlier firmware reads in the published counters. |

## Test matrix

| Executed tests | Observation |
|---|---|
| Darwin hosts | 12 Rust tests passed on native ARM64 and 12 on x86_64 through Rosetta. Coverage includes press/release, modifiers, repeat, rollover, independent keyboard states, detach, generations and composition. Both API examples compiled and ran on both hosts. Nine ABI checks passed. |
| Q35 VT-d | 14 cold scenarios cover both layouts, admission refusals, disconnect, reconnect, early client exit and missing completion. Standalone tests used two emulated controllers, `qemu-xhci` and `nec-usb-xhci`, with seven scope refusals per model, six expected HID reports and verified retirement. |
| ArmVirt SMMUv3 | 14 scenarios include eleven kernel-path cases, two supervisor-to-serial controls and the inherited-controller refusal. The JSON evidence identifies the path used in every case. |
| Stock firmware | 14 single-vCPU and four four-vCPU guest boots. Scenarios identify synthetic HID reports, the two-VM USB relay and the Q35 i8042 control. Each positive run verified 256 pixels of the rendered character. |
| Native USB display | On ARM, QMP observed the emulated display. On Q35 PIO, an external witness read Limine’s framebuffer descriptor at `nova_start` and verified 256 pixels in the 800 × 600 surface. The independent 640 × 480 VGA scanout did not contain that glyph. The ARM `window-test` exercises the interactive window path headlessly. An attended Cocoa window session remains unverified. |
| Ring wrapping | A Link TRB previously published when slot zero was reused could leave the controller on the preceding cycle at transfer 256. The broker now publishes the Link with the lap’s last data TRB. A dedicated run completed 522 reports. All six longer series completed 770 per boot. Held-key repeat and cancellation on release were tested separately. |
| 6B.1 | A rebuilt kernel with the keyboard feature disabled reached R00 on four vCPUs. Three calculation tests passed per host. The two host readers rechecked 15 archived scenarios, six SMP regressions and the historical hashes. |
| 6C | A rebuilt storage kernel reached R00 and `SansBail` with no NOVALOGS authority. Nine Rust checks and two bounds tests passed per host. The historical public key verified evidence from 28 previous boots. A fresh boot of the original 6C image also performed four writes totalling 3,584 bytes and four flushes in its storage reservation. Both independent internal block counters remained zero and the canaries remained intact. [Replayable positive control](temoin-novalogs.zip) |

The interactive retirement check now takes its baseline with the vCPU stopped at the withdrawal request. An earlier measurement sampled before a 30 ms delay and could count a preceding completion as happening after withdrawal. Three consecutive runs subsequently displayed **qA€**, issued ten operator-requested transitions and retired successfully. All six timing series verified at most one completion from withdrawal to drainage.

## Timing and memory

Each row combines three independent cold boots with one vCPU under QEMU 11.1.3 TCG and 384 press/release pairs per boot on the same French key. Host monotonic timing begins at QMP injection and ends when the corresponding character reaches the client’s serial output. Percentiles use the nearest rank. CPU time covers all emulator threads during the measured series, including active observers. [VT-d trace](x86_64-dma.json.gz) · [SMMUv3 trace](aarch64-dma.json.gz)

| Guest | Presses | p50 | p99 | Maximum | QEMU CPU / measured wall time |
|---|---:|---:|---:|---:|---:|
| x86_64 Q35 | 1,152 | 7.14 ms | 9.13 ms | 13.10 ms | 3.38 s / 18.44 s |
| AArch64 ArmVirt | 1,152 | 9.03 ms | 10.69 ms | 15.37 ms | 4.77 s / 18.46 s |

For 20,000 host-side press/release pairs, decode and composition alone yielded p50/p99 of 83/84 ns on native ARM64 and 42/84 ns under Rosetta. Clock resolution affects these short durations. Guest latency includes the controller, broker, waits on a 4 ms tick, IPC and serial output. Physical keyboard and display refresh latency require separate measurement.

| Resource | Observed cost or reservation |
|---|---|
| Local Rust state | 32 bytes per HID keyboard, 8 per composer, 40 for Set 2. Report decoding performs no allocation. |
| User pages at admission | Driver 4 content + 64 stack pages = 272 KiB. Client 3 + 64 = 268 KiB. Productive total 540 KiB. The qualification probe adds 268 KiB. These counters exclude kernel metadata and CPU page tables. |
| Private broker bank | The entire reservation is 2 MiB per VM. Q35 uses 72 KiB for tables, the queue, WAIT and USB frames. ARM uses 312 KiB with the observed 4,096-entry linear stream table. A separate protected kernel mailbox occupies 4 KiB. |
| User ELFs | Driver/session file sizes are 13,512 / 9,320 bytes on x86_64 and 13,080 / 9,192 on AArch64. Loadable segment sizes and kernel, actor and ISO hashes are in the results. |

## Limits and physical admission

This profile admits one directly connected USB 2 boot keyboard. Shared hubs, composite interfaces, OUT endpoints, arbitrary HID requests, lock LEDs and storage commands are outside the lease. Six simultaneous non-modifier positions come from the Boot format. Reports have eight bytes. The 122-byte descriptor limit follows from this prototype’s 128-byte IPC envelope. General report descriptors and focus assignment across multiple attached keyboards require further qualification. Published traces use synthetic stimuli.

**A8 remains closed.** Physical admission requires post-UEFI controller and interface ownership, ring and buffer provenance, exclusion of foreign DMA requesters and storage, cache coherency, attributable draining and invalidation, and explicit focus authority between sessions. The ARM supervisor creates the nominal controller after firmware exit. Q35 uses a laboratory PIO boot with an empty DMA domain before its first vCPU instruction. No physical authority or shell integration is delivered in 6D.
