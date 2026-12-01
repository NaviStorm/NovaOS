# Reproduction et préparation sur macOS · Operator instructions

Depuis la racine du dépôt, ces commandes vérifient les livrables et reconstruisent le fichier image dans un répertoire neuf de OS-build. Conserver au moins 30 Gio disponibles pendant la qualification. Run from the repository root with a new output directory. Reconstruction operates on regular files.

```sh
set -eu
doc=novaOS/docs/validation/correction-regression-dynabook
(cd "$doc" && shasum -a 256 -c SHA256SUMS)
out=$(mktemp -d ../OS-build/candidat-passif.XXXXXXXX)
img="$out/novaos-passif-4005560320.img"
python3 -B novaOS/boot/preparation-a8/geometrie.py "$img" --octets 4005560320 --regression-smp
test "$(stat -f %z "$img")" = 4005560320
printf '%s  %s\n' a26ce854c69095daad097db70dae4615b6959baedc709abd7139b15bde7a2d1a "$img" | shasum -a 256 -c -
```

**Relecture hors VM.** Le programme reconstruit chaque pixel des captures, vérifie le témoin ancien et les preuves Q35/ArmVirt et les retraits des magasins. Offline replay uses the public glyph table from the pinned font8x8 Cargo package.

```sh
police=$(ls "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs | head -1)
python3 -B novaOS/boot/preparation-a8/relire_regression.py "$doc/preuves.tar.gz" "$police"
```

**Reproduction du laboratoire.** `chargeur.sh` vérifie l’archive Limine 10.8.5, applique les modifications de ce profil et compile le chargeur. Construire deux fois avec `candidat.py SORTIE SOURCE_LIMINE`. Utiliser `support_a8.py SORTIE/stage FICHIER --octets 4005560320`. Le pilote du banc est `regression.py RACINE mesurer CAS ESSAI`, avec CAS dans `ancien-irq0, nouveau-irq0, mono, duo, quad, discontinu, actif, efi-inactif, efi-actif`. Il attend le média historique archivé, les ELF de la construction pour la lecture indépendante du texte CPL3, la sortie `final/stage`, et le fichier `final.img`. Chaque utilisation d’un magasin jetable requiert un accord lié aux entrées selon la politique OVMF du dépôt. La relecture des preuves archivées fonctionne sans cet accord. Le CD ArmVirt emploie `armvirt-smp.sh RACINE ARCHIVE_LIMINE PYTHON ELF`, puis `regression_arm.py RACINE ISO --elf ELF --gic 2` et les accords de campagne. Réutiliser le verrou commun.

**Lab reproduction.** Use the two candidate builds, exact disk size, listed case names and pinned host inputs above. Supply matching loader sources, ELF files, GIC backend dependencies and scoped store approvals. The harness acquires the shared QEMU lock and parses trust variables on each run. Original stores and the previous physical image are inputs. Independent archive replay requires no firmware writes.

## Réservé à la MOA après accord physique · After explicit physical approval only

La préparation efface la totalité de la clé sélectionnée. Vérifier visuellement **Kingston DataTraveler 2.0**, connexion externe USB, disque entier et **4 005 560 320 octets**. Refaire cette identification après toute reconnexion. Sauvegarde Windows et moyen de récupération BitLocker accessibles à la MOA. Employer le menu ponctuel dans l’état Secure Boot convenu. Aucune modification du BIOS ou de la politique de révocation n’est requise par cette procédure. Arrêter en cas de doute sur la cible ou la récupération.

These commands overwrite the selected **whole USB stick**. Verify the exact external Kingston and byte size, confirm the operator has authorized the write, and have Windows recovery material ready. The script asks for the disk identifier again. Full-device read-back must match before the stick is used on either PC.

```sh
# Dans le même shell que la vérification d’image / use the verified img above
/bin/sh -eu -s -- "$img" <<'SH'
img=$1
expected=a26ce854c69095daad097db70dae4615b6959baedc709abd7139b15bde7a2d1a
test "$(stat -f %z "$img")" = 4005560320
printf '%s  %s\n' "$expected" "$img" | shasum -a 256 -c -
diskutil list external physical
printf 'Disque entier Kingston vérifié (ex. diskN) : ' >/dev/tty
read -r id </dev/tty
printf '%s\n' "$id" | grep -Eq '^disk[0-9]+$'
diskutil info "/dev/$id"
diskutil info -plist "/dev/$id" | python3 -c 'import plistlib,sys
d=plistlib.load(sys.stdin.buffer)
sys.exit(0 if d.get("Whole") is True and d.get("Internal") is False
    and d.get("BusProtocol")=="USB" and d.get("TotalSize")==4005560320 else 1)'
printf 'Confirmer le même identifiant après vérification de la marque et du média : ' >/dev/tty
read -r confirm </dev/tty
test "$confirm" = "$id"
diskutil unmountDisk "/dev/$id"
sudo dd if="$img" of="/dev/r$id" bs=4m
sync
diskutil unmountDisk "/dev/$id"
actual=$(sudo shasum -a 256 "/dev/r$id")
test "${actual%% *}" = "$expected"
diskutil eject "/dev/$id"
SH
```

Démarrer les deux machines avec la même clé ainsi vérifiée. Employer l’affichage local, photographier les jalons sans donnée personnelle. L’arrêt local peut nécessiter une extinction manuelle. Retirer la clé avant le retour volontaire à Windows. Documenter séparément tout rejet EFI, repli firmware ou écran figé. Un retour à Windows ne mesure pas les E/S antérieures du firmware.

Use the same stick, record the screen and follow the local halt with the agreed manual shutdown. Remove USB before the voluntary Windows restart. Record any firmware fallback separately. A Windows restart supplies no evidence about earlier internal I/O.
