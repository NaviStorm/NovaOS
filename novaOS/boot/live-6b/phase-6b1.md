# Reproduire le candidat APIC 6B.1

Le [rapport](../../docs/live-noyau-6b1.md) identifie les deux ELF et le périmètre de qualification. Partir du commit de livraison sur macOS avec les dépendances de [6B](README.md) et l’archive source Limine 10.8.5 de SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. Vérifier une réserve de 30 Gio et utiliser deux répertoires de construction neufs. Les commandes portent sur des fichiers ordinaires.

## Contre-lecture des preuves publiées

Depuis la racine du worktree, ces commandes ne démarrent aucune VM.

```sh
set -eu
preuves=novaOS/docs/validation/live-noyau-6b1
(cd "$preuves" && shasum -a 256 -c SHA256SUMS)
for isa in arm64 x86_64; do
    /usr/bin/arch "-$isa" /usr/bin/python3 -B novaOS/boot/live-6b/preuves_6b1.py "$preuves/observations.tar.gz"
done
gzip -dc "$preuves/novaos-live-x86_64.img.gz" | shasum -a 256
```

## Construction et laboratoire

```sh
set -eu
export NOVAOS_TMPDIR="$(dirname "$PWD")/tmp" TMPDIR="$(dirname "$PWD")/tmp/" PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export OVMF=/opt/homebrew/share/qemu/edk2-x86_64-secure-code.fd
export OVMF16=/Applications/UTM.app/Contents/Resources/qemu/edk2-x86_64-secure-code.fd
export OVMF_VARS=/opt/homebrew/share/qemu/edk2-i386-vars.fd
src=novaOS/build/limine-10.8.5.tar.xz
b=novaOS/build/rejeu-6b1
sh novaOS/boot/live-5z/construire.sh "$b/final" "$src" 6b1 4005560320
sh novaOS/boot/live-5z/construire.sh "$b/final-pannes" "$src" 6b1-pannes 4005560320
python3 -B novaOS/boot/live-5z/image.py verifier "$b/final/novaos-live.img" --sha256 2739e8719378720af51f764e9b5b4191276689c25dc1214e38c90b611a198b62
sh novaOS/boot/live-6b/campagne-6b1.sh "$b/qualification" "$b/final" "$b/final-pannes"
for cible in aarch64-apple-darwin x86_64-apple-darwin; do
    rustup run stable rustc --edition=2024 --test --target "$cible" novaOS/boot/live-6b/tests_calcul.rs -o "$b/calcul-$cible"
    "$b/calcul-$cible" >"$b/calcul-$cible.log"
done
```

Le banc utilise le verrou commun, une image USB en lecture seule et un SATA synthétique de 4 Mio par démarrage. Les firmwares Homebrew et UTM ainsi que le magasin initial sont identifiés dans chaque JSON. Les profils à injection exigent le symbole présent exclusivement dans l’ELF de pannes. Les lectures LAPIC indépendantes proviennent du moniteur QEMU. Les tableaux CPUID absents du modèle restent absents dans le compte rendu.

Pour reproduire la comparaison avec l’ancien noyau, fournir l’image 6B publiée et son ELF correspondant (le fichier `NOVAOS.ELF` de son ESP contient les symboles nécessaires). Les arguments sont dans l’ordre profil, image, ELF, firmware, variables et répertoire neuf. Le banc refuse un SHA-256 différent de celui du profil.

```sh
python3 -B novaOS/boot/live-6b/comparer_irq0.py 6b "$IMAGE_6B" "$ELF_6B" "$OVMF" "$OVMF_VARS" "$b/pic-6b"
python3 -B novaOS/boot/live-6b/comparer_irq0.py 6b1 "$b/final/novaos-live.img" "$b/final/stage/NOVAOS.ELF" "$OVMF" "$OVMF_VARS" "$b/pic-6b1"
```

Pour les régressions ordinaires, construire par `make -C novaOS ARCH=aarch64 kernel` et `make -C novaOS ARCH=x86_64 kernel` dans des `CARGO_TARGET_DIR` privés. Sous le verrou partagé, lancer `novaOS/tests/smp.py` pour chaque `NOVA_ARCH` avec `NOVA_KERNEL_ELF` pointant sur le noyau ordinaire correspondant. Le test exécute 1, 2 et 4 CPU. Vérifier `novaOS/scripts/generate_abi.py --check` et `novaOS/tests/abi_registre.py` avec Clang du SDK Darwin. Conserver le rapport et les mesures utiles avant de retirer les sorties privées.
