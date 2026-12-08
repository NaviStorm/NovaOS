# Entrées contrôlées / Checked entry points

[FR](README.md) · [EN](README.en.md) · [Assemblage](../../README.md) · [Assembly](../../README.en.md) · [Archives](historique.md)

FR — Partir d’un assemblage neuf dans OS-build, avec les quatre dépôts et les outils locaux. Exécuter le bloc depuis sa racine. Exporter NOVAOS_TMPDIR vers un répertoire privé existant. Les sorties restent hors des 252 chemins. Le lecteur 5I est compilé pour Darwin. La bibliothèque 5U est compilée pour les deux cibles nues et UEFI. Le PE standard 5W est construit sans démarrage. Aucun droit matériel supplémentaire.

EN — Start with a fresh OS-build assembly, four local repositories and cached tools. Run this block from the assembly root with NOVAOS_TMPDIR exported to an existing private directory. Keep outputs outside the 252 imported paths. This builds the Darwin 5I reader, the 5U library for both bare targets and UEFI, and the standard 5W PE. It grants no hardware access and starts no guest.

```sh
set -eu
: "${NOVAOS_TMPDIR:?}"
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
export PYTHONDONTWRITEBYTECODE=1
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER RUSTC
checked() { python3 -B components/novacoreutils.py run -- "$@"; }
make -j8 -C novaOS sources-check
for arch in aarch64 x86_64; do
    make -j8 -C novaOS ARCH="$arch" kernel
done
mkdir -p novaOS/build
checked sh novaOS/boot/diagnostic-5w/construire.sh novaOS/build/04b-5w
export RUSTC="$(rustup which --toolchain stable rustc)"
for target in x86_64-unknown-none aarch64-unknown-none-softfloat x86_64-unknown-uefi; do
    checked rustup run stable cargo build --release --offline --locked --target "$target" \
        --manifest-path novaOS/boot/diagnostic-5u/Cargo.toml --target-dir novaOS/build/04b-5u
done
for target in aarch64-apple-darwin x86_64-apple-darwin; do
    checked rustup run stable rustc --edition 2024 -O --target "$target" \
        novaOS/boot/diagnostic-5i/relire.rs -o "novaOS/build/relire-$target"
done
```

FR — Les noms de sortie 04b conservent les chemins de comparaison. Les scripts 5E de construction et régression vérifient désormais leur propre assemblage avant rustup, comme 5W. Les autres appels directs autorisés passent par `checked`, y compris un éventuel contrôle 5U. Sa recette intégrale conserve l’échec rustfmt connu. Les recettes instrumentées, celles qui relisent un ancien arbre Git, les archives et les profils suspendus restent à leur révision documentée. Le compilateur seul ne valide aucun reçu. Ne pas lancer les commandes de démarrage historiques au titre de cette procédure.

EN — The 04b output names keep comparison paths stable. The 5E build and regression scripts now check their own assembly before rustup, as 5W does. Use `checked` for other approved direct invocations including any separate 5U check. Its full recipe retains the known rustfmt failure. Use the recorded revisions for instrumented runs, Git history consumers, archives and suspended profiles. Raw compilers do not verify receipts. Historical boot commands are outside this procedure.
