# USB nsh terminal qualification · phase 6E

On 29 November 2026, the user-space interpreter used by the historical terminal executed commands typed on the emulated USB HID keyboard on Q35 x86_64 and ArmVirt AArch64. The keyboard, xHCI controller, remapper, user driver, shell and framebuffer share one VM on each path. The 6D base is `27e7d821e580714f7bd503ef215e880979664fe5`. The `nsh-hid-6e` build feature and the boot scenario select this experimental profile. Production profiles and the official version retain their base definitions. [Manual](../../nsh-6e.en.md) · [Rapport français](rapport.md) · [Reproduction](reproduction.md)

## Execution and authority

| Check | Observation |
|---|---|
| Shell execution | Four provenance boots bind the actual FR/US medium on each architecture to its SHA-256 and kernel. Each kernel contains the exact packaged `nsh.elf` bytes. The response to `echo $$` identifies the session process. `ls --version` creates a child with a distinct PID and only OUTPUT and ERROR streams. The shell waits for it and observes zero status. |
| Sessions | Four functional runs cover both layouts on both architectures. A foreign process receives the exact numeric focus handle. The kernel denies both endpoint receive and raw terminal input. Host tests drive two independent decoders with the same generation. The lab profile has one foreground keyboard per VM. |
| Commands | Prompt, help, manuals, ELF version, nested scripts, loop cancellation, status 130, unknown command 127, storage denial 5 and a nonzero status after `false`. `exit 7` retains status 7 after emulated hardware retirement. The HID session opens no volume. |
| Editing and privacy | Scalar insertion and deletion, cursor movement, history, draft restoration, unique and ambiguous completion, Ctrl+C/D/L, accents and language switching. Hidden input, its continuation and a fictitious invalid option stay out of the captured output. Seventy distinct public lines per architecture check the expected 64 history entries and their order. |
| Disconnection and retirement | Orderly withdrawal discards an unfinished line. For Ctrl+D and `exit`, the kernel observes process exit before lease withdrawal, stops submissions and discards at most one completion already in flight. Unplugging or loss of the lease owner leads to quarantine. Elapsed time never releases DMA pages. |
| DMA and storage | RID/StreamID and ten keyboard pages checked, tables and translations read back. Normal retirement consumes a VT-d WAIT or SMMUv3 CMD_SYNC. No additional read, write, FLUSH or UNMAP on the synthetic internal disk from grant through session end. The medium canary matches. Q35 also monitors a second medium. |
| Operator console | Four foreground pseudo-terminal sessions use the same frontend as a human operator. They inject a public test command through the emulated keyboard, read the result and check the host exit status after Ctrl+D or `exit 7` on each architecture. The frontend does not save human keystrokes. |
| Malformed input | Eight dual-vCPU boots use the separate serial fixture transport. Short report, stale generation, interrupted frame and detachment while typing. The foreign probe is denied and disk counters are unchanged. This is a separate input source from native xHCI. |

The 30 automated USB sessions comprise 14 functional, retirement and history runs, 12 timed boots and four provenance boots. There are four additional operator sessions. The input path retains the two 6D IPC roots, the 48 public selectors and the keyboard's directional DMA permissions. The documentation ELF inherits explicit output streams and no input or storage endpoint. The native catalogue contains 204 entries across 17 domains, including six new functions documented in both languages. [Individual records](resultats.json) · [Host checks](hotes.json) · [Artifact hashes](artefacts.json)

## Measurements

Three one-vCPU boots per architecture and method. Per ISA, 768 completed `echo ok` commands time the first key from QMP injection to its serial echo. A separate 288 samples time injection to observation of the glyph. Quantiles use the nearest-rank rule. CPU seconds are for QEMU with the observers active during command execution. Wall time includes harness synchronization.

| Guest | Serial p50 / p99 | Pixels p50 / p99 | QEMU CPU / wall | Shell pages at start / peak |
|---|---:|---:|---:|---:|
| Q35 x86_64 | 6.90 / 9.76 ms | 5.54 / 7.27 ms | 29.00 / 112.56 s | 127 / 143 |
| ArmVirt AArch64 | 5.65 / 10.84 ms | 6.79 / 13.40 ms | 25.86 / 113.75 s | 123 / 139 |

Pages are 4 KiB. The census covers user mappings including the stacks. Peak is sampled at admission and after successful heap resizes. Kernel page tables and QEMU host memory are excluded. The driver uses 68 pages and the foreign probe uses 67 on both guests. The controller has ten DMA pages totaling 40 KiB within a separately reserved 2 MiB lab bank.

ArmVirt observes the RAMFB scanout through QMP screendump. Q35 identifies the Limine surface at `nova_start` and reads its memory through QMP. Each witness compares 256 pixels of a command's output glyph, 32 caret pixels and 2,048 pixels spelling both `head` and `help`. Capture overhead is recorded separately. Time to a physical display refresh remains unknown. [Recomputable metrics](mesures.json) · [Q35 translations](x86_64-dma.json.gz) · [ArmVirt translations](aarch64-dma.json.gz)

## Corrections and regression coverage

HID key-up produced `Key::Ignore`. The editor treated it as the last editing action, forgetting the first Tab press. The ArmVirt reproducer observed the missing candidate list. The editor now preserves the preceding action across releases. In the QEMU harness, AltGr and navigation keys generate a scancode prefix and a second completion. The injector waits for both before sending the next edge. Both architectures exercise the punctuation sequence and double Tab. [Pre-fix counterexample](contre-exemple-tab.json)

| Area | Result and scope |
|---|---|
| Hosts | On native Darwin ARM64 and x86_64 under Rosetta, five decoder tests, 12 historical keyboard tests, three APIC calculation tests and nine 6C broker tests per ISA. Nine ABI registry tests. Six new interface examples compile for each bare-metal target. |
| Historical terminal | Twelve QEMU suites on ordinary kernels. Terminal, interpreter and script tests on each ISA and each 512/4,096-byte NovaFS sector size. Disposable volumes belong only to these separate tests. |
| 6B.1 and 6C | Fresh four-vCPU Q35 boots reached R00. The 6C profile reported `SansBail`. Disk counters stayed constant from the initial sample to the verdict. The archived 15 APIC cases, six SMP witnesses and 28 storage boots were also checked. The signed positive NOVALOGS control comes from 6D, with four writes, 3,584 bytes and four flushes. Its public-key evidence was reverified. |
| 6D | Six fresh cases on the candidate. Both architectures admit the historical keyboard client, reject a NOVALOGS receipt before any submission, and quarantine on loss of isolation. Original DMA evidence and 6D results were also checked. |

## Limits

The 6D private supervisor remains the xHCI trust authority. Q35 uses the 5J PIO boot path. ArmVirt requires its dedicated controller after firmware. A reconnected keyboard requires a new lease and a new session. The kernel font covers ASCII, Latin-1 and selected additional glyphs. Other scalars use the framebuffer fallback glyph. The serial connection preserves UTF-8. Ctrl+C cancels cooperative interpreter steps. Asynchronous interruption of arbitrary processes is outside this profile. Human use of a Cocoa window and physical performance remain unqualified.

A8 remains closed. A physical candidate requires a trusted controller handoff without the QEMU supervisor, keyboard and inherited transaction identification, directional DMA mappings, proof of drainage before reuse, storage protection and distinct authorization for a hardware test. [Input contract](../../ipc-abi.md#terminal-interactif-6e)

The [closure record](cloture.json) contains the retained archive hashes and disk-space measurements.
