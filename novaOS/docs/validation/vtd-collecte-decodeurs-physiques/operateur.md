# Fiche opérateur / Operator card

**À utiliser uniquement après accord MOE pour préparer la clé et effectuer le démarrage passif.** Réserver la Kingston DataTraveler dédiée de 4 005 560 320 octets. L’écriture de l’image efface le contenu de cette clé. Conserver une sauvegarde Windows et le moyen de récupération BitLocker habituel. Utiliser l’état Secure Boot déjà autorisé sur chaque PC. Cette candidate a été qualifiée en mode inactif. En cas de refus du firmware, arrêter l’essai et consigner le repli éventuel.

Use only after approval for media preparation and a passive boot. Use the dedicated Kingston of the exact size above. Writing overwrites that USB device. Keep the existing Windows backup/recovery arrangement and the approved Secure Boot settings. Firmware rejection or fallback ends the attempt. Existing Windows recovery information stays private.

### Préparer sous macOS / Prepare on macOS

Depuis la racine du dépôt OS, vérifier d’abord le fichier ordinaire. Identifier la clé par débranchement/rebranchement et par son modèle, sa capacité exacte et son statut externe physique. Lire la sortie de `diskutil info`. Ne pas continuer si plusieurs supports correspondent, si la clé est montée en lecture seule ou si une sauvegarde reste nécessaire. Remplacer `N` uniquement après identification. Les commandes ci-dessous n’ont pas été exécutées sur un support physique dans ce mandat.

From the OS repository root, verify the regular file first. Identify the whole external physical USB device by unplug/replug, model and exact capacity. Inspect the disk information before substituting N. Abort on ambiguity. The final hash covers the entire raw device, including free space and the backup GPT.

```sh
set -eu
image=../OS-archives/vtd-collecte-decodeurs-physiques/novaos-vtd-passif-4005560320.img
attendu=f34db95b5f12cfc2575754a67d04a03c6bdf2c0786aec31b0d91667cd78a4025
test -f "$image"
test "$(stat -f %z "$image")" = 4005560320
test "$(shasum -a 256 "$image" | awk '{print $1}')" = "$attendu"
diskutil list external physical
```

```sh
disque=diskN
diskutil info "/dev/$disque"
diskutil info -plist "/dev/$disque" | /usr/bin/python3 -c '
import plistlib, sys
d=plistlib.load(sys.stdin.buffer)
if (d.get("Whole") is not True or d.get("Internal") is not False
    or d.get("BusProtocol")!="USB" or d.get("TotalSize", d.get("Size"))!=4005560320):
    sys.exit("Support non confirme")
'
diskutil unmountDisk "/dev/$disque"
sudo dd if="$image" of="/dev/r$disque" bs=4m
sync
diskutil unmountDisk "/dev/$disque"
relue=$(sudo shasum -a 256 "/dev/r$disque")
test "${relue%% *}" = "$attendu"
diskutil eject "/dev/$disque"
```

### Démarrer et photographier / Boot and photograph

1. Choisir la clé UEFI dans le menu ponctuel du firmware. L’entrée **NovaOS diagnostic passif** démarre automatiquement après huit secondes. Pour une collecte détaillée explicitement souhaitée, choisir la seconde entrée **NovaOS diagnostic passif + collecte QR**. Le clavier sert uniquement au menu du chargeur.
2. Attendre la synthèse fixe et photographier la totalité de l’écran, notamment le pont, les valeurs brutes, les lignes DRHD, le premier obstacle et le verdict. Une photographie suffit au démarrage standard lorsque les lignes tiennent sur la surface. Le mode QR optionnel montre les pages PCI avant de revenir au tableau. Le format QR historique porte sur la collecte EFI PCI. La photographie finale porte sur les lectures natives après remise.
3. Une observation réussie comporte un arrêt local, zéro pilote actif et un résultat explicite pour chaque DRHD. Une attribution positive exige un registre correspondant actif et stable, des adresses concordantes et toutes les exclusions validées. Un refus documenté reste une collecte exploitable. Une ligne manquante, un redémarrage, un écran illisible ou une discordance d’identité se consignent comme essai incomplet. Photographier le premier défaut visible et arrêter. Ne pas essayer d’activer un pilote.
4. Éteindre conformément au scénario autorisé, retirer la clé après extinction et démarrer Windows volontairement. Distinguer ce retour d’un repli automatique du firmware. Le retour à Windows ne mesure aucune E/S physique.

Use the one-time UEFI boot menu. Let the first entry time out for the static photograph, or select the second entry for the optional EFI PCI QR sequence. Capture the full final screen and first refusal. A completed passive run requires a local halt, zero active drivers and explicit per-unit outcomes. Record unreadable output, missing rows, unexpected reboot, identity mismatch or firmware fallback as incomplete. Power off, remove USB after shutdown, then deliberately boot Windows. No further hardware activation is authorized.

| Machine | Repères issus des collectes précédentes / Expected inventory, subject to live verification |
|---|---|
| MSI GE62 6QC | 8086:1910 rev 07. Deux DRHD déclarées. Graphique GFXVTBAR et défaut VTVC0BAR. Les voisins attendus comprennent EDRAM, GDXC, EP et DMI. |
| Dynabook TECRA A50-J | 8086:9a14 rev 01. Quatre DRHD déclarées. Graphique, deux sous-arbres 00:07.0/.1 et défaut. Sept registres candidats, dont IPU et quatre iTBT. Un registre désactivé reste possible. |

These identifiers are offline expectations. Actual values and admission decisions must come from the new boot. Physical Ethernet and USB DMA ownership remain outside this diagnostic.
