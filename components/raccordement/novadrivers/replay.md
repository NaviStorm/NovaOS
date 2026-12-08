# 05B · Contrôle et reproduction / Checks and replay

[Français](README.md) · [English](README.en.md) · [Assemblage courant](../README.md) · [Current assembly](../README.en.md)

## Entrées courantes / Current entries

FR — Partir d’un assemblage neuf. L’entrée Make vérifie les cinq fournisseurs avant la compilation parallèle. Pour Cargo, rustc ou un script direct, passer systématiquement par `run` depuis la racine assemblée. Le contrôle porte sur cet arbre. Utiliser uniquement des commandes approuvées qui consomment cet arbre, des outils locaux de confiance et des sorties séparées. Un appel brut, une commande qui change de sources ou une écriture concurrente échappe à cette garantie.

EN — Start with a new assembly. Make checks all five providers before parallel compilation. Use `run` from the assembled root for direct Cargo, rustc or script invocations. Supply trusted local tools and commands that consume this tree, with separate outputs. Raw invocations, a change of input tree or concurrent writes fall outside the guarantee.

```sh
set -eu
: "${NOVAOS_TMPDIR:?}" "${HISTORY:?absolute path to NovaOS history}"
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 PYTHONDONTWRITEBYTECODE=1
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
p=$(command -v python3)
checked() { "$p" -B components/novacoreutils.py run -- "$@"; }
make -j8 -C novaOS sources-check
PATH="$(dirname "$p"):/usr/bin:$PATH" "$p" -B components/check_sdk_registry.py "$HISTORY"
make -j8 -C novaOS ARCH=aarch64 kernel
make -j8 -C novaOS ARCH=x86_64 kernel
checked sh novaOS/boot/diagnostic-5w/construire.sh novaOS/build/04b-5w
```

FR — Pour le catalogue, le gestionnaire, les modèles et la charge ELF E2400, [direct.py](direct.py) montre les appels vérifiés exacts. La fonction de signature du paquet reste hors de ce contrôle de compilation. Pour les deux acteurs 4D par défaut, [actors.py](actors.py) utilise uniquement les témoins publics du laboratoire dans un répertoire neuf. Ne pas rediriger la génération sur un vecteur ou paquet livré. Les scripts qui comparent un ancien dépôt Git ou instrumentent ses fichiers restent attachés à leur révision. Les contrôles 5E et 5W vérifient la racine avant la chaîne Rust. Les inclusions privées du noyau passent par la construction système.

EN — [direct.py](direct.py) gives the checked commands for both libraries, CPU models and the E2400 ELF payload. It never signs the package. [actors.py](actors.py) uses public laboratory fixtures only for the two default 4D actors. Never generate outputs over a shipped vector or package. Replay scripts that inspect or instrument a historical Git tree at their recorded revision. The 5E and 5W entry points check the root before Rust tools. Private kernel includes go through the system build.

## Rejeu différentiel facultatif / Optional differential replay

FR — Réserver le chemin de comparaison aux deux passes successives. Définir les six dépôts locaux physiques absolus, `BUILD` vers OS-build, `PAIR` et `WORK` vers deux répertoires neufs disjoints sous BUILD, parents existants. La paire enregistrée utilisait `NovaFS/lot02b/assembly` sous BUILD pour conserver le préfixe 05A. Ne jamais écraser un chemin existant. Vérifier la réserve de 30 Gio en plus du pic, prévoir 8 Gio de travail et surveiller l’espace. Un autre préfixe peut faire échouer la comparaison historique stricte. Dans ce cas conserver les différences. Pour une simple revue, vérifier les manifestes et la pointe sans rejouer les compilations.

EN — Use absolute physical paths for all six local repositories. Set BUILD to OS-build and PAIR and WORK to two distinct new siblings or disjoint directories below BUILD with existing parents. The recorded pair used `NovaFS/lot02b/assembly` below BUILD to preserve the 05A prefix. Never overwrite an existing path. Monitor free space and allow 8 GiB for work above the 30 GiB reserve. A different prefix may fail the strict historical comparison. Preserve such differences. A review of the manifests and final tree alone requires no rebuild.

Prévoir macOS Apple Silicon, Python 3.12+, Git, Make, Apple Clang, Rust stable 1.99.1, cibles Darwin ARM64/x86_64, cibles nues et UEFI x86_64, caches hors ligne et objets complets, CUT inclus. / Requires the same tools, targets, caches and Git history including CUT. The witness harness comes from verified Git objects solely for the comparison. Its `--reference` option invokes the integrator's own current check on each side.

```sh
set -eu
umask 077
: "${OS:?}" "${UTILS:?}" "${FS:?}" "${SDK:?}" "${KERNEL:?}" "${DRIVERS:?}"
: "${BUILD:?}" "${PAIR:?}" "${WORK:?}"
cd "$OS"
d="$OS/components/raccordement/novadrivers"
p=$(command -v python3)
base=53b4f40a147224782073e83781da569dac354ca0
tech=e2935deb7b8628983da5f97514979d0285cec0e8
delivery=e362d17a641f6885f64853c5bf73e39f9bcebe25
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_OPTIONAL_LOCKS=0 GIT_ALLOW_PROTOCOL=file
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 PYTHONDONTWRITEBYTECODE=1 RUSTUP_TOOLCHAIN=stable
unset RUSTFLAGS CARGO_ENCODED_RUSTFLAGS CARGO_TARGET_DIR RUSTC RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
unset MAKEFLAGS GNUMAKEFLAGS MAKEFILES
df -k "$BUILD"
test "$(df -k "$BUILD" | tail -1 | awk '{print $4}')" -gt 39845888
case "$PAIR" in "$BUILD"/*) ;; *) exit 1 ;; esac
case "$WORK" in "$BUILD"/*) ;; *) exit 1 ;; esac
mkdir "$WORK" "$PAIR"
export TMPDIR="$WORK/" NOVAOS_TMPDIR="$WORK"
shasum -a 256 -c "$d/SHA256SUMS"
test "$(git -C "$DRIVERS" show "$delivery:migration/SHA256SUMS" | shasum -a 256 | cut -d' ' -f1)" = 0562f52390bd6e8a7fecd6cef4f6d752b68c479ba9e493938ee769370cf5f7ce
git -C "$DRIVERS" show "$delivery:tools/witness.py" > "$WORK/witness.py"
test "$(shasum -a 256 "$WORK/witness.py" | cut -d' ' -f1)" = "$(git -C "$DRIVERS" show "$delivery:migration/SHA256SUMS" | awk '$2=="tools/witness.py" {print $1}')"
set -- "$UTILS" "$FS" "$SDK" "$KERNEL" "$DRIVERS" "$WORK"
"$p" -B components/test_novacoreutils.py "$UTILS" "$WORK" --novafs "$FS" --novasdk "$SDK" --novakernel "$KERNEL" --novadrivers "$DRIVERS"
"$p" -IB "$d/test_assembly.py" "$@"
"$p" -IB "$d/prove_origin.py" --revision "$tech" "$@"
"$p" -IB "$d/inventory.py" "$DRIVERS" > "$WORK/consumers.json"
cmp "$WORK/consumers.json" "$d/consumers.json"
a="$PAIR/assembly"
ref="$WORK/reference"
git init -q --template= "$ref"
git rev-parse --path-format=absolute --git-path objects > "$ref/.git/objects/info/alternates"
mkdir "$ref/components" "$WORK/before"
for f in novacoreutils.py novasdk_source.py novafs_source.py novakernel_source.py novacoreutils.lock.json novasdk.lock.json novafs.lock.json novakernel.lock.json; do
    git show "$base:components/$f" > "$ref/components/$f"
done
pair() {
    for arch in aarch64 x86_64; do make -j8 -C "$a/novaOS" ARCH="$arch" kernel; done
    "$p" -B "$a/components/novacoreutils.py" run -- "$p" -IB "$WORK/witness.py" "$a" "$PAIR/witness" --os "$OS" --reference > "$WORK/$1-witness.log"
    "$p" -B "$a/components/novacoreutils.py" run -- sh novaOS/boot/diagnostic-5w/construire.sh novaOS/build/04b-5w
    "$p" -IB "$d/actors.py" "$a" "$PAIR/witness" "$PAIR/manager" > "$WORK/$1-manager.log"
}
set -- "$UTILS" "$a" --novafs-repo "$FS" --novasdk-repo "$SDK" --novakernel-repo "$KERNEL"
"$p" -B "$ref/components/novacoreutils.py" assemble "$@" --revision "$base"
pair ref
mv "$a" "$PAIR/witness" "$PAIR/manager" "$WORK/before/"
"$p" -B components/novacoreutils.py assemble "$@" --revision "$tech" --novadrivers-repo "$DRIVERS"
pair new
PATH="$(dirname "$p"):/usr/bin:$PATH" "$p" -B "$a/components/check_sdk_registry.py" "$OS"
"$p" -IB "$d/direct.py" "$DRIVERS" "$a" "$PAIR/models" > "$WORK/direct.log"
"$p" -IB "$d/compare.py" "$DRIVERS" "$WORK/before" "$PAIR" "$WORK" > "$WORK/comparison.json"
cmp "$WORK/comparison.json" "$d/comparison.json"
```

## Pointe publiée / Published tip

Sur un autre assemblage **neuf** de la pointe 05B, avant tout produit de compilation, exécuter depuis NovaOS / From the NovaOS checkout, use a separate **fresh** assembly of the 05B tip before compiling.

```sh
shasum -a 256 -c components/raccordement/novadrivers/SHA256SUMS
python3 -IB components/raccordement/novadrivers/verify_tip.py "$ASSEMBLY"
```

Conserver les preuves, vérifier leurs empreintes et l’absence de consommateurs avant de retirer uniquement les temporaires créés pour le rejeu. / Retain and verify evidence, check for dependants and remove only the temporary outputs of this replay.
