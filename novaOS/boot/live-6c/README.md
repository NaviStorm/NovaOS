# Reproduire la qualification NOVALOGS 6C

Les commandes s’exécutent depuis la racine du worktree dédié. Le seul support accepté par le banc est un fichier ordinaire. Le répertoire de sortie doit être neuf et la réserve disque supérieure à 30 Gio. Chaque VM acquiert le verrou QEMU commun. Les preuves publiques se vérifient hors VM.

## Vérification publique

Utiliser OpenSSL 3 et Python 3.9 ou ultérieur. La contre-lecture n’ouvre aucun média et utilise la clé publique suivie en 5M. Sur le Mac du laboratoire, exécuter les deux interpréteurs et les tests de bornage.

```sh
d=novaOS/boot/live-6c
p=novaOS/docs/validation/live-noyau-6c
export PATH="/opt/homebrew/opt/openssl@3/bin:$PATH"
for a in arm64 x86_64; do
  /usr/bin/arch "-$a" /usr/bin/python3 -B "$d/contrelecture_6c.py" verifier "$p/qualification-native.zip"
  /usr/bin/arch "-$a" /usr/bin/python3 -B "$d/test_limites_6c.py"
done
(cd "$p" && shasum -a 256 -c SHA256SUMS)
```

## Reconstruction et campagne native

Préparer les variables suivantes dans l’environnement du laboratoire.

| Variable | Contenu |
| --- | --- |
| `B` | Répertoire privé de construction, sous le worktree |
| `NOVAOS_TMPDIR` | Temporaire partagé du projet prescrit par AGENTS.md |
| `LIMINE_SRC` | Archive de Limine 10.8.5 contrôlée par le constructeur 5Z |
| `EDK5Q` | Copie EDK II instrumentée 5Q, avec la bibliothèque de vérification de ce profil |
| `QEMU_SRC` | Source du modèle QEMU 11.1.3 déjà qualifié en 5J |
| `BASE5J` | Répertoire de construction 5J contenant le modèle et la référence du framebuffer |
| `PY_LABO` | Python du banc 5Q avec ses dépendances historiques |
| `CLE_RECUS_LABO` | Référence locale du signataire historique, fournie confidentiellement au processus |

```sh
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR="$NOVAOS_TMPDIR/"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
d=novaOS/boot/live-6c
mkdir -p "$B"
sh novaOS/boot/live-5z/construire.sh "$B/normal" "$LIMINE_SRC" 6c-qemu 71303168
sh novaOS/boot/live-5z/construire.sh "$B/pannes" "$LIMINE_SRC" 6c-qemu-pannes 71303168
python3 -B novaOS/boot/live-5z/image.py assembler "$B/normal/stage" "$B/normal/novaos-4005560320.img" --octets 4005560320
python3 -B "$d/firmware_labo.py" "$EDK5Q" "$B/bds" --remise-native
cc -std=c11 -O2 -Wall -Wextra -Werror -dynamiclib -undefined dynamic_lookup -DNOVA6C_TEMOIN_SMP \
  $(pkg-config --cflags glib-2.0) -I "$QEMU_SRC/include/plugins" \
  novaOS/boot/diagnostic-5q/controle_cpu.c -o "$B/temoin-smp.dylib"
fw="$B/bds/edk/Build/OvmfX64/RELEASE_CLANGDWARF/FV/OVMF_CODE.fd"
"$PY_LABO" -B "$d/qualification_native.py" "$B/campagne" "$B/normal" "$B/pannes" "$fw" "$B/temoin-smp.dylib" "$BASE5J"
mkdir "$B/preuves"
python3 -B "$d/livraison_native.py" "$B/campagne" "$B/normal" "$B/pannes" "$B/preuves"
```

Les empreintes des entrées qualifiées sont figées dans `qualification_native.py`. Les modules Rust utilisent le backend scalaire d’Ed25519 déjà présent dans le projet. Le banc compare les segments chargeables de l’ELF avec ceux de sa copie symbolisée avant d’employer un point d’arrêt. Il attend le témoin réel `nova_start`, un retour EFI réussi et le défi émis par le BSP. Le témoin de panne exige le symbole d’injection historique, absent du binaire nominal. Pour cibler une cellule, utiliser `--cellule NOM`. Le rejeu utilise le reçu de la cellule `cpu-1` de la même campagne.

## Relecture des journaux avec trois systèmes

L’image `campagne/serie/support-serie.img` contient l’état de la série complète. Le témoin `fichiers-natifs.zip` provient des trois fichiers constatés à chaque démarrage. Exécuter les lecteurs séquentiellement après la fin de la série. Les trois lecteurs ouvrent l’image en lecture seule. Le lecteur Windows utilise le `rust-lld` de la chaîne Rust stable et son propre CD de comparaison.

```sh
export PATH="$(dirname "$(rustup which --toolchain stable rustc)"):/opt/homebrew/opt/llvm/bin:$PATH"
s=novaOS/boot/diagnostic-5n
img="$B/campagne/serie/support-serie.img"
zip="$B/preuves/fichiers-natifs.zip"
python3 -B "$s/lecture_macos.py" "$img" "$zip"
python3 -B "$s/lecture_linux.py" "$ISO_ALPINE" "$img" "$zip" "$B/alpine"
python3 -B "$s/lecture_windows.py" "$ISO_WINPE" "$img" "$zip" "$QEMU_SHARE" "$B/winpe"
```

Pour les deux contrôles vidéo supplémentaires, exécuter l’adaptateur `transfert.py` avec les mêmes paramètres que la cellule `cpu-1`, l’option `--ecran` et un répertoire neuf. Effectuer un passage avec `--natif nominal` et un avec `--natif absent`. L’adaptateur lit la surface GOP par QMP et compare ses pixels avec la police de référence.

Les commandes de contre-lecture, les deux lecteurs invités et l’exporteur hôte 5N restent séparés du chemin d’écriture du noyau. A8 reste fermé.
