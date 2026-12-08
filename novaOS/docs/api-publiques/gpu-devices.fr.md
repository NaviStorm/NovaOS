# Inventaire GPU et portée des preuves

[English](gpu-devices.en.md) · [Registre courant](registre.csv)

La ligne `gpu.devices` décrit une proposition d’IPC, `proposal:gpu.devices`, sous l’autorité prévue `gpu.inventory`. La décision reste différée. Aucun sélecteur ne lui est attribué. Aucun essai de cet IPC n’est attesté.

L’[inventaire PCI du noyau](https://github.com/NaviStorm/NovaOS/blob/05f1e7351da45de46abeb91574fc68f985ae815c/novaOS/kernel/src/hardware/pci_inventory.rs) relève notamment la classe et la sous-classe des périphériques. Ces observations ne démontrent ni l’énumération par ce service ni la restitution des capacités d’un GPU à un client.

Le [profil vidéo Live 6A](../live-noyau-6a.md) utilise le tampon d’affichage de démarrage et fonctionne sans pilote GPU. Son affichage ne démontre ni l’IPC proposé ni une accélération graphique. [ARC-015](../reconciliation-v0300/decisions.md) précise le périmètre du jalon graphique.

Le [registre antérieur](https://github.com/NaviStorm/NovaOS/blob/accf28479ba381577ac6ab9e572b28e95fdbc26c/novaOS/docs/api-publiques/registre.csv#L123) indiquait `partial`. Le classement courant `proposed`, avec documentation de conception et qualification `not-run`, corrige la portée attribuée à ces preuves. Les instantanés, dont `audit-cc4f800`, conservent leur état historique. Aucun service, droit, contrat ou comportement livré ne change.
