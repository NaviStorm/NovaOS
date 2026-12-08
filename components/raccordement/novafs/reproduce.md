# Reproduction différentielle / Differential reproduction

Utiliser des copies de confiance aux deux révisions indiquées, sans modifier la copie de travail habituelle. Fournir des chemins absolus, un cache Cargo complet et Rust stable 1.99.1 avec les quatre cibles. Le chemin temporaire doit être neuf, sans espace ni virgule, dans OS-build. Conserver 30 Gio disponibles. Aucun téléchargement dans la recette.

Use trusted checkouts of the revisions below and absolute paths. Supply a complete Cargo cache and stable Rust 1.99.1 with both Darwin and both bare targets. Use a fresh private OS-build directory with no spaces or commas. Keep 30 GiB available. The recipe runs offline.

```sh
set -eu
: "${OLD:?historical NovaOS checkout}" "${NEW:?review checkout including these reports}"
: "${UTILS:?NovaCoreUtils Git}" "${FS:?NovaFS Git}" "${BUILD:?existing OS-build parent}"
test "$(git -C "$OLD" rev-parse HEAD)" = 84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76
git -C "$NEW" merge-base --is-ancestor b317cc3fadf768331465f84b6ed5a88c68d6fd43 HEAD
work=$(mktemp -d "$BUILD/novafs-02b.XXXXXXXX")
export TMPDIR="$work/" NOVAOS_TMPDIR="$work" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
build_pair() {
  for arch in aarch64 x86_64
  do
    make -j8 -C "$work/assembly/novaOS" ARCH="$arch" kernel
    NOVAFS_TARGET="$arch-apple-darwin" "$work/assembly/novaFS/lab/run" build --offline --bins
  done
}
make -C "$OLD/novaOS" assemble COREUTILS_REPO="$UTILS" ASSEMBLY="$work/assembly"
build_pair
mv "$work/assembly" "$work/reference"
python3 -B "$NEW/components/test_novacoreutils.py" "$UTILS" "$work" --novafs "$FS"
make -C "$NEW/novaOS" assemble COREUTILS_REPO="$UTILS" NOVAFS_REPO="$FS" ASSEMBLY="$work/assembly"
build_pair
make -j8 -C "$work/assembly/novaOS" abi-check sources-check
tools="$NEW/components/raccordement/novafs"
python3 -B "$tools/interfaces.py" "$work/assembly" "$work/isolated"
python3 -B "$tools/compare.py" "$work/reference" "$work/assembly"
```

[Comparateur](compare.py) · [Interfaces croisées](interfaces.py) · [Résultats](evidence.json)

Le déplacement du seul témoin jetable permet deux constructions au même chemin, avec caches de sortie neufs. Le comparateur refuse les écarts entre ces constructions. Pour comparer aussi au lot 01B, passer `--historical` avec un troisième assemblage construit au chemin historique libre, avec `--with-cut` et les deux noyaux. Cette comparaison supplémentaire dépend du poste. Ne jamais déplacer un dossier existant pour la réaliser. Le registre conserve les empreintes des deux contextes.

Moving only the disposable reference lets both builds use one path and fresh targets. The comparator fails on pair differences. Optional `--historical` takes a third assembly built at the vacant original lot 01B path with `--with-cut` and both kernels. This extra comparison is host-specific. Never displace an existing directory for it. Both sets of digests are recorded.

La validation de conservation est distincte. Restaurer les archives dans un dépôt nu privé neuf selon le registre de garde. Avec les scripts de Foundation à `cf61fb9505aaade42fa63c2dd4849d6f968e25bb`, lancer les commandes ci-dessous. Le contrôle historique complet exige l’accès aux archives privées. Le JSON publié contient les résultats agrégés.

For preservation, restore into a fresh private bare repository using the custody record. Run the following with Foundation scripts at the revision above. Full replay requires the private archives. Published results are aggregate.

```sh
: "${RESTORED:?restored bare NovaOS}" "${FOUNDATION:?full NovaFS checkout}"
git -C "$RESTORED" fsck --full --strict
python3 -B "$FOUNDATION/migration/verify.py" "$RESTORED"
python3 -B "$FOUNDATION/migration/project.py" "$RESTORED" "$work/replay" "$work/history.json"
cmp "$work/history.json" "$FOUNDATION/migration/history.json"
test "$(git -C "$work/replay" rev-parse HEAD)" = f38b6404a2b0a7b14dabf732706744b76b408ebc
```

Conserver les preuves, vérifier leur relecture puis retirer uniquement les temporaires de cette exécution. Keep and verify evidence before retiring this run’s scratch directories.
