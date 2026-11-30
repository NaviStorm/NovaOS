# Vérifications hors ligne et inventaire Windows / Offline checks and Windows inventory

## Premier EFI observé / Measured first EFI

Analyse du 30 novembre 2026 à partir de la petite image de référence existante. La précédente qualification relie ce PE bit à bit à celui de l’image Kingston de 4 005 560 320 octets. L’empreinte SHA-256 de l’image Kingston est `134bcb6504d9fdb4bf31c9aead3d47928b5583258017d4e30d61fb6fa215c0e2`. Le contrôle ci-dessous lit l’archive en mémoire. Il n’ouvre aucun magasin UEFI et ne crée aucun fichier image. [Qualification Kingston](../../validation/a8-diagnostic-final/nominal.json) · [Construction](../../validation/preparation-a8/construction.json)

Read-only analysis of the existing compact reference image. Prior evidence establishes identical EFI bytes on the full Kingston geometry. This command uses the existing 5E analysis environment. It processes bytes in memory without mounting a volume, building an image or starting firmware.

```sh
py5e=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
"$py5e" -B - <<'PY'
import gzip, hashlib, sys, pefile
from pathlib import Path
from virt.peutils.pesign import pe_authenticode_hash
sys.path.insert(0, "novaOS/boot/preparation-a8")
from support_a8 import fat_files, geometry
image = gzip.decompress(Path("novaOS/docs/validation/preparation-a8/novaos-a8-labo-68mio.img.gz").read_bytes())
esp = fat_files(image, geometry(image)["NOVAOS"], "NOVAOS")
raw = esp["EFI/BOOT/BOOTX64.EFI"]
print("SHA256", hashlib.sha256(raw).hexdigest())
with pefile.PE(data=raw) as pe:
    print("Authenticode", pe_authenticode_hash(pe).hex())
    h = pe.OPTIONAL_HEADER
    print("SectionAlignment", h.SectionAlignment, "DllCharacteristics", hex(h.DllCharacteristics))
    print("CertificateTable", h.DATA_DIRECTORY[4].Size)
    for section in pe.sections:
        print(section.Name.rstrip(b"\0").decode(), hex(section.Characteristics))
PY
```

| Propriété / Property | Résultat / Result |
|---|---|
| SHA-256 du PE complet / full PE | `61856c13511ddbe3e2d687274714daa44ccaa887436f962cc3855da0ed560f90` |
| SHA-256 Authenticode | `5205b7ad84ca2abee2ffe007fc68c80e8fc95fa588530a3b03ba2069e1d2380c` |
| Certificate Table | 0 octet / bytes |
| SectionAlignment, DllCharacteristics | 4 096 octets / bytes, `0x0` |
| Sections | `.text 0x60000020`, `.reloc 0x42000040`, `.data 0xc0000040` |

Le PE n’a pas de signature Authenticode embarquée ni de section `.sbat`. Les sections respectent l’alignement observé de 4 Kio et aucune ne combine écriture et exécution. Le bit NX_COMPAT est absent. Une simple modification de ce bit ne qualifie pas les allocations exécutables, la pile ou le passage au noyau sous un firmware qui applique NX. Faire examiner les exigences applicables au binaire à soumettre. Le correctif NovaOS résout le support à partir du `DeviceHandle` de l’image EFI chargée. Un futur second étage derrière shim devra retrouver la même partition USB et son parent sans sonde des disques internes, y compris si le handle fourni est différent ou incomplet. Refuser ce cas tant que le chemin n’est pas prouvé. [Exigences PE/COFF](https://learn.microsoft.com/en-us/windows-hardware/drivers/bringup/uefi-ca-memory-mitigation-requirements) · [Résolution USB du chargeur](../../../boot/live-5z/limine-usb.patch)

The certificate table and SBAT section are absent. Section alignment is 4 KiB and no section has both write and execute flags. NX_COMPAT is clear. Setting the bit alone cannot establish runtime NX compatibility for allocations, stack and kernel handoff. The NovaOS patch derives the allowed USB partition and parent from the loaded EFI image’s DeviceHandle. A future shim second stage must establish the same authorized origin without probing internal disks. An ambiguous or missing handle requires refusal.

Référence source du chargeur / Loader source reference: `limine-10.8.5.tar.xz`, SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. La recette NovaOS ajoute son correctif USB et scelle la configuration. / The NovaOS recipe applies its USB patch and enrolls the configuration digest. [Recette / Build recipe](../../../boot/live-5z/README.md) · [Limine 10.8.5 usage](https://github.com/Limine-Bootloader/Limine/blob/v10.8.5/USAGE.md) · [Limine 10.8.5 FAQ](https://github.com/Limine-Bootloader/Limine/blob/v10.8.5/FAQ.md)

## Lecture sur Windows / Reading Windows state

La commande commune figure dans les dossiers français et anglais. Le script fonctionne en mémoire et retourne du JSON sur la sortie standard. Il interroge uniquement Confirm-SecureBootUEFI, Get-SecureBootUEFI pour db/dbx et GetProtectionStatus du volume système via CIM. Aucun protecteur ni secret de récupération n’est demandé. En cas de refus d’accès, conserver la valeur indéterminée. Aucune modification de la politique PowerShell n’est nécessaire. [Cmdlet Microsoft](https://learn.microsoft.com/en-us/powershell/module/secureboot/get-securebootuefi) · [Méthode BitLocker](https://learn.microsoft.com/en-us/windows/win32/secprov/getprotectionstatus-win32-encryptablevolume)

The common command emits JSON on standard output and reads no recovery protector or recovery password. If policy or privileges prevent reading a field, record that field as unknown. Use only a permitted PowerShell session. For a future signed first-stage file, supply its independently calculated Authenticode SHA-256 with `-EmpreinteAuthenticode`. The default identifies the current laboratory PE. Use `-InclureAutoritesLocales` only for local inspection of deduplicated db certificate fingerprints. Keep that extended output private.

| Champ / Field | Interprétation / Interpretation |
|---|---|
| `secure_boot`, `bitlocker` | État observé de Secure Boot et de la protection du volume système. Un champ inconnu empêche une conclusion sur ce point. / Current Secure Boot and OS-volume protection status. Unknown is independent of disabled. |
| `db.autorites.ca2011_der`, `ca2023_der` | Certificats exacts des autorités **applicatives tierces**. Les champs `windows2011_der`, `windows2023_der`, `rom2023_der` identifient les autres rôles. / Exact DER membership under the relevant CA role. |
| `dbx.autorites` | Reconnaissance des certificats connus, des révocations TBS SHA-256 connues, des listes de digests et des types inconnus. Une correspondance TBS impose de vérifier la règle temporelle. / Known certificate and TBS matches, image-digest lists and unknown types. Assess revocation times privately against the final chain. |
| `db.empreinte_pe`, `dbx.empreinte_pe` | Présence du digest Authenticode demandé dans les listes SHA-256 de chaque base. Une correspondance dans dbx interdit le PE visé. L’absence de correspondance ne valide pas ses certificats. / Exact image-hash membership in each database. Other denials may still apply. |
| `autres_x509`, `x509_der_sha256_local` | La synthèse signale d’autres certificats. L’option `-InclureAutoritesLocales` les rend identifiables localement par empreinte DER, sans nom de personne. Ne pas transmettre ce champ. / Optional private list of db X.509 fingerprints, including unknown certificates. |
| `fraicheur_dbx`, `politique_sbat`, `admission_oem` | Les deux premières restent indéterminées, l’admission reste non établie. Comparer en privé la politique à une référence autorisée récente et confronter le **futur** PE, les signataires et les générations SBAT à la machine. / The report does not determine dbx freshness, shim SBAT policy or admission. A new production artifact requires independent checks. |

## Qualification effectuée / Tests performed

Sur le Mac ARM64, PowerShell 7.7.0 a exécuté **16 contrôles ESL** et **11 contrôles du collecteur OEM** sur données en mémoire. Les cas couvrent les CA, les rôles Windows/Option ROM, les données tronquées, les accès refusés, les empreintes admises ou interdites, la limitation du détail privé à db et les réponses BitLocker incomplètes. Le code historique pouvait confondre une réponse de protection incomplète avec le statut zéro par conversion de null en entier. La nouvelle lecture garde la valeur indéterminée. Aucun appel de collecte sur les deux PC. Windows PowerShell Desktop 5.1 et ses fournisseurs restent à vérifier sur place sur autorisation distincte.

PowerShell 7.7.0 on Darwin ARM64 passed 16 shared ESL checks and 11 OEM collector checks using in-memory inputs. They exercise CA roles, revocations, malformed lists, denied reads, image digest selection, private output scope and missing BitLocker fields. The earlier conversion of a missing status to integer zero could report protection off. The collector now reports unknown. Neither PC was queried. Native Windows PowerShell 5.1 and actual providers remain unqualified.

```powershell
# Public PEM directory from the laboratory's virt-firmware installation
.\novaOS\docs\secure-boot-5g\essai-synthese.ps1 -CertificatsPublics $CertificatsPublics
.\novaOS\boot\preparation-a8\essai-etat-oem.ps1 -CertificatsPublics $CertificatsPublics
```
