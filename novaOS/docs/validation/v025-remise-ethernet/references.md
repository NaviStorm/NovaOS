# Références techniques · Technical sources

* [Intel VT-d, document 774206, registres de l'unité](https://cdrdv2-public.intel.com/774206/vt-directed-io-spec%20.pdf#page=232). GSTS, RTPS, TES, RTADDR, FSTS, IQH, IQT, IQA et IRTA. Distinguer racine chargée, traduction active et propriété logicielle. Distinguish loaded root, enabled translation and software ownership.
* [Documentation Linux VFIO, groupes](https://docs.kernel.org/driver-api/vfio.html). Les groupes éclairent la granularité d'isolation et les chemins directs. Ils ne certifient aucune topologie NovaOS. Groups illustrate isolation granularity and direct paths. They cannot certify a NovaOS topology.
* Sources Linux locales consultées en lecture seule, 7.4.0-rc2, révision `97d73c8251226cf27cc6656b4c542869bb8c69fa`. Références de comportement et de registres uniquement. Aucun code importé. NovaOS reste sous MIT. Local read-only reference tree, used for register semantics and behaviour. No source imported.

| Fichier dans cet arbre / File | Repères / Locations | Licence |
|---|---|---|
| drivers/iommu/intel/iommu.c | iommu_set_root_entry 691, iommu_disable_translation 969, copy_translation_tables 1641, init_dmars 1749–1826 | GPL-2.0-only |
| include/uapi/linux/pci_regs.h | PCI_ACS_UF 1023 | GPL-2.0 WITH Linux-syscall-note |
| drivers/net/ethernet/intel/e1000e/ich8lan.c | e1000_acquire_swflag_ich8lan 1883, e1000_release_swflag_ich8lan 1946, e1000_check_reset_block_ich8lan 2182, FFLT_DBG 5038–5040 | GPL-2.0 |
| même répertoire / same directory | regs.h 52, 202, 215, 219, defines.h 101–109 et 335–338, ich8lan.h 33–43 et 297 | GPL-2.0 |
| drivers/net/ethernet/atheros/alx | hw.c alx_stop_mac 376, alx_reset_mac 401, reg.h 152–160, 251, 329, 341, 463 | GPL-2.0-or-later |

Les choix Linux de désactivation ou de reprise de tables dans des contextes particuliers ne prouvent aucune remise sur le Dynabook. NovaOS conserve son contrôle de titre avant accès et son veto sur toute racine inconnue. L'arrêt ALX ne reprend aucune séquence de reset. Voir aussi les [sources et limites des lectures R05](../v025-r05-msi/references.md).

Linux can disable translation or copy tables in particular contexts. Those paths supply no handoff proof on Dynabook. NovaOS requires title before access and rejects an unknown root. The ALX stop path performs no reset. See the [R05 sources and limits](../v025-r05-msi/references.md).
