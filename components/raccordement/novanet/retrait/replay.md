# Contrôle de la pointe 07C · Checking the 07C tip

[Français](README.md) · [English](README.en.md) · [Profil et commandes de construction 07B](../replay.md)

Utiliser le profil macOS ARM64 de 07B, les sept dépôts complets et les objets historiques de NovaOS. Vérifier séparément la pointe et la somme de ce manifeste avec la clôture MOE. Travailler dans une session Bash privée, sans variables de surcharge, sans lien, espace ou virgule dans les chemins. Prévoir le pic en plus de 30 Gio libres et respecter le seuil d’entrée de 40 Gio des recettes réseau. Le préfixe de compilation est significatif. Ailleurs, ces commandes contrôlent les entrées mais ne démontrent aucune identité binaire entre préfixes.

Use the 07B macOS ARM64 profile, all seven complete local providers and historical NovaOS objects. Compare the tip and manifest digest independently with the closure record. Use a private Bash session without overrides and real paths without spaces or commas. Allow for peak space above the 30 GiB reserve and the network entry threshold of 40 GiB. Elsewhere these checks compare inputs only. Binary evidence is specific to the recorded build prefix.

Pour reproduire la restitution, identifier le SSD indépendant par son identité enregistrée et son montage, relire les sommes des chiffrés, puis déchiffrer uniquement le bundle de livraison avec la clé locale dans un espace privé neuf. Comparer les deux sommes de [restitution](evidence/restoration.json). Dans un dépôt vide sans alternates, vérifier le bundle, importer sa branche main locale, puis vérifier le commit, les arbres, les objets, les métadonnées et le manifeste. Ne jamais restaurer sur une copie de travail existante.

To repeat recovery, verify the recorded independent volume identity, mount and ciphertext checksums. Decrypt only the delivery bundle with the local key into fresh private storage. Compare both recorded hashes. Verify the bundle in an empty repository without alternates and import its main locally. Check commits, trees, objects, metadata and manifest. Keep the recovered repository separate. Set RESTORED_NET to its canonical path. A replay without SSD access can use another verified local copy for the object test only. Identify that limitation.

```bash
set -euo pipefail
umask 077
OS=$(pwd -P)
P=$(cd .. && pwd -P)
F=$P/OS-Foundation/repos
BUILD=$P/OS-build
J=$OS/components/raccordement/novanet
K=$J/retrait
B=cebbfd50aafe000a883280943764f1b243cb7ea3
N=2ec802c3eac30bafda509eaa32a383b2714567de
V=${RESTORED_NET:?use a verified local NovaNet repository}
PY=$(command -v python3)
export PATH="$(dirname "$PY"):/usr/bin:$PATH"
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
unset NOVAOS_ETH3_CASE NOVAOS_TCP_ENTROPY NOVAOS_ETH3B_DETAIL
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=''
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 PYTHONDONTWRITEBYTECODE=1
export RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0
df -k "$BUILD"
git show -s --format='%H %T %P' HEAD
shasum -a 256 "$K/SHA256SUMS"
shasum -a 256 -c "$K/SHA256SUMS"
test "$(git -C "$V" rev-parse HEAD)" = "$N"
test "$(git -C "$V" rev-parse 'HEAD^{tree}')" = b50fde6dbc3b2ba56b02c0bf73bcccf9ba1f10e1
test ! -e "$V/.git/objects/info/alternates"
git -C "$V" fsck --full --strict
test "$(git -C "$V" rev-list --count HEAD)" = 25
test "$(git -C "$V" cat-file --batch-all-objects --batch-check | wc -l)" -eq 347
(cd "$V" && shasum -a 256 -c migration/SHA256SUMS)
D=$(mktemp -d "$BUILD/net07c.XXXXXXXX")
export TMPDIR="$D/" NOVAOS_TMPDIR="$D"
A="$BUILD/NovaFS/lot02b/assembly"
test ! -e "$A" && test ! -L "$A" || exit 1
mkdir -p "$(dirname "$A")"
six=(--novafs-repo "$F/NovaFS" --novasdk-repo "$F/NovaSDK" --novakernel-repo "$F/NovaKernel"
     --novashell-repo "$F/NovaShell" --novadrivers-repo "$F/NovaDrivers")
deps=(--utils "$F/NovaCoreUtils" --fs "$F/NovaFS" --sdk "$F/NovaSDK" --kernel "$F/NovaKernel"
      --shell "$F/NovaShell" --drivers "$F/NovaDrivers" --scratch "$D")
"$PY" -B components/novacoreutils.py assemble "$F/NovaCoreUtils" "$A" "${six[@]}" \
  --novanet-repo "$F/NovaNet" --revision "$B"
mv "$A" "$D/reference"
make -j8 -C novaOS assemble ASSEMBLY="$A" COREUTILS_REPO="$F/NovaCoreUtils" \
  NOVAFS_REPO="$F/NovaFS" NOVASDK_REPO="$F/NovaSDK" NOVAKERNEL_REPO="$F/NovaKernel" \
  NOVADRIVERS_REPO="$F/NovaDrivers" NOVASHELL_REPO="$F/NovaShell" NOVANET_REPO="$F/NovaNet"
"$PY" -IB "$K/review.py" "$D/reference" "$F"
"$PY" -B components/test_novacoreutils.py "$F/NovaCoreUtils" "$D" \
  --novafs "$F/NovaFS" --novasdk "$F/NovaSDK" --novakernel "$F/NovaKernel" \
  --novadrivers "$F/NovaDrivers" --novashell "$F/NovaShell" --novanet "$F/NovaNet"
"$PY" -IB "$K/admission.py" "${deps[@]}" --net "$F/NovaNet" >"$D/admission.json"
"$PY" -IB "$J/prove_origin.py" "${deps[@]}" --net "$V" --output "$D/blind" >"$D/origin.json"
(cd "$A" && "$PY" -B components/check_sdk_registry.py "$OS")
"$PY" -IB "$J/trace_host.py" "$A" "$F/NovaNet" >"$D/host.json"
cmp "$D/host.json" "$J/evidence/host.json"
"$PY" -IB "$K/verify.py" "$D/reference" "$A" "$F" \
  --origin "$D/origin.json" --blind "$D/blind" --manifest >"$D/tip.json"
cat "$D/tip.json"
```

La référence initiale a été exportée par Make à la pointe 07B. Le rejeu ci-dessus demande cette même révision explicitement à son assembleur inchangé. Le vérificateur exige sa carte et son reçu exacts. Comparer les motifs de refus au [relevé](evidence/admission.json). Les codes non nuls des témoins positifs proviennent des outils sentinelles. Les textes de Git et l’ordre des appels parallèles peuvent varier. Les deux exports de la pointe doivent avoir le même reçu. Comparer les produits réutilisés au [relevé du retrait](evidence/comparison.json). Archiver les résultats et leurs sommes avant de retirer uniquement les temporaires vérifiés sans lecteur.

The initial reference used Make at 07B. Replay selects that same revision explicitly through the unchanged assembler. Verification requires its exact map and receipt. Review refusal reasons against the recorded cases. Positive probes deliberately stop at sentinel tools. Git diagnostics and parallel dispatch order may vary. Both tip exports must have identical receipts. Compare reused products with the removal record. Archive results and hashes before removing only verified unused scratch data.
