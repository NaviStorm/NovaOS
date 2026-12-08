# GPU inventory and scope of evidence

[Français](gpu-devices.fr.md) · [Current registry](registre.csv)

The `gpu.devices` row describes the proposed `proposal:gpu.devices` IPC under the planned `gpu.inventory` authority. The decision remains deferred. There is no assigned selector and no recorded test of this IPC.

The [kernel PCI inventory](https://github.com/NaviStorm/NovaOS/blob/05f1e7351da45de46abeb91574fc68f985ae815c/novaOS/kernel/src/hardware/pci_inventory.rs) records device class and subclass, among other properties. This does not demonstrate enumeration through the proposed service or delivery of GPU capabilities to a client.

The [Live 6A video profile](../live-noyau-6a.md) uses the boot framebuffer without a GPU driver. Its display proves neither the proposed IPC nor accelerated rendering. [ARC-015](../reconciliation-v0300/decisions.md) defines the scope of the graphical milestone.

The [earlier registry](https://github.com/NaviStorm/NovaOS/blob/accf28479ba381577ac6ab9e572b28e95fdbc26c/novaOS/docs/api-publiques/registre.csv#L123) recorded `partial`. The current `proposed` assessment, with design documentation and `not-run` qualification, corrects the interpretation of that evidence. Snapshots including `audit-cc4f800` retain their historical assessments. No delivered service, right, contract or behavior changes.
