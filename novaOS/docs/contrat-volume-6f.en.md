# 6F data-volume lease

[Français](contrat-volume-6f.md) · [6D keyboard contract](clavier-6d.en.md) · [Qualification](validation/nsh-novafs-6f/report.en.md)

## Authority and admission

The QEMU supervisor creates a fresh P9 file in the campaign’s private directory. It holds an open descriptor and checks the regular file type, device/inode pair, link count, size, QEMU identity and unique attachment to the raw backend. The internal witness is a separate file. Exclusive possession relies on the host process and directory being isolated. The host administrator is trusted.

The kernel opens a private, single-use 4 KiB mailbox and publishes the 128-bit boot epoch. With the VM stopped the supervisor checks that epoch and supplies the `N6FDATA1` type, requester ID, sector count, sector size and 20-byte VirtIO disk serial. It publishes the offer state last. The kernel validates the epoch, type, requester and overflow-safe geometry, then verifies the hardware capacity, writable device status and completed GET_ID before issuing the first sector command. An independent P9 reader verifies FS and LV identities after the VM stops. The mailbox depends on the QEMU authority. It provides no distribution signature.

## Actors and operations

The launcher creates the block relay, NovaFS file service, block driver and shell. A private HID receive channel is bound to the shell independently of its file endpoints. The input driver retains send access to this channel alone. The shell may produce output and launch the authorized programs for its file operations. The block broker validates owner PID, kernel-maintained generation and operation rights. INFO/READ, WRITE, FLUSH and CLOSE have distinct rights. Requests target a single transport and are checked against sector and transfer bounds. Shell users receive only a file session and delegated operations on files. Volume administration and DMA memory remain private.

On ArmVirt the keyboard PCI root is behind SMMUv3 and storage uses a separate root behind VirtIO-IOMMU. Attachment points are properties of the synthetic lab profile. The storage domain maps seven 4 KiB pages. Device permissions in mapping order are R, R, RW, R, W, W, R. The lab compares addresses, permissions, attachment and completed invalidations with the QEMU trace. NOVALOGS and HID retain the scope of their own leases. A request using a different profile type is refused. Three simultaneously active leases require separate qualification.

## Retirement and uncertainty

Mailbox states are 1 requested, 2 offered, 3 active, 4 withdrawal requested, 7 refused or quarantined and 8 retirement confirmed. Kernel-owned sticky flags track closure and isolation loss. Withdrawal or loss prevents new submissions, including the final check before notifying the device. The supervisor closes channels and joins actors before completing retirement. The existing path verifies device stop and invalidations for the affected domain. State 8 requires successful completion. Isolation loss leaves resources pinned and unavailable for reuse throughout the boot. Destroying the VM later releases host memory.

On Q35 the 6D proof covers the entire active VT-d root. The historical block driver requires its own remapped MSI-X route. The combination is refused before opening the transport. A shared authority would need to establish and check the composition of contexts and interrupt routes, directional permissions and independent retirement. Q35 storage tests with HID reports injected on UART qualify only that path. Physical admission A8 remains closed.
