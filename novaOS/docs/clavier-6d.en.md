# Keyboard input and interactive sessions · NovaOS v0.25.0 phase 6D

[Français](clavier-6d.md) · [Qualification evidence and measurements](validation/clavier-6d/report.en.md) · [Event wire format](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/input.rs) · [Composition reference](api-publiques/fiches/input/compose/en.toml)

## From the USB port to text

The laboratory profile presents a USB HID Boot keyboard to a session. The broker grants a lease for one interface and its interrupt IN endpoint. A user driver receives bounded reports on a private channel, interprets the Keyboard/Keypad usage page, emits physical transitions and tracks held keys. The focused session selects its layout and composes text. For example, the physical US A key produces `a` on US QWERTY and `q` on French AZERTY.

A driver instance owns its held keys, modifiers, repeat timer and device incarnation. Each session owns its dead-key and Caps Lock state. Additional keyboards can have separate routes with endpoints delegated to a focus owner. The 6D fixture admits one keyboard on its reserved controller. A second connected device prevents admission on this bus.

The Ring 3 or EL0 driver has access to its own input reports and SEND on its event endpoint. The client has RECEIVE on its root and OUTPUT on the local terminal. A third qualification actor tries to receive using the exact numeric handle of a different process. The kernel checks ownership before returning any bytes. Only the designated client writes composed characters to the existing Limine framebuffer. Serial output remains available if video is unavailable.

## Events and composition

| IPC DATA tag | Payload | Receiver action |
|---|---|---|
| 1 | Eight bytes. Version 1, transition, HID usage, modifiers, little-endian u32 incarnation | Validate with `Event::decode`, then `Route::accept`. Transitions are 0 release, 1 press and 2 repeat. |
| 3 | Four-byte little-endian u32 incarnation | Retire once with `Route::detach` and clear composition state for this route. |
| 2 | Empty | End the session and release its channel. |

The IPC capability and its rights establish authority. A strictly increasing incarnation on a route detects stale traffic. An event copied out of that channel grants no authority. The interface uses existing IPC selectors. USB reports and test UART records are private. [English reference](api-publiques/fiches/input/events/en.toml) · [Rust example](api-publiques/fiches/input/events/exemple.rs)

The driver accepts eight-byte Boot reports with six non-modifier positions as specified by HID. It checks interface class, HID descriptor, endpoint direction, type and size. A malformed report closes the route. A rollover cancels repeat and preserves the known held keys until a valid report arrives. A software detach emits outstanding releases. Uncertain physical disconnection in the emulated controller closes the route and quarantines its resources. Repeat starts after 500 ms and targets a 40 ms interval, with at most one event per late wakeup.

The layouts cover letters, number row, punctuation, Caps Lock, Shift, French AltGr, circumflex and diaeresis dead keys, tabs, erasure and newlines. Ctrl and Super shortcuts remain physical events. Accessibility layers, input methods, arbitrary HID report layouts and graphical focus changes require additional qualification. The Q35 i8042 control path feeds Set 2 scan codes into the same physical event and text interfaces. [HID 1.11, appendix B](https://www.usb.org/sites/default/files/hid1_11.pdf)

## QEMU hardware lease

The lab supervisor owns the QEMU control channel and the assigned buffers. It discovers the controller and port, checks topology and directional permissions, and excludes concurrent owners. Admission allows Device/Configuration descriptor reads, SET_CONFIGURATION and keyboard SET_PROTOCOL Boot. Clients cannot issue arbitrary USB requests, supply TRBs or physical addresses, change report lengths or submit to an OUT endpoint.

On Q35 the fixture installs an empty VT-d root before the first vCPU instruction on an initially unused remapper. A full table walk and firmware trace precede takeover of the xHCI registers. The dedicated controller resets with bus mastering disabled. After ExitBootServices the kernel requests a lease through a private boot-bound mailbox. The supervisor checks the symbol in the exact loaded ELF. Before posting an eight-byte read, the kernel checks the epoch, RID, port, slot, interface, descriptor and mappings. The 6C NOVALOGS receipt is independent.

Retirement requires an attributable completion of the outstanding request, endpoint stop, slot disable, controller halt and targeted invalidation. The Q35 kernel reads back the hardware WAIT cookie, queue indices and removed mappings. Port loss, timeout or contradictory evidence causes quarantine. Laboratory pages remain reserved until VM teardown. PCI, MMIO and DMA rights stay within the laboratory mediator. [Per-architecture evidence and limits](validation/clavier-6d/report.en.md)

On ArmVirt the keyboard PCIe root has its own SMMUv3. Before the first vCPU instruction the fixture sets unmatched transactions on this root to abort. The nominal profile reserves an empty port while firmware runs and creates the controller after ExitBootServices. Before admission, the kernel checks PCIe configuration, the stream table and all three translation levels. It posts the interrupt IN TRBs and reads their completions. At retirement it checks all six consumed invalidation and synchronization commands, the hardware indices and removal of translations. Evidence includes the refusal of a controller already present during firmware execution.

Both kernels require the private `N6DHID01` lease type and a matching boot epoch. Authority comes from the VM’s private supervisory channel and a kernel mailbox outside the DMA grant. The driver only sees its reports and event channel. NOVALOGS keys and signatures belong to the storage protocol. Physical use requires separate proof of ownership before any transfer.

## Trying the laboratory profile

Start in the dedicated worktree. Use a private campaign directory and maintain 30 GiB of free space. The scripts use the installed stable Rust toolchain, bare-metal project targets, QEMU firmware, Python 3.11 or newer, Limine and xorriso. The native Q35 path also requires the verified 5J model build directory. The test harness acquires the shared QEMU lock. All laboratory media are ordinary files.

```sh
export NOVA_WORKTREES="$(dirname "$PWD")"
export NOVAOS_TMPDIR="$(mktemp -d "$NOVA_WORKTREES/tmp/clavier-6d.XXXXXXXX")"
export NOVA_BASE5J="$NOVA_WORKTREES/diagnostic-uefi-phase5j/novaOS/build"
sh novaOS/tests/input_6d/campagne.sh build
sh novaOS/tests/input_6d/campagne.sh interactive fr
```

At the prompt, enter `a`, `shift+q` and `alt_r+e`, one command per line. The virtual keyboard produces USB reports and the session displays **qA€**. Enter `:fin` to request verified retirement. Choose `interactive us` for US QWERTY. Alternatively run `sh novaOS/tests/input_6d/campagne.sh graphical fr`, focus the QEMU window, type and press Escape. This graphical control path uses i8042. Close the window after local halt.

For an AArch64 USB keyboard window run `sh novaOS/tests/input_6d/campagne.sh window fr` (or `us`). Wait for `INPUT6D READY`, type in QEMU, release the keys and press Enter in the launching terminal to retire the lease. Escape closes the client early and quarantines the grant. The `window-test` witness exercises this path headlessly and reads the pixels through QMP.

Use `host`, `controllers`, `guests`, `native`, `arm`, `wrap` and `regression` for the checks in the qualification report. Archive essential evidence in durable storage, then remove this campaign's private scratch directory. The official OS version and the STANDARD and reinforced profiles retain their existing scope.
