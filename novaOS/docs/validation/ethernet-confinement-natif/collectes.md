# Collectes privées MSI et Dynabook

## Recherche sur le Mac du 1er décembre 2026

Le répertoire frère `OS-archives/` contient trois images de livraison génériques et deux archives d’exécutables réseau. Dans les trois images, l’ESP contient le démarrage et ses licences, les 24 emplacements de journaux sont vides. Les archives des exécutables IPv4/ICMP et du socle réseau contiennent respectivement leurs livraisons de laboratoire. Aucune DMAR physique binaire ni arborescence PCI complète des deux PC n’a été retrouvée dans ces éléments. La recherche ciblée des collectes antérieures, y compris sous les anciens noms « Lenovo » et « Killer », a retrouvé les synthèses ci-dessous. Les archives privées chiffrées du SSD externe n’ont pas été ouvertes. Une collecte peut encore se trouver sur le Windows d’origine.

| Machine | Preuve conservée | Données manquantes pour rejouer la résolution |
|---|---|---|
| MSI GE62 6QC, BIOS E16J5IMS.11D | La MOA a rapporté DMAR, MCFG et APIC valides, deux DRHD, une fenêtre ECAM, un IOAPIC. L’E2400 1969:e0a1 à 03:00.0 et le SATA relèvent de l’unité par défaut candidate U2. Le rapprochement historique ne leur attribuait aucune portée RMRR ou ATSR. | Octets des tables, segment et chemins complets des fonctions et ponts, fenêtres de bus, périmètre xHCI et éventuels alias. U2 est un nom de la synthèse. |
| Dynabook TECRA A50-J | I219-V13 8086:15fc à 00:1f.6. L’inventaire EFI antérieur comptait 21 fonctions PCIe et affichait le refus VT-d `Table`. | DMAR et MCFG binaires, DRHD explicites et par défaut, portées, RMRR, segment, PCI complet avec liens réseau/USB/stockage. L’ancien message ne localise aucun octet incriminé. |

Sources des observations physiques. [Synthèse MSI 5D](../../killer-e2400-5d/README.md) · [Inventaire Dynabook](../../diagnostic-standard-dynabook.md) · [Registre physique](../qualifications-demarrage.md)

## 1. Retrouver la collecte sans la refaire

Sur le PC d’origine, après accord MOA pour toute intervention, utiliser Windows PowerShell x64 avec le compte qui avait exécuté la collecte. Depuis une copie privée déjà disponible, on peut examiner ces mêmes fichiers hors ligne. Cette commande liste uniquement les dossiers existants du profil.

```powershell
Get-ChildItem -LiteralPath $env:LOCALAPPDATA -Directory -Filter 'NovaOS-ACPI-*' |
    Select-Object Name, LastWriteTime
```

Choisir explicitement le dossier correspondant au bon PC et à la bonne campagne. Comparer les noms présents, leurs longueurs et SHA-256. Chercher `DMAR.bin`, `MCFG.bin`, `APIC.bin`, `local.json`, `synthese-moe.json` et une éventuelle `topologie-pci-privee.json`. Le collecteur historique enregistrait les tables brutes avant son résumé PnP limité au Killer et au SATA. Sur le Dynabook, le filtre Killer ne renseigne pas l’I219.

```powershell
$d = Read-Host 'Chemin complet du dossier prive choisi'
Get-ChildItem -LiteralPath $d -File | ForEach-Object {
    [pscustomobject]@{ Nom=$_.Name; Octets=$_.Length; SHA256=(Get-FileHash -LiteralPath $_.FullName).Hash }
}
```

## 2. Complément proposé, soumis à validation MOA

Si les données existantes suffisent, procéder à la relecture hors ligne. Si elles sont incomplètes, demander un accord distinct pour la machine et les données manquantes. Pour une nouvelle capture cohérente, lancer les deux scripts depuis la racine du dépôt sous le même Windows démarré, sans changement de périphérique, de configuration ni de session entre les deux. Garder la politique d’exécution existante. Si l’un des outils est indisponible ou interdit, consigner le champ inconnu.

```powershell
.\novaOS\docs\killer-e2400-5c\inventaire\acpi-5c1.ps1
$d = Read-Host 'Dossier prive neuf indique par le collecteur ACPI'
.\novaOS\boot\preparation-a8\topologie-windows.ps1 -Dossier $d
```

Le script ACPI historique a pour SHA-256 `bcd868f7c00f1c1c5c36fae3e4f98453ee8269c74fa18d2b198f9efc493b3d81`. Le nouveau script de topologie a été relu sur le Mac. Son exécution sur Windows reste à valider par la MOA.

Le premier script demande les trois tables au fournisseur ACPI Windows. Le second interroge les fonctions PCI présentes et leurs parents PnP, collecte bus, périphérique, fonction, identités PCI, chemins, modèle et version du BIOS, puis référence les tables par empreinte. Les seules écritures visées sont les rapports dans le dossier local privé. Le second script crée un fichier neuf et refuse l’écrasement. Une topologie PnP recueillie à une date différente d’une table archivée doit porter sa propre provenance. Pour vérifier le matériel Windows sans pilote tiers, `pnputil /enum-devices /instanceid "<instance-pont>" /resources` peut compléter les ressources si cette option est disponible sur la version installée. Garder ces fichiers privés et indiquer uniquement leur emplacement local à la MOA. [Lecture des tables ACPI](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-getsystemfirmwaretable) · [Adresse PnP](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/devpkey-device-address) · [Options de PnPUtil par version](https://learn.microsoft.com/en-us/windows-hardware/drivers/devtest/pnputil-command-syntax)

## 3. Contrôles de réception et limites

- Vérifier signature, longueur ACPI déclarée, somme de contrôle et nombre d’exemplaires. Conserver les octets et les empreintes avec la machine, le BIOS et la date. Signaler chaque table absente, tronquée ou multiple.
- Rapprocher les segments et bus MCFG, les ports PCI ancêtres et les chemins DRHD/RMRR. Pour un pont de type 1, établir ses trois numéros de bus primaire, secondaire et subordonné. Ni l’UID de PCIROOT ni le dernier bus enfant observé ne justifient un segment ou une borne. L’inventaire Windows peut laisser ces champs inconnus. Le nouveau diagnostic passif relève les trois champs via l’interface PCI du firmware pour un futur essai autorisé.
- Conserver les attributions ambiguës, les alias inconnus et les RMRR hors périmètre dans le verdict. Une collecte Windows ne peut prouver l’état des domaines, des permissions, des transactions en vol, de l’IRTA ou des interruptions au démarrage ultérieur de NovaOS. Aucune collecte physique supplémentaire n’a été effectuée pendant ce mandat.
