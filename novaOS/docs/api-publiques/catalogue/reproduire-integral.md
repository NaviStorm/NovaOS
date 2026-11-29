# Reproduction · Reproducing the extraction

Les commandes utilisent un Mac de collecte avec Xcode, Clang, les SDK macOS indiqués, Qt et les GIR installés. Le lecteur du catalogue et le générateur HTML utilisent la bibliothèque standard Python. Exécuter depuis la racine du dépôt. `NOVAOS_TMPDIR` doit désigner un répertoire privé de la campagne. Vérifier l’espace avant chaque extraction et garder 30 Gio libres.

The extraction host uses Xcode, Clang, the macOS SDKs listed below, Qt and installed GIR packages. The catalogue reader and HTML generator need only the Python standard library. Run at repository root with a private campaign directory in `NOVAOS_TMPDIR`. Check available space before each extraction and maintain a 30 GiB reserve.

```sh
set -eu
: "${NOVAOS_TMPDIR:?}"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1
tool=novaOS/scripts/inventaire_externe/integral
df -Pk "$NOVAOS_TMPDIR"
python3 -B "$tool/prepare.py" fetch "$NOVAOS_TMPDIR"
python3 -B "$tool/prepare.py" headers "$NOVAOS_TMPDIR"
python3 -B "$tool/unix.py" "$NOVAOS_TMPDIR"
python3 -B "$tool/windows.py" "$NOVAOS_TMPDIR"
python3 -B "$tool/registries.py" "$NOVAOS_TMPDIR" /opt/homebrew/share/gir-1.0
python3 -B "$tool/headers.py" musl "$NOVAOS_TMPDIR"
python3 -B "$tool/debian.py" "$NOVAOS_TMPDIR" linux
python3 -B "$tool/debian.py" "$NOVAOS_TMPDIR" glibc
python3 -B "$tool/libraries.py" "$NOVAOS_TMPDIR"
python3 -B "$tool/headers.py" qt "$NOVAOS_TMPDIR" --qt-lib /opt/homebrew/lib
python3 -B "$tool/qt_meta.py" /opt/homebrew/share/qt/metatypes
python3 -B "$tool/qml.py" /opt/homebrew/share/qt/qml
for arch in arm64 x86_64; do
  python3 -B "$tool/apple.py" "$arch" "$NOVAOS_TMPDIR/current-$arch"
  python3 -B "$tool/apple_c.py" "$arch" "$NOVAOS_TMPDIR/public-headers-$arch"
  for edition in 14.5 15.2 26.5; do
    python3 -B "$tool/apple.py" "$arch" "$NOVAOS_TMPDIR/$edition-$arch" \
      --sdk "/Library/Developer/CommandLineTools/SDKs/MacOSX$edition.sdk"
  done
done
python3 -B novaOS/scripts/inventaire_externe/reference_api.py build
python3 -B novaOS/scripts/inventaire_externe/reference_api.py verify
python3 -B novaOS/tests/catalogue_integral.py
python3 -B "$tool/audit.py" objects
python3 -B "$tool/audit.py" website
python3 -B "$tool/report.py"
```

Pour un contrôle indépendant du compilateur, utiliser un cache neuf. Pour les index normatifs supplémentaires de l’Issue 8, fournir localement une copie autorisée. Les racines contiennent `idx/`, `basedefs/`, `functions/` et `utilities/`. Les tests de navigation utilisent Chromium installé, avec le réseau simulé hors ligne.

Use a fresh cache for an independent compiler verification. Supply a locally authorized copy for additional Issue 8 normative indexes. The root contains `idx/`, `basedefs/`, `functions/` and `utilities/`. The browser qualification uses an installed Chromium with offline network emulation.

```sh
python3 -B "$tool/apple.py" arm64 "$NOVAOS_TMPDIR/replay-foundation" --check-module Foundation
CHROMIUM="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  node novaOS/tests/reference_api_navigateur.mjs
```

La commande facultative est `python3 -B "$tool/posix_local.py" "$POSIX_ISSUE8_HTML"`. Les refus et manques font partie du résultat. Une mise à jour de SDK nécessite un cache neuf et une édition identifiée. Pour une diffusion ultérieure validée par la MOE, empaqueter seulement le contenu du répertoire `reference/` à la racine du site. Le fichier `CNAME` contient `docs.novaos.fr` et `.nojekyll` est vide. La préparation et les tests de ce mandat se déroulent sur la branche du catalogue.

The optional command is `python3 -B "$tool/posix_local.py" "$POSIX_ISSUE8_HTML"`. Rejections and gaps are part of the result. SDK upgrades require a fresh cache and a distinct edition. For a future MOE-approved deployment, package only the contents of `reference/` at the site root. Use `docs.novaos.fr` in `CNAME` and an empty `.nojekyll`. This campaign stages and tests the candidate on the catalogue branch.


Les éditions successives restent dans des manifestes consultables. Le collecteur archive automatiquement une édition entièrement remplacée et refuse le remplacement partiel de plusieurs éditions. Dans ce dernier cas, conserver les éditions antérieures dans le manifeste ou utiliser un nouveau nom de collecte versionné.

Successive editions remain queryable. The collector archives a fully superseded edition automatically and rejects partial replacement of a set of editions. In the latter case retain previous editions in the manifest or choose a new versioned collection name.

Pour préparer et contrôler une archive de prépublication à partir du commit validé, exécuter la commande ci-dessous avec une destination libre. Elle vérifie chaque fichier décompressé contre les octets du commit. La mise à jour de la branche Pages exige la validation de la MOE.

To prepare a release candidate from the verified revision, run the command below using a new output path. It compares each decompressed file against the committed bytes. Publishing to the Pages branch requires MOE approval.

```sh
python3 -B "$tool/pages.py" HEAD "$NOVAOS_TMPDIR/docs-novaos-fr-candidat.zip"
```
