> [Original / original](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/sources.md). Archive documentaire. Commandes, empreintes et résultats se rapportent au dépôt source. Documentation snapshot. Commands, checksums and results refer to the source tree. A8 fermé / closed.

# Références et données vérifiables · Sources and reproducible data

[Décision FR](README.md) · [Decision EN](README.en.md) · [Modèle / Model](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/modele.py)

## Spécifications · Specifications

* **I5** · Intel VT-d Architecture Specification, D51397-017, révision 5.0, août 2024. [PMR, §11.4.8, pages PDF 281–286](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=281), notamment [table PMEN page 282](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=282). [Drainage et SRTP, §§6.5.4–6.6, pages 136–138](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=136). [DMAR, drapeaux page 167](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=167). [Abort DMA, §3.4.4, page 36](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=36), [ECAP.ADMS page 250](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=250), [RTADDR.TTM page 260](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=260). SHA-256 `a136448f2a14d49aa524106f58a139a5add90f78eef8a6abaabcc917ebc753b6`.
* **I4** · Intel D51397-016, révision 4.1, mars 2023. [Même règle de génération dans le tableau PMEN, §11.4.8, pages PDF 256–261 / Same generation rule in PMEN](https://cdrdv2-public.intel.com/774206/vt-directed-io-spec%20.pdf#page=256). SHA-256 `b0c122a5fa927578ff963636dd3abe87aed0a28f73bbf50e74dc54c099bf4aeb`.
* **U** · [UEFI 2.10 §7.4.6, EBS, carte finale / final map](https://uefi.org/specs/UEFI/2.10/07_Services_Boot_Services.html) · [PI GCD](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) · [ACPI 6.5 §6.2.11, _OSC](https://uefi.org/specs/ACPI/6.5/06_Device_Configuration.html) · [Exemple de contrat de plateforme / Platform contract example](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/oem-kernel-dma-protection).
* **L** · [Linux local, révision et fonctions L4, L6 et L7 / Local Linux revision and functions](../v025-arbitrage-autorite/sources.md). [Quirk Sunrise Point, registres +4/+8, erratum 23 et masque / register offsets, erratum and mask](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/quirks.c#L5072-L5155). La politique de groupe Linux ne certifie pas le câblage / Linux grouping policy cannot certify the wiring.
* **Limite documentaire / Source caveat.** La couverture de la [copie précédemment citée comme volume 2 Tiger Lake](https://www.avxperten.dk/files/85193/11th%20generation%20intel%C2%AE%20core%E2%84%A2%20processors%20datasheet-92784-19339387.pdf#page=1) identifie **636761, Rocket Lake bureau**, révision 002. Écarter ses tableaux PMEN plus prudents comme preuve du Tiger Lake mobile. Les deux éditions I4/I5 concordent sur la règle architecturale. Aucune validation exhaustive des errata par stepping ou des agents OEM n’a été obtenue. / The cover identifies desktop Rocket Lake. Its more conservative PMEN text cannot establish mobile Tiger Lake behavior. I4 and I5 agree on the architectural rule. Stepping errata and OEM agents have not been exhaustively verified.

## Relevés · Observations

**P** · [Rapports physiques et empreintes / Physical reports and hashes](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-remise-ethernet/preuves-physiques.json), [droits FR](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-remise-ethernet/droits.md), [EN](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-remise-ethernet/rights.md), [délégation FR](../v025-delegation-ethernet/README.md), [EN](../v025-delegation-ethernet/README.en.md). Échantillons historiques de l’image `2ad2632e…`, distincts des inventaires Windows et du modèle. / Historical samples, separate from Windows inventories and the model.

| Machine | DRHD | VER | CAP | ECAP | GSTS |
|---|---|---|---|---|---|
| Dynabook | FED84000, FED85000, FED91000 | 10 | D2008C40660462 | F050DA | 40000000 |
| Dynabook | FED90000 | 40 | 1C0000C40660462 | 29A00F0505E | 40000000 |
| MSI | FED91000 | 10 | D2008C40660462 | F050DA | 00000000 |
| MSI | FED90000 | 10 | 1C0000C40660462 | 7E3FF0505E | 00000000 |

**W** · [Inventaires et politique de diffusion / Inventories and publication policy](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/tests/fixtures/hardware/README.md) · [Empreintes originales / Original hashes](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-geometrie-ecam/sources.md). Deux archives privées du 1er décembre relues sans extraction. CRC, six empreintes internes par ZIP, signature de table DMAR, longueur, somme ACPI, empreinte connue, portées RMRR et bases DRHD contrôlés. Signature de table signifie ici les quatre caractères DMAR. Les tables publiques de test ont des adresses fictives. Seules les projections factuelles nécessaires sont reprises. / Both private archives from 1 December were read in place. Checks covered CRC, six internal digests per ZIP, DMAR magic, length, ACPI checksum, known digest, RMRR scopes and DRHD bases. Public test tables contain fictional addresses. Only necessary derived facts are used.

| Machine | CPU, pont / bridge | DMAR HAW, flags | RMRR réelles / actual, hex [start,end), segment 0 |
|---|---|---|---|
| Dynabook | i7-1165G7, 9A14 rév. 01 | 39, 05 | 00:02.0 [64000000,68800000), 72 MiB |
| MSI | i5-6300HQ, 1910 rév. 07 | 39, 03 | 00:02.0 [7B800000,80000000), 72 MiB. 00:14.0 [7A284000,7A2A4000), 128 KiB |

HAW indique ici la largeur après ajout de un à l’octet DMAR. Drapeaux bits 0, 1, 2 respectivement annonce du remappage IRQ, demande de ne pas utiliser x2APIC, déclaration sur les DMA initiés par la plateforme à la remise. Aucune garantie d’activité. / HAW includes the increment to the encoded DMAR byte. Flag bits 0, 1, 2 advertise interrupt remapping, request x2APIC opt-out and declare a platform DMA handoff restriction respectively. None proves enforcement.

## Reproduction hors ligne · Offline reproduction

Depuis ce dossier, Python 3 standard, sans privilèges / From this directory with standard Python 3, unprivileged.

```sh
shasum -a 256 -c SHA256SUMS
python3 -B preuves.py
python3 -B test_modele.py
```

Contrôle additionnel réservé au détenteur des deux ZIP, sans extraction ni publication / Optional check for the holder of both ZIPs, without extraction or upload.

```sh
python3 -B preuves.py ../../../../../OS-archives/inventaires-vtd-20261201
```

[Sortie des essais / Test output](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/resultats.txt) · [Relecture privée, projection / Private replay, projection](https://github.com/NaviStorm/NovaOS/blob/4489e7b1ba67b9b61fd5ced264c0ab71a651b5c4/novaOS/docs/validation/v025-faisabilite-reprise/relecture.txt). Le rejeu public contrôle le relevé épinglé et réaffiche les faits privés projetés. Seul le contrôle additionnel recalcule les réservations depuis les originaux. La durée hôte des tests peut varier. / Public replay checks the pinned sample and prints projected private facts. Only the optional check recomputes reservations from originals. Host test duration may vary.
