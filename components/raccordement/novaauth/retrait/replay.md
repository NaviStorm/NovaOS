# Rejeu de 08C · Replaying 08C

[FR](README.md) · [EN](README.en.md) · [Contexte 08B / 08B context](https://github.com/NaviStorm/NovaOS/blob/fc3eb91de09812b9c208f09d6d700fc64536802f/components/raccordement/novaauth/replay.md)

FR — Depuis la pointe 08C vérifiée, dans Bash, utiliser un Mac de laboratoire isolé, sans secrets opérationnels, avec les objets Git complets et les dépendances hors ligne des [profils 08A](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/migration/replay.md). Le support indépendant et son déchiffrement restent privés. Vérifier son identité et les sommes chiffrées avant restitution. Restaurer le bundle de livraison dans un dépôt vide, sans alternates, remplacement, frontière superficielle ni accès au dépôt original. Vérifier la référence, les objets et le manifeste avant usage. Garder les sorties privées. Ne rien écrire dans les autres arbres.

EN — From the verified 08C tip, use Bash on an isolated lab Mac without operational secrets. Preload full Git objects and offline dependencies for the linked 08A profiles. Keep backup and decryption private. Verify independent media and ciphertext hashes first. Restore the delivery bundle into an empty repository without alternates, replacements, shallow boundaries or access to the original store. Check the ref, objects and manifest before use. Keep outputs private and other trees untouched.

| Variable | FR | EN |
|---|---|---|
| `F`, `Y` | Racine physique des fournisseurs et dépôt Auth restauré | Physical provider root and recovered Auth repository |
| `K`, `B` | Deux emplacements privés neufs, frères sous OS-build, même volume. B reprend le préfixe 08A | Two absent private sibling paths under OS-build, same volume. B uses the 08A prefix |
| `PY`, `GIT_BIN` | Python absolu qualifié et répertoire du Git qualifié | Qualified Python absolute path and Git directory |

FR — Préserver 30 Gio disponibles pendant le rejeu, la casse du banc, le chemin physique et la chaîne qualifiée. Les chemins privés sont vérifiés sur les journaux locaux. Le script compare les objets et l’environnement, sans certifier le préfixe d’une autre machine. Si le préfixe ou les entrées diffèrent, réexaminer les produits concernés. Un seul rédacteur. Déplacer la référence après fermeture des lecteurs pour réutiliser exactement le même chemin. La restauration réalisée pour 08C est consignée dans [la preuve](evidence/restoration.json).

EN — Maintain 30 GiB free, the lab’s case behaviour, physical path and toolchain. Verify private prefixes against local records. The script compares objects and environment and cannot certify another machine’s prefix. Reassess affected products if paths or inputs differ. Use one writer. Move the reference after closing readers to reuse the exact same path. See the linked recovery record.

```bash
set -euo pipefail
umask 077
: "${F:?}" "${Y:?}" "${K:?}" "${B:?}" "${PY:?}" "${GIT_BIN:?}"
unset MAKEFLAGS GNUMAKEFLAGS MAKEFILES GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES CARGO_TARGET_DIR
export PATH="$(dirname "$PY"):$GIT_BIN:/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin"
export GIT_OPTIONAL_LOCKS=0 GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 RUSTUP_AUTO_INSTALL=0 RUSTUP_TOOLCHAIN=stable
R=$(pwd -P)
U="$R/components/raccordement/novaauth"
O="$U/retrait"
X="$B/assembly"
before=fc3eb91de09812b9c208f09d6d700fc64536802f
rev=$(git rev-parse HEAD)
auth=f435bae92ba42df60faebb8021a97232b0546ce2
mkdir "$K" "$B"
export TMPDIR="$K/" NOVAOS_TMPDIR="$K"
shasum -a 256 -c "$O/SHA256SUMS"
test "$(git -C "$Y" rev-parse main)" = "$auth"
test "$(git -C "$Y" rev-parse "$auth^{tree}")" = 24724e5879030c895b648abd086d4fb8cbd72861
test "$(git -C "$Y" rev-parse --is-shallow-repository)" = false
test ! -e "$(git -C "$Y" rev-parse --absolute-git-dir)/objects/info/alternates"
test -z "$(git -C "$Y" for-each-ref refs/replace)"
git -C "$Y" fsck --full --strict --unreachable --no-reflogs
test "$(git -C "$Y" rev-list --count "$auth")" = 36
test "$(git -C "$Y" rev-list --objects "$auth" | wc -l)" -eq 532
git -C "$Y" show "$auth:migration/SHA256SUMS" > "$K/provider.sums"
test "$(shasum -a 256 "$K/provider.sums" | cut -d' ' -f1)" = dc4e8318d59e56f286c8f8d7436e269b6775e9b6554919d27bdd29bd610831cb
while read -r hash path; do
  test "$(git -C "$Y" show "$auth:$path" | shasum -a 256 | cut -d' ' -f1)" = "$hash"
done < "$K/provider.sums"

p=(--utils "$F/NovaCoreUtils" --fs "$F/NovaFS" --sdk "$F/NovaSDK" --kernel "$F/NovaKernel"
   --drivers "$F/NovaDrivers" --shell "$F/NovaShell" --net "$F/NovaNet" --auth "$Y")
a=()
t=()
for name in novafs novasdk novakernel novadrivers novashell novanet novaauth; do
  case "$name" in
    novafs) path="$F/NovaFS" ;;
    novasdk) path="$F/NovaSDK" ;;
    novakernel) path="$F/NovaKernel" ;;
    novadrivers) path="$F/NovaDrivers" ;;
    novashell) path="$F/NovaShell" ;;
    novanet) path="$F/NovaNet" ;;
    novaauth) path="$Y" ;;
  esac
  a+=("--$name-repo" "$path")
  t+=("--$name" "$path")
done
assemble() {
  "$PY" -B components/novacoreutils.py assemble "$F/NovaCoreUtils" "$X" --revision "$1" "${a[@]}"
}
assemble "$before"
test ! -e "$K/before"
# Après vérification des lecteurs / after checking readers
mv "$X" "$K/before"
assemble "$rev"
"$PY" -B "$U/prove_origin.py" --revision "$rev" --scratch "$K" --output "$K/missing" "${p[@]}" > "$K/omission.json"
"$PY" -IB "$O/review.py" "$R" "$K/before" "$Y" "$F/NovaDrivers" "$K/review"
for name in decisions.json readers.json navigation.json index.md; do
  cmp "$O/$name" "$K/review/$name"
done
"$PY" -B components/test_novacoreutils.py "$F/NovaCoreUtils" "$K" "${t[@]}"
"$PY" -B "$O/admission.py" --repo "$R" --scratch "$K" "${p[@]}" > "$K/admission.json"
(cd "$X" && "$PY" -B components/check_sdk_registry.py "$R")
"$PY" -IB "$O/verify.py" --repo "$R" --provider "$Y" --before "$K/before" --current "$X" \
  --omitted "$K/missing" --omission "$K/omission.json" --revision "$rev" --final > "$K/verified.json"
test "$(git rev-parse HEAD)" = "$rev"
```

FR — Lire les diagnostics et comparer les verdicts à [ceux du retrait](evidence/admission.json). `admission.py` observe la suite 08B intacte et consigne les motifs reconnus. Une sentinelle atteste l’arrivée à la commande. Le contrôle final relit les objets des manifestes, les reçus, les huit verrous, la portée des différences et les relevés par produit. Les preuves exactes de pointe restent extérieures au commit qu’elles désignent. Archiver uniquement les preuves utiles puis retirer les temporaires privés après contrôle des dépendances et de la reprise.

EN — Inspect diagnostics and compare outcomes with the linked removal run. `admission.py` observes the unchanged 08B suite and records matched reasons. A sentinel confirms dispatch only. The final check reads manifest objects, receipts, eight locks, change scope and per-product records. Exact tip evidence is external to the commit it identifies. Archive only necessary evidence, then remove private intermediates after checking readers and recovery.
