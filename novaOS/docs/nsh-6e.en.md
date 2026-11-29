# Using nsh with a USB keyboard

[Manuel français](nsh-6e.md) · [Qualification](validation/nsh-6e/report.en.md) · [6D keyboard contract](clavier-6d.en.md)

The experimental 6E profile starts the actual `nsh` process at Ring 3 on Q35 or EL0 on ArmVirt. The `nsh> ` prompt accepts input from the VM's USB HID keyboard. The lab acquires the shared QEMU lock and uses ordinary files as virtual media. x86_64 requires the qualified 5J PIO Q35 model and firmware. AArch64 uses the ArmVirt SMMUv3 profile. See the [keyboard reproduction guide](validation/clavier-6d/reproduction.md) for build prerequisites.

## Opening a lab session

Run these commands in a foreground terminal at the root of a dedicated checkout under `OS-worktrees`. Keep 30 GiB available in the campaign directory. Build once per campaign.

```sh
export NOVAOS_TMPDIR="$(mktemp -d "$(dirname "$PWD")/tmp/nsh6e.XXXXXXXX")"
sh novaOS/tests/nsh_6e/campagne.sh build
python3 -B novaOS/tests/nsh_6e/session.py x86_64 us console
```

Select `aarch64` for ArmVirt and `fr` for AZERTY. The host program delivers keystrokes to the emulated USB keyboard using QMP. The serial connection carries shell output. On ArmVirt, `--window` transfers keyboard input to the QEMU window and shows the RAMFB display. On Q35 PIO, use the host terminal for output. The Limine framebuffer the kernel draws into is separate from the emulated VGA scanout. The interactive runner keeps typed text and transcripts out of result files. Its host process returns the shell’s exit status. Pasted text must be expressible on the selected layout. An unsupported character rings the terminal bell.

```text
nsh> echo Hello
Hello
nsh> false
nsh> echo $?
1
nsh> LANG=fr
nsh> ls --version
```

## Editing and privacy

| Action | Result |
|---|---|
| Left, right, Home, End | Move within the line along UTF-8 scalar boundaries. |
| Backspace, Delete, type | Delete before or at the cursor, or insert text. The French layout supports dead accents and AltGr. |
| Tab, then Tab | Complete an available name. List candidates for an ambiguous prefix. Path completion requires a volume capability. |
| Up, Down | Browse private history. Moving past the newest entry restores the draft and cursor. |
| Ctrl+C | Cancel the draft or interrupt the interpreter at its next cooperative step. `$?` becomes 130. |
| Ctrl+D | Exit on an empty prompt. Otherwise delete the scalar at the cursor. At the end of a nonempty line the draft stays intact. |
| Ctrl+L | Clear the screen and redraw the current prompt, text and cursor. |
| Ctrl+O at an empty prompt | The `[*]> ` prompt hides input, including continuation lines. History navigation and completion are suspended for this entry. |
| Ctrl+R | Explicitly mark the current public line for recall. Keep confidential arguments out of this mode. |
| Ctrl+] in the host terminal | Request keyboard withdrawal. With window input, press Enter in the host terminal to withdraw. |

By default focused history remembers only admitted command names entered alone. Lines with arguments require Ctrl+R. Hidden and multiline input are excluded. History stays in process memory until exit. The existing `NOVA_HISTORY_ENTRIES` policy defaults to 64 and accepts zero. The editor inherits the 2,048-byte line contract. Message quotas and existing parsing and execution budgets still apply. The editing window uses the terminal width. Commands such as `echo` intentionally print their result even when typing was hidden. Withdrawal or unplugging discards the draft.

## Commands and authority

`help` lists admitted commands. The existing interpreter handles variables, aliases, conditions, loops, tests, `nsh -c` and `exit`. `LANG=fr` and `LANG=en` set the message language independently of the layout. `man echo` and `man nsh` print embedded manual pages. `ls --help` and `ls --version` start the utility's isolated documentation ELF and wait for its status. The displayed version comes from the delivered component. An unknown command returns 127. File operations, storage services and pipelines requiring absent capabilities are refused. The NOVALOGS lease belongs to the separate 6C profile.

The 6D broker retains its ten DMA pages and existing retirement checks. The user driver converts HID reports to `input.events`. Only the holder receives events on its private endpoint. `nova_cli::focused_input` composes text, returns control keys and rejects a different generation. The line editor hands a completed line to the interpreter. A documentation child gets only its authorized output streams. The shell can render, move its cursor and clear its display. Raw keyboard, controller and volume access are excluded from this profile.

### Reusable TUI interface

The experimental `nova_cli::focused_input` Rust module exposes `Layout::{Fr, Us}`, `Focus`, `Decoder` and `Key`. A TUI that holds the input root calls `Focus::bootstrap(layout)`, then `wait(ticks)`. An application receiving its own frames creates a `Decoder::new(layout)`, drains `buffered()` before each new frame and calls `receive(kind, tag, frame)`. `closed()` reports a permanently retired route. `Key::Char(char)` carries one scalar. `Home`, `End`, `Up`, `Down`, `Left`, `Right`, `Delete`, `Erase`, `Tab` and `Enter` are editing keys. `Cancel`, `Eof`, `Clear`, `Private` and `Remember` request application actions. `Ignore` consumes an event without presentation and `Invalid` denotes invalid input.

[IPC contract and bilingual reference](ipc-abi.md#terminal-interactif-6e) · [Compilable examples](api-publiques/fiches/input) · [Measurements and limits](validation/nsh-6e/report.en.md)
