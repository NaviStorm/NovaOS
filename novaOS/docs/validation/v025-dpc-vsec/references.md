# Sources techniques et limites · Technical sources and limits

[Analyse française](attribution.fr.md) · [English analysis](attribution.en.md) · [Table PCIe](capacites.md) · [Sources communes du lot VC](../v025-pcie-vc/references.md)

## DPC

* PCI-SIG, [PCI Express Base 6.0, §7.9.14, pp. 1248–1260](https://courses.cs.washington.edu/courses/cse470/26sp/readings/PCI%20Express%20Base%20Specification%20Revision%206.0.pdf#page=1248). En-tête, Capability à +04, Control à +06, statut à +08 et journaux RP à partir de +20. Le bit 13 prolonge la taille avec la prise en charge de FLIT. Header, capability/control, status and log layout. Bit 13 extends the size in the FLIT-capable context. Copyright PCI-SIG. Aucune reproduction de la norme / no redistribution.
* Linux, [5459c0b7, correctif Intel](https://github.com/torvalds/linux/commit/5459c0b7046752e519a646e1c2404852bb628459). Le correctif mentionne un défaut BIOS et énumère notamment 9A23. Il change une taille logicielle pour le diagnostic Linux. La taille du journal de ce PC reste inconnue. The change names a BIOS issue and includes 9A23. Linux changes a software length for dumping. Actual log length on this PC remains unknown.
* Lecture locale seule / read-only local check, Linux 7.4.0-rc2, `97d73c8251226cf27cc6656b4c542869bb8c69fa`, GPL-2.0-only, en-tête UAPI avec exception Linux-syscall-note. [quirks.c, 6508–6550](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/quirks.c#L6508-L6550), [dpc.c, 414–436](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/pcie/dpc.c#L414-L436), [pci_regs.h, 497, 714, 1087–1089](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/include/uapi/linux/pci_regs.h#L497). Distinguer capacité et état du lien / distinguish capability and current link state.

## Maxwell GM107

NVIDIA Open GPU Kernel Modules 620.85.02, révision figée / pinned revision `f6913565e860631c94879f463d0f3e0a7e7da9e2`. Lecture des définitions publiées MIT. Aucun code de pilote tiers intégré. Published MIT definitions examined. No imported driver code.

| Source | Emploi / Use | SHA-256 |
|---|---|---|
| [dev_nv_pcfg_xve_addendum.h, 27–59](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/f6913565e860631c94879f463d0f3e0a7e7da9e2/src/common/inc/swref/published/maxwell/gm107/dev_nv_pcfg_xve_addendum.h#L27-L59) | Masques des mots valides et restaurés / valid and restore bitmaps | `c8cf96a6d5b5dc432aedad979fbca675932a25009896abb482a30a934e01606d` |
| [kernel_bif_gm107.c, 335–372](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/f6913565e860631c94879f463d0f3e0a7e7da9e2/src/nvidia/src/kernel/gpu/bif/arch/maxwell/kernel_bif_gm107.c#L335-L372) | Sauvegarde / save. Voir aussi / see also 456–550 restore, 919–940 BAR0 mirror, 1080–1083 masks | `965f47cc751ef7e14235bf156f17287965f00f34f0702576ce025559546e28d8` |
| [dev_nv_xve.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/f6913565e860631c94879f463d0f3e0a7e7da9e2/src/common/inc/swref/published/maxwell/gm107/dev_nv_xve.h) | Définitions XVE / XVE definitions | `1d98c252197e77fa245c1312f7cad758ec879d4f8fde32e090d2a6de9e9dfbea` |
| [dev_nv_xve_addendum.h](https://github.com/NVIDIA/open-gpu-kernel-modules/blob/f6913565e860631c94879f463d0f3e0a7e7da9e2/src/common/inc/swref/published/maxwell/gm107/dev_nv_xve_addendum.h) | Compléments XVE / XVE additions | `0a091ba347cc869dfe96148fa407119caab267763d6bdd6ece8adb154b6433a6` |

La ligne du miroir à +88600h est relative à BAR0. Chaque bit désigne un DWORD depuis +600h de la configuration PCI. Seuls les neuf premiers bits concernent les 36 octets observés. Les masques 0140aa1f et 0140aa10 donnent la table suivante. Aucune adresse du miroir n'est utilisée par le lecteur.

The +88600h row is relative to BAR0. Each bit selects a DWORD from PCI configuration offset +600h. Only the first nine bits cover this 36-byte envelope. Masks 0140aa1f and 0140aa10 give the following classification. The reader never accesses the mirror.

| ECAM | Valide / valid | Restauration / restore | Lecture NovaOS / NovaOS read |
|---|---|---|---|
| 600, 604 | oui / yes | non / no | En-têtes structurels seuls / structural headers only |
| 608, 60c | oui / yes | non / no | interdite / forbidden |
| 610 | oui / yes | oui / yes | interdite / forbidden |
| 614, 618, 61c, 620 | non / no | non / no | interdite / forbidden |

Rectificatif documentaire après le lot fa8940c9. +61C correspond au bit 7, nul dans les deux octets bas 1F et 10. La lecture reste interdite. Correction after fa8940c9. Bit 7 for +61C is clear in both low bytes. Reads remain forbidden.

Les bits de sauvegarde ne décrivent ni l'effet d'une lecture passive, ni le rôle d'une adresse, ni le décodage en aval. Un bit nul ne prouve pas un registre inerte. Le code de restauration intervient dans un contexte pilote différent. Aucune définition Turing extrapolée.

Save bits cannot establish passive read effects, address semantics or downstream decoding. A clear bit cannot prove that a register is inert. Restore runs under driver ownership. No Turing definition was extrapolated.
