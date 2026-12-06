# Préparation USB · USB preparation

**En attente de décision MOE. Seul le contrôle du fichier est applicable actuellement.** Conserver le candidat si les PC sont indisponibles. L'écriture de la clé et les démarrages passifs sont soumis à la décision correspondante. A8 actif reste fermé dans tous les cas.

**Pending MOE decision. Only file verification applies now.** Keep the candidate if the laptops are unavailable. Media writing and passive boots require the corresponding approval. Active A8 stays closed in all cases.

## Vérifier le fichier sur macOS · Verify the file on macOS

Depuis la racine OS sur la branche publiée, dans un shell neuf. Le vérificateur lit exclusivement un fichier ordinaire. Toute erreur impose l'arrêt.

From OS on the published branch in a fresh shell. The verifier reads only a regular image file. Stop on any error.

```sh
set -eu
d=novaOS/docs/validation/v025-courtier-passif
archive=../OS-archives/v025-courtier-passif
image="$archive/novaos-passif.img"
(cd "$d" && shasum -a 256 -c SHA256SUMS)
(cd "$archive" && shasum -a 256 -c SHA256SUMS)
python3 -B "$d/verifier.py" "$image"
```

Taille attendue / expected size: `4005560320` octets / bytes. SHA-256

```text
965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b
```

## Après autorisation d'écriture uniquement · Only after media write approval

**L'écriture détruit tout le contenu du support choisi.** Utiliser uniquement la clé de qualification dédiée, sauvegardée, externe, physique, USB, de la taille exacte et à secteurs logiques de 512 octets. Débrancher les autres supports externes si possible. Identifier la clé par comparaison avant et après branchement, modèle et capacité. Ne jamais reprendre un ancien numéro de disque. Au moindre doute, arrêter.

**Writing destroys all contents of the selected device.** Use only the backed-up dedicated external physical USB test stick of exactly this size with 512-byte logical sectors. Disconnect other external media if possible. Compare the list before and after insertion, model and capacity. Never reuse an old disk number. Stop if uncertain.

```sh
diskutil list external physical
# Après insertion / after insertion
diskutil list external physical
```

Dans le même shell, remplacer `diskN` par le disque entier identifié. Relire le modèle et le caractère externe physique avant confirmation. Ne jamais choisir une partition. Le bloc suivant n'a pas été exécuté sur un support.

In the same shell replace `diskN` with the identified whole disk. Check the model and external physical status again before confirming. Never select a partition. The following block was not run on media.

```sh
(
  set -eu
  disque=diskN
  printf '%s\n' "$disque" | grep -Eq '^disk[1-9][0-9]*$'
  dev="/dev/$disque"
  brut="/dev/r$disque"
  python3 -B "$d/verifier.py" "$image" >/dev/null
  diskutil info "$dev"
  verifier_cle() {
    diskutil list -plist external physical | python3 -c '
import plistlib, sys
if sys.argv[1] not in plistlib.loads(sys.stdin.buffer.read()).get("WholeDisks", []):
    sys.exit("Disque externe physique absent / missing external physical disk")
' "$disque"
    diskutil info -plist "$dev" | python3 -c '
import plistlib, sys
p = plistlib.loads(sys.stdin.buffer.read())
ok = (p.get("DeviceIdentifier") == sys.argv[1] and p.get("Whole") is True
      and p.get("Internal") is False and p.get("BusProtocol") == "USB"
      and p.get("DeviceBlockSize") == 512
      and p.get("TotalSize", p.get("Size")) == 4005560320
      and p.get("Writable") is True and p.get("MediaReadOnly") is not True)
if not ok:
    raise SystemExit("Identité ou géométrie non confirmée / unverified device")
' "$disque"
  }
  verifier_cle
  printf 'Accord MOE obtenu, effacer / MOE approved, erase %s ? Saisir / type %s > ' "$dev" "$disque"
  IFS= read -r confirmation
  test "$confirmation" = "$disque"
  sudo -v
  diskutil unmountDisk "$dev"
  verifier_cle
  sudo dd if="$image" of="$brut" bs=4m
  sync
  diskutil unmountDisk "$dev"
  diskutil eject "$dev"
)
```

En cas d'échec, ne pas démarrer. Si la relecture intégrale facultative est retenue, avant l'éjection et volumes démontés, utiliser `sudo shasum -a 256 "$brut"` et rapprocher l'empreinte de celle du fichier. En cas d'écart, conserver le constat et arrêter. Consigner les contrôles omis. Aucun changement de firmware, de clé, de Secure Boot ou de réglage du Mac.

On failure do not boot. For optional full readback, before ejecting and with volumes unmounted, run `sudo shasum -a 256 "$brut"` and compare against the file digest. Record any mismatch and stop. Record skipped checks. Do not change firmware, keys, Secure Boot or Mac settings.

## Fiche des six modes après validation · Six runs after approval

Même clé, menu UEFI ponctuel, câble Ethernet débranché. Ne modifier aucun réglage si le firmware refuse. Le profil de laboratoire utilisait Secure Boot inactif. Garder l'identité du fichier avec chaque observation. Le menu attend huit secondes par défaut.

Same stick, one-time UEFI boot menu, Ethernet cable disconnected. Leave settings unchanged if firmware refuses. Lab Secure Boot was inactive. Keep the file identity with every observation. The menu defaults after eight seconds.

| Entrée exacte / Exact entry | MSI | Dynabook |
|---|---|---|
| NovaOS diagnostic passif | M1 STANDARD | D1 STANDARD |
| NovaOS diagnostic passif + collecte QR | M2 QR compressé / compressed | D2 QR compressé / compressed |
| NovaOS diagnostic passif + QR brut sans compression | M3 QR brut / raw | D3 QR brut / raw |

Chaque démarrage doit atteindre `VERDICT PASSIF OK` avec zéro pilote actif, aucune attribution DMA, zéro retrait incertain et aucun R02/R05. Le refus d'activer un périphérique reste attendu. Relever seulement le mode, le verdict, les masques SMP visibles, les unités attribuées et le premier écart éventuel. Marquer les compteurs non affichés comme inconnus. Les valeurs suivantes proviennent des [anciens essais physiques](../v025-remise-ethernet/physique.md).

Each boot must reach `VERDICT PASSIF OK` with zero active drivers, no DMA grant, zero uncertain withdrawals and no R02/R05. Device activation refusal remains expected. Record only mode, verdict, visible SMP masks, attributed units and the first discrepancy. Mark hidden counters unknown. These baselines come from [previous physical boots](../v025-remise-ethernet/physique.md).

| Machine | Référence passive / Passive baseline | Droit refusé / Denied right |
|---|---|---|
| MSI GE62 6QC | PCI 16/16, VT-d 2/2 | Veto NVIDIA GM107 maintenu / retained |
| Dynabook TECRA A50-J | PCI 21/21, VT-d 4/4 | BAR0 TGP non délégué, racine FED91000 conservée / no TGP BAR0 grant, FED91000 root preserved |

Pour un refus nouveau, conserver une photo lisible du premier motif et de l'étape, du BDF ou de la DRHD concernée. En mode QR, photographier les planches fixes, avec leur indication de codec réel. Aucun film. Ne jamais mélanger les démarrages. Si nécessaire, décoder localement avec le [lecteur existant](../../../boot/collecte-pci/lire-photos.sh), une sortie privée neuve par démarrage. Une page manquante ne constitue pas une preuve complète. En cas de droit inattendu ou de retrait incertain, suspendre la suite. Retirer la clé après arrêt. Noter tout retour Windows vérifié ou omis.

For a new refusal keep a readable still of the first reason and stage, BDF or DRHD. For QR modes photograph the fixed panels with the actual codec indication. No video. Never mix boots. If needed use the [existing local reader](../../../boot/collecte-pci/lire-photos.sh) with a fresh private output per boot. Missing pages leave evidence incomplete. Suspend on unexpected authority or uncertain removal. Remove the stick after shutdown. Record whether return to Windows was checked.

## Contrôle de la procédure · Procedure check

Syntaxe vérifiée sous sh et zsh. Les deux contrôles Python ont été exercés via un tube sur douze jeux de données plist fictifs. La première rédaction utilisait une lecture nécessitant un repositionnement impossible sur un tube. La version publiée lit les octets avant décodage. Pour reproduire le contrôle, fournir au premier filtre une liste `WholeDisks` avec puis sans l'identifiant fictif. Fournir au second un disque conforme, puis changer isolément l'identifiant, le caractère entier, le caractère interne, le bus, le secteur, la capacité, le droit d'écriture et l'état lecture seule. Terminer par un dictionnaire vide. Seuls les deux témoins conformes doivent passer. La reconnaissance du support réel et l'écriture restent non exécutées.

Shell syntax checked with sh and zsh. Both Python guards were tested through pipes with twelve synthetic property lists. The initial reader required seeking on a pipe. The published commands buffer the bytes before parsing. Replay the first guard with a fictitious identifier present and absent in `WholeDisks`. For the second, supply a valid disk, then vary identity, whole disk, internal flag, bus, sector size, capacity, write permission and read-only state individually. Finish with an empty dictionary. Only the two positive controls should pass. Actual device recognition and writing remain untested.
