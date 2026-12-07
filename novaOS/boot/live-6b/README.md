# Reproduire la qualification SMP 6B

Utiliser des fichiers ordinaires dans des répertoires de sortie libres. L’image du candidat a une capacité fixe de 4 005 560 320 octets. Tous les démarrages Live prennent le verrou commun des worktrees, démarrent Q35 avec TCG et ouvrent l’image USB en lecture seule. La VM possède un SATA jetable de 4 Mio et un e1000e relié à un réseau émulé isolé. Ce protocole n’utilise aucun support physique. [Rapport et procédure A8](../../docs/live-noyau-6b.md)

Le nouveau profil et ses preuves distinctes sont décrits dans [Reproduire la phase 6B.1](phase-6b1.md).

## Relire les preuves publiées

Depuis la racine du worktree, avec Python 3.11 ou ultérieur et une réserve de 30 Gio, vérifier les empreintes avant extraction. Le répertoire doit être neuf. La commande de décompression de l’image demande environ 3,73 Gio sur un système qui alloue tous les blocs.

```sh
set -eu
p=novaOS/docs/validation/live-noyau-6b
d=novaOS/build/relecture-6b
mkdir -p novaOS/build
mkdir "$d" "$d/preuves"
(cd "$p" && shasum -a 256 -c SHA256SUMS)
gzip -dc "$p/novaos-live-x86_64.img.gz" > "$d/novaos-live-x86_64.img"
cp "$p/image.sha256" "$d/"
(cd "$d" && shasum -a 256 -c image.sha256)
sha=e687c26d8eaef6f21f4588b75720f4e76086504847daa572dbda9a75e92c3cd0
python3 -B novaOS/boot/live-5z/image.py verifier "$d/novaos-live-x86_64.img" --sha256 "$sha"
tar -xzf "$p/observations.tar.gz" -C "$d/preuves"
(cd "$d/preuves" && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/boot/live-6b/contrelecture.py "$d/preuves"
```

Chaque cellule conserve le scanout PPM, le PNG, l’empreinte du second scanout, la MADT brute, la série, les lectures de registres de tous les CPU, les compteurs QMP, les pages de tables parcourues et les événements des périphériques. Le dossier `lancement-8` conserve aussi les pixels et les cinq mots RAM avant la remise aux AP. Les répertoires `intermediaire-*` et `reference-6a-8` ont leur propre provenance. Les images de firmware et les anciens refus y sont distingués du résultat final.

## Reconstruire et démarrer en laboratoire

L’outillage est celui de [5Z](../live-5z/README.md). Le banc de livraison utilise QEMU 11.1.3, Rust stable 1.99.1, les cibles `x86_64-unknown-none` et `x86_64-unknown-uefi` et la source Limine 10.8.5 de SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. Le constructeur travaille hors ligne. Préparer l’archive source vérifiée à l’emplacement indiqué par `archive`.

| Fichier de laboratoire | SHA-256 |
|---|---|
| OVMF fourni avec QEMU Homebrew, profils à 1–8 CPU | `32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a` |
| OVMF fourni avec UTM, profil à 16 CPU | `503a256ecc227373c92a96b7c625415489df09dfdd59a1a5beee82dd847ac296` |
| Magasin initial distribué avec QEMU, copié pour chaque démarrage | `5d2ac383371b408398accee7ec27c8c09ea5b74a0de0ceea6513388b15be5d1e` |

```sh
set -eu
export NOVAOS_TMPDIR="$(dirname "$PWD")/tmp"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
b=novaOS/build/rejeu-6b
archive=novaOS/build/limine-10.8.5.tar.xz
outil=novaOS/boot/live-6b/qualifier.py
vars=/opt/homebrew/share/qemu/edk2-i386-vars.fd
fw=/opt/homebrew/share/qemu/edk2-x86_64-secure-code.fd
fw16=/Applications/UTM.app/Contents/Resources/qemu/edk2-x86_64-secure-code.fd
sha=e687c26d8eaef6f21f4588b75720f4e76086504847daa572dbda9a75e92c3cd0
pannes=fbef05169224fd69fd01a9570d9985856dd157888908f2643614e7766605b229
sh novaOS/boot/live-5z/construire.sh "$b/candidat" "$archive" 6b 4005560320
sh novaOS/boot/live-5z/construire.sh "$b/temoin-pannes" "$archive" 6b-pannes 4005560320
for profil in 1 2 4-smt 6-discontinus 8-smt; do
    python3 "$outil" "$b/candidat" "$b/mesures/$profil" "$profil" \
        --sha256 "$sha" --firmware "$fw" --variables "$vars"
done
python3 "$outil" "$b/candidat" "$b/mesures/16" 16 \
    --sha256 "$sha" --firmware "$fw16" --variables "$vars"
python3 "$outil" "$b/candidat" "$b/lancement" 8-smt --progression \
    --sha256 "$sha" --firmware "$fw" --variables "$vars"
for numero in 1 2 3 4; do
    python3 "$outil" "$b/temoin-pannes" "$b/mesures/panne-$numero" 2 \
        --panne "$numero" --sha256 "$pannes" --firmware "$fw" --variables "$vars"
done
```

Le premier passage localise le premier EFI. Le second pose un point d’arrêt d’exécution à cette adresse et vérifie le pointeur de table système avant toute instruction. Les quatre injections du laboratoire se font par GDB après identification de l’ELF, avant la première instruction du noyau. Les paquets distribués pour un futur essai contiennent exclusivement le candidat sans crochet de panne.

La quatrième injection observe également le masque du CPU bloqué et ses registres avant la décision terminale. L’AP continue de traiter les invalidations TLB pendant que le BSP détecte l’absence de préemption. La contre-lecture hors VM utilise aussi le Python système 3.9 universel pour vérifier le même dossier avec `arch -arm64` et `arch -x86_64` sur le Mac Apple Silicon.

Le constructeur et la FAT sont réutilisables à capacité identique. Pour reproduire le contrôle binaire, reconstruire le candidat dans un autre répertoire neuf et utiliser `cmp` sur les deux images complètes. Les profils ordinaires utilisent `novaOS/tests/smp.py` avec le noyau de chaque architecture, dans une session tenant le verrou QEMU. Le registre se contrôle avec `make -C novaOS abi-check` et `python3 -B novaOS/tests/abi_registre.py`. Pour les en-têtes C/C++ freestanding sur le Mac du banc, utiliser les compilateurs Apple de `/usr/bin` et invoquer explicitement le Python qui fournit `tomllib`.
