# Inventaire matériel Windows du MSI et du Dynabook

La MOA confirme au 1er décembre 2026 que les collectes Windows antérieures ne comprenaient aucune capture ACPI binaire. Les synthèses historiques restent disponibles. Ce collecteur prépare la première acquisition sur le GE62 6QC et le TECRA A50-J avec un seul fichier. L’acquisition physique relève d’une décision de la MOA. A8 réseau actif reste fermé. [Script autonome](../../boot/preparation-a8/novaos-inventaire-materiel.ps1) · [Dossier historique](ethernet-confinement-natif/collectes.md) · [English](inventaire-materiel-windows.en.md)

## Exécution après autorisation

1. Copier le seul fichier `novaos-inventaire-materiel.ps1` dans **Téléchargements**, sur un disque local et dans un dossier privé. Dans l’Explorateur, ouvrir ce dossier, saisir `powershell.exe -NoProfile` dans la barre d’adresse et valider.
2. Vérifier l’empreinte du script livré, puis l’exécuter depuis ce dossier. Le bloc s’arrête en cas d’écart. Utiliser Windows PowerShell **5.1 x64**, avec le compte de l’opérateur. Une session standard peut laisser Secure Boot ou Device Guard indéterminé lorsque Windows refuse la lecture.
3. Si la politique Windows interdit le fichier ou le langage nécessaire, conserver le refus et passer par le canal d’approbation du propriétaire.

```powershell
$script = '.\novaos-inventaire-materiel.ps1'
$attendu = '53ea3fb7087bd3a4c2c4b683b0768d5aac5e6e031b3d99a5783a57f401371b07'
if ((Get-FileHash -LiteralPath $script -Algorithm SHA256).Hash -ne $attendu) { throw 'Empreinte du script incorrecte' }
& "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -File $script
```

Si la politique locale par défaut est `Restricted`, le propriétaire peut autoriser l’exécution de la copie dont il vient de vérifier le SHA-256 pour **ce seul processus**. Depuis la même fenêtre et après le contrôle d’empreinte, la commande suivante lance cette copie. Utiliser une copie transférée localement. Un script marqué comme provenant d’Internet reste soumis à la vérification de signature. L’option expire à la fermeture du processus et les stratégies d’entreprise restent prioritaires.

```powershell
& "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File $script
```

Le script résout le dossier Téléchargements à l’aide de Windows. Il prépare et relit le ZIP à cet emplacement, puis lui donne son nom définitif `NovaOS-inventaire-<modèle>-<date-UTC>-<suffixe>.zip`. Le suffixe aléatoire évite les collisions entre collectes. La console indique le nom et le SHA-256 du ZIP. Conserver cette empreinte séparément pour vérifier le transfert ultérieur, puis garder l’archive dans le circuit privé du projet. Le programme utilise les fournisseurs locaux de Windows et ne transmet aucune donnée.

## Lecture du ZIP

| Entrée | Contenu et limites |
|---|---|
| `rapport.txt` | Résumé lisible du modèle, du firmware, des états de sécurité, des tables et des contrôleurs. |
| `inventaire.json` | Horodatage UTC, données firmware et CPU, topologie PCI/PnP, ressources accessibles, tables décodées, états et motifs de refus. `null` signifie indisponible ou inapplicable. |
| `ACPI/DMAR.bin`, `MCFG.bin`, `APIC.bin`, `HPET.bin` (sous `ACPI/`) | Octets exacts lorsqu’une seule instance est énumérée, que les deux lectures de taille concordent et que la validation aboutit. Pour une table invalide l’état, la taille et l’empreinte du contenu lu restent dans le JSON. Une table absente, multiple ou illisible a son propre état. |
| `SHA256SUMS` | SHA-256 des fichiers de données et de rapport. Le programme rouvre l’archive et vérifie aussi le contenu du manifeste avant publication locale. |

**ACPI.** Le contrôle porte sur la signature, la longueur déclarée, la somme modulo 256 et les bornes des structures parcourues. DMAR couvre DRHD, RMRR, ATSR et les chemins PCI correspondants. MCFG décrit les fenêtres ECAM et détecte les recouvrements de bus par segment. APIC décrit notamment les LAPIC, x2APIC, IOAPIC et surcharges d’interruption. HPET fournit l’adresse GAS et les paramètres de minuterie. Un type DMAR ou MADT non décodé apparaît dans le JSON et rend le décodage partiel. Le plafond de lecture est de 1 Mio par table ou liste, avec refus explicite dans l’état d’acquisition. Windows retourne la première instance lorsqu’une signature est dupliquée, d’où le refus d’en sélectionner une. [API du firmware Windows](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-getsystemfirmwaretable)

**PCI, radios et ressources.** Toutes les fonctions PCI présentes que le fournisseur PnP expose sont incluses, y compris les fonctions inconnues. Les liens parent/enfant utilisent des numéros propres à cette collecte. Les colonnes comprennent les codes de classe, identifiants fabricant/périphérique/sous-système/révision, adresses bus/périphérique/fonction, chemins PCI reconnus, version numérique du pilote et ressources mémoire, ports, IRQ ou canaux DMA alloués que Windows retourne. Le segment provient des formes française ou anglaise de la position Windows quand les numéros concordent. Les bus secondaires/subordonnés des ponts, les fonctions cachées par le firmware et les alias DMA peuvent rester inconnus. Le relevé n’est pas atomique en cas de branchement ou retrait pendant la lecture. [Segments PCI](https://learn.microsoft.com/en-us/windows-hardware/drivers/pci/obtaining-pci-segment-values) · [Ressources PnP allouées](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-pnpallocatedresource)

Le Wi-Fi est identifié par le type d’interface ou le médium NDIS. Les radios Bluetooth, les contrôleurs USB et les parents composites utiles sont rapprochés par PnP. Une fonction réseau de classe 0280 sans autre preuve reste de type indéterminé. Les identifiants d’instance utilisés en mémoire pour ces rapprochements sont exclus de l’export. Le rapport omet les noms de machine et d’utilisateur, numéros de série des périphériques, MAC, IP, SSID, appareils Bluetooth appairés, clés et informations de récupération. Le modèle et les champs fabricant du BIOS/CPU proviennent des déclarations OEM. Les tables binaires et la topologie sont des données techniques privées.

**CPU et sécurité.** Les groupes, masques de threads et indicateurs SMT viennent de Windows. Les identifiants APIC viennent de la MADT. La correspondance individuelle entre ces deux numérotations, le mode APIC actif et la révision du standard UEFI peuvent rester inconnus. Le rapport donne le type de démarrage, la version BIOS déclarée et le résultat de la lecture de Secure Boot. Il distingue déclaration DMAR, capacité de protection DMA signalée par Windows et état effectif de chaque unité VT-d. Les registres de traduction, les permissions DMA par demandeur et la protection avant chargement restent indéterminés. [Topologie CPU Windows](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-getlogicalprocessorinformationex) · [Indicateurs Device Guard](https://learn.microsoft.com/en-us/windows/security/hardware-security/enable-virtualization-based-protection-of-code-integrity)

## Qualification de l’outil

| Essai | Résultat |
|---|---|
| Darwin ARM64, PowerShell 7.7.0 local, compilation des déclarations natives C# | Réussi. |
| 37 contrôles PowerShell, fournisseurs et tables fictifs | Réussis. Couverture des quatre tables, entrées absentes/multiples/tronquées/altérées, changement de taille entre deux appels, topologie CPU, pont PCI, Wi-Fi/Bluetooth, classification réseau inconnue, ressources inaccessibles, confidentialité et sortie ZIP unique. |
| Python 3.15.2, relecture indépendante du ZIP fictif | Réussie. Noms et nombre des entrées, CRC, SHA-256, tailles et sommes ACPI, lien Wi-Fi/pont et absence des sentinelles privées. |
| Windows PowerShell 5.1 x64 sur le MSI et le Dynabook | Non exécuté. Les réponses réelles des fournisseurs, les droits du compte, les segments retournés et le contenu du firmware restent à vérifier à la première collecte autorisée. |

Depuis la racine du dépôt, la commande suivante reproduit les essais sans démarrer une collecte. Fournir l’exécutable PowerShell en dernier argument si nécessaire. Les deux auxiliaires sont réservés au banc de développement.

```sh
python3 novaOS/boot/preparation-a8/verifier_inventaire_fictif.py /chemin/vers/pwsh
```
