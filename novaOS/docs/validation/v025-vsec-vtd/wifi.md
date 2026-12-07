# Wi-Fi Intel · étude préparatoire / design study

[Feuille de route](../../reconciliation-v0300/connectivite.md) · [Roadmap](../../reconciliation-v0300/connectivite.en.md) · [Inventaire et licence](../ethernet-vtd-physique/wifi.md) · [Références / sources](references.md)

| Machine | Chemin observé / observed path | Famille / family | Candidat de référence / reference candidate |
|---|---|---|---|
| MSI GE62 6QC | 00:1c.0 → 02:00.0, 8086:3165 rev 81, SS 8086:4010 | [Wireless-AC 3165](https://www.intel.com/content/www/us/en/products/sku/89450/intel-dual-band-wirelessac-3165/specifications.html), PCIe, 7000 | `iwlwifi-7265D-29.ucode` |
| Dynabook TECRA A50-J | 00:14.3, 8086:A0F0 rev 20, SS 8086:0074 | CNVi, MAC 22000, [AX201](https://cdrdv2-public.intel.com/607008/607008_Intel_Wi-Fi_6_AX201_Harrison_Peak_2_Product_Brief_Rev1p8.pdf#page=2) | QuZ-A0 + HR-B0 **si confirmés / if confirmed** → `iwlwifi-QuZ-a0-hr-b0-77.ucode` |

## Français

Le premier contrôleur utilise une liaison PCIe discrète sans dépendance CNVi. Traiter séparément la fonction Bluetooth USB. Sur le second, Windows désigne AX201. La fonction PCI intégrée au PCH et le compagnon radio CNVio2 sont deux éléments de l'identification. Le chemin MAC Qu à latence longue ne suffit pas à choisir le microcode. Vérifier sous mandat actif le stepping MAC, l'identité RF, la NVM, les données de calibration et l'API du transport. Qu-B0 et Qu-C0 utilisent d'autres préfixes. Le numéro d'API cité situe le corpus de référence. Ni la VSEC DevIdle ni les seuls identifiants PCI ne prouvent le couple exact.

Réutiliser la découverte, les titres BAR, la garde DMA/IRQ, le cycle des files, le retrait et le port de trames Ethernet après décapsulation. Garder dans les pilotes et services Ring 3 les commandes et événements du firmware par génération, les files radio, la réglementation et l'antenne, le balayage, l'association, le chiffrement 802.11 et le renouvellement des clés. Le service d'authentification applique WPA2/WPA3 avec secrets délégués. Séparer les droits de la radio et de Bluetooth. Aucune dépendance à un pilote Linux.

Les deux candidats figurent dans [WHENCE, édition 20240909](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/refs/tags/20240909/WHENCE), lignes 802 et 1034. La [licence Intel de ces binaires](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/refs/tags/20240909/LICENCE.iwlwifi_firmware) porte l'empreinte SHA-256 `16d5040c7cf851fc693b7542e20870935b99802533ea1bfd231c377a2305e5c5`. Garder les binaires intacts, reproduire les mentions et clauses, respecter les restrictions de promotion, de rétro-ingénierie et de brevets. La licence MIT du pilote reste distincte. Avant distribution, vérifier chaque version, sa licence et les fichiers annexes éventuels (calibration, données réglementaires, PNVM selon profil). Épingler l'empreinte dans un manifeste signé et prévoir retrait et remplacement. Suspendre la distribution si les droits ou l'identification manquent. Aucun firmware livré, chargement, lecture radio, association ou essai physique ici.

## English

The first controller is discrete PCIe and does not require CNVi. Treat USB Bluetooth separately. Windows reports AX201 on the second machine. Identify both the integrated PCH PCI function and its CNVio2 radio companion. The long-latency Qu MAC path alone cannot select firmware. Under a future active mandate verify MAC stepping, RF identity, NVM, calibration and transport API. Qu-B0 and Qu-C0 have different prefixes. The cited API number describes the reference corpus. Neither DevIdle nor PCI IDs alone prove this exact combination.

Reuse discovery, BAR ownership checks, DMA and interrupt isolation, queue lifetime, withdrawal and the Ethernet frame port after decapsulation. Keep generation-specific firmware commands and events, radio queues, regulatory and antenna policy, scanning, association, 802.11 protection and rekeying in Ring 3 drivers and services. The authentication service enforces WPA2/WPA3 with delegated secrets. Separate radio and Bluetooth rights. No Linux driver dependency.

Both candidates appear at lines 802 and 1034 of the linked WHENCE release. The digest above identifies the Intel binary licence. Distribute unchanged binaries with notices and terms, including restrictions on endorsement, reverse engineering and patents. Keep the MIT driver licence separate. Before distribution verify the specific release, terms and any extra calibration, regulatory or profile-dependent PNVM files. Pin digests in a signed manifest and support withdrawal and replacement. Withhold distribution if rights or identity are uncertain. No firmware bundled, loaded or tested. No radio access, association or physical trial.
