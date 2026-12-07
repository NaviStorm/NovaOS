# Qualification mémoire QEMU · QEMU memory qualification

[Retour physique](README.md) · [Physical findings](README.en.md)

Une petite carte mémoire peut masquer une expiration pendant la recherche d’alias. Avec le même ELF, le témoin R05 passe à 384 Mio et échoue à 16 Gio. Pour isoler le coût de la mémoire, garder fixes le noyau, le firmware, les identifiants APIC et le parcours PCIe. Relever aussi la carte réellement remise. Deux tailles identiques peuvent différer par leurs trous, leurs pages hautes et leurs réservations.

A small memory map can hide a timeout during alias searches. The same R05 witness ELF passed at 384 MiB and failed at 16 GiB. Hold the kernel, firmware, APIC IDs and PCIe path constant. Record the actual handoff map. Holes, high pages and reservations can vary even at equal RAM sizes.

| RAM | Essai ciblé | Targeted check |
|---|---|---|
| 384 Mio / MiB | Pression d’allocation, piles et parcours court | Allocation pressure, stacks and short path |
| 4 Gio / GiB | Trou PCI et premières pages remappées au-dessus de 4 Gio | PCI hole and first remapped high pages |
| 16 Gio / GiB | Témoin R05 long avec IRQ, retraits réels et APIC discontinus | Long R05 witness with IRQs, real unmaps and sparse APIC IDs |
| 32 Gio / GiB | Variation du coût des alias et du nombre de tables | Changes in alias cost and page table count |
| 64 Gio / GiB | Plages hautes, conversions et limites de descripteurs | High ranges, conversions and descriptor boundaries |
| 128 Gio / GiB | Dernière page utilisable, couverture HHDM et progression sous charge | Last usable page, HHDM coverage and progress under load |

Choisir les tailles qui encadrent la frontière modifiée. Pour une modification de surveillance, croiser un parcours court et un long, puis vérifier aussi un vrai blocage. Pour les tables, varier fragmentation et alignement. Relever carte, cycles, interruptions, dernier retrait, refus, masques disponibles et verdict. Garder les contrôles des supports et des magasins. Utiliser les grands profils sur hôte capable, en série, avec réserve disque et marge RAM. Documenter un report et la couverture restant à obtenir.

Select sizes bracketing the changed boundary. For watchdog changes exercise short and long paths and a genuine stall. For page tables vary fragmentation and alignment. Record map, cycles, interrupts, last unmap, refusals, available masks and verdict. Retain media and firmware checks. Run large profiles serially on a capable host with disk and RAM headroom. Record deferrals and missing coverage.

La matrice guide les essais futurs. Réutiliser les preuves applicables avec leur SHA et leur profil. Les campagnes complètes et les entrées de démarrage restent exigées à la livraison. Cette clôture exploite les preuves existantes et les photographies. Aucun nouveau démarrage QEMU.

Use this matrix for future sampling. Reuse applicable evidence with its SHA and profile. Release checks still cover the full critical suite and every boot entry. This closure uses existing evidence and photographs. No new QEMU boots.
