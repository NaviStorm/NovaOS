# Rejeu hors ligne · Offline replay

[FR](README.md) · [EN](README.en.md) · [Construction courante / current build](../README.md)

## Conditions / Conditions

FR — Utiliser un Mac de laboratoire à rédacteur unique, un environnement sans secrets opérationnels et des dépôts vérifiés. Garder les sorties privées. Précharger les objets, cibles et caches de la [recette 08A](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/migration/replay.md). Reprendre ses variables de chaîne et son chemin physique exact pour comparer aux empreintes publiées. Un autre préfixe exige une nouvelle référence locale et une revue de l’applicabilité. Ne jamais écraser un assemblage existant. Prévoir plus de 40 Gio libres au départ pour ce banc et surveiller la réserve de 30 Gio. Les essais négatifs attendent un système de fichiers de même comportement de casse que le laboratoire. Utiliser Bash depuis la pointe 08B, avec une copie historique dédiée de NovaOS à la base pour la recette ancienne. Seul le banc de référence lit les outils du checkout NovaAuth qualifié. Ne pas utiliser de données réelles.

EN — Use a single-writer offline lab Mac, verified repositories and no operational secrets. Keep outputs private. Preload the objects, targets and caches of the linked 08A recipe. Match its tool selection and physical prefix for comparison to published hashes. A different prefix requires a fresh local baseline and applicability review. Never overwrite an existing assembly. Start this harness with over 40 GiB free and maintain the 30 GiB reserve. Match lab filesystem case behaviour for negative tests. Run Bash from the 08B tip. Supply a separate historical NovaOS base checkout for the old recipe. Only the historical harness needs the verified NovaAuth tool checkout. Use synthetic data only.

| Variable | FR | EN |
|---|---|---|
| `OS_BASE` | NovaOS historique complet | Full historical NovaOS base |
| `REPOS` | Racine des huit dépôts locaux | Local parent of all eight providers |
| `B`, `J` | Deux chemins physiques neufs sous OS-build, même volume. B reprend le préfixe 08A | Two absent physical paths under OS-build on one volume. B uses the 08A prefix |
| `PY`, `GIT_BIN`, `RUST_BIN` | Python absolu, répertoires Git et rustup | Absolute Python path, Git and rustup directories |

## Contrôles de pointe / Tip checks

```bash
set -euo pipefail
umask 077
: "${OS_BASE:?}" "${REPOS:?}" "${B:?}" "${J:?}" "${PY:?}" "${GIT_BIN:?}" "${RUST_BIN:?}"
R=$(pwd -P)
U="$R/components/raccordement/novaauth"
A="$REPOS/NovaAuth"
base=af302a9b0b63df88b9b808914c21ad4ffd4691de
tech=63c9a97284bc7325486a21bc8746229080efbd49
tip=$(git rev-parse HEAD)
export PATH="$(dirname "$PY"):$GIT_BIN:/usr/bin:/bin:/usr/sbin:/sbin:$RUST_BIN:/opt/homebrew/bin"
export GIT_OPTIONAL_LOCKS=0 GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 RUSTUP_AUTO_INSTALL=0 RUSTUP_TOOLCHAIN=stable PYTHONDONTWRITEBYTECODE=1
unset MAKEFLAGS GNUMAKEFLAGS MAKEFILES GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES CARGO_TARGET_DIR
test "$(git -C "$OS_BASE" rev-parse HEAD)" = "$base"
test "$(git -C "$A" rev-parse HEAD)" = f435bae92ba42df60faebb8021a97232b0546ce2
test -z "$(git -C "$A" status --porcelain)"
shasum -a 256 -c "$U/SHA256SUMS"
"$PY" -IB "$U/verify.py" "$A"
(cd "$A" && shasum -a 256 -c migration/SHA256SUMS)
mkdir "$J" "$B"
X="$B/assembly"
export TMPDIR="$J/" NOVAOS_TMPDIR="$J"
p=(--utils "$REPOS/NovaCoreUtils" --fs "$REPOS/NovaFS" --sdk "$REPOS/NovaSDK"
   --kernel "$REPOS/NovaKernel" --drivers "$REPOS/NovaDrivers" --shell "$REPOS/NovaShell"
   --net "$REPOS/NovaNet" --auth "$A")
"$PY" -B components/test_novacoreutils.py "$REPOS/NovaCoreUtils" "$J" \
  --novafs "$REPOS/NovaFS" --novasdk "$REPOS/NovaSDK" --novakernel "$REPOS/NovaKernel" \
  --novadrivers "$REPOS/NovaDrivers" --novashell "$REPOS/NovaShell" --novanet "$REPOS/NovaNet" --novaauth "$A"
"$PY" -B "$U/test_assembly.py" "${p[@]}" --scratch "$J" > "$J/gates.json"
"$PY" -B "$U/prove_origin.py" "${p[@]}" --scratch "$J" --output "$J/final" > "$J/omission.json"
(cd "$J/final" && "$PY" -B components/check_sdk_registry.py "$R")
```

FR — La fixture privée retire les objets historiques de son propre magasin neuf dès sa construction. Le registre s’exécute ensuite avec l’historique complet et un index isolé. Comparer les verdicts, la révision et les objets omis. Les durées, chemins temporaires et premiers diagnostics peuvent varier. Le reçu privé inclut des métadonnées Git. Ne pas le publier.

EN — The private fixture builds its own store without historical blobs. The registry then uses full history and an isolated index. Compare outcomes, revision and omitted objects. Timings, temporary paths and first diagnostics may vary. The private receipt includes Git metadata. Do not publish it.

## Comparaison à chemin constant / Same-path comparison

FR — Rejeu facultatif pour une nouvelle comparaison. Les journaux, fichiers de dépendances et produits doivent rester disponibles jusqu’au contrôle. Déplacer la référence seulement après arrêt de tous ses lecteurs. Les compilations neuves ciblent la recette Make, les trois racines Cargo et les inclusions mixtes UEFI/pkg01. Les autres profils sont reliés aux [mesures 08A](https://github.com/NovaOS-Foundation/NovaAuth/blob/f435bae92ba42df60faebb8021a97232b0546ce2/migration/evidence/pairs.json) par empreinte de relevé, chemin et commande. Aucun redémarrage nécessaire.

EN — Optional replay for a new comparison. Retain private logs, dependency files and products through verification. Move the reference only after all readers stop. New builds target the Make recipe, the three Cargo roots and mixed UEFI/pkg01 inputs. Remaining profiles link to the 08A records above by record digest, path and command. No reboot required.

```bash
"$PY" -B "$OS_BASE/components/novacoreutils.py" assemble "$REPOS/NovaCoreUtils" "$X" \
  --revision "$base" --novafs-repo "$REPOS/NovaFS" --novasdk-repo "$REPOS/NovaSDK" \
  --novakernel-repo "$REPOS/NovaKernel" --novadrivers-repo "$REPOS/NovaDrivers" \
  --novashell-repo "$REPOS/NovaShell" --novanet-repo "$REPOS/NovaNet"
for arch in aarch64 x86_64
do
  "$PY" -IB "$A/tools/probe.py" reference "$X" "$OS_BASE" kernel "$arch" > "$J/base-kernel-$arch.log" 2>&1
done
# Après vérification des lecteurs / after checking readers
test ! -e "$J/reference"
mv "$X" "$J/reference"
"$PY" -B "$U/prove_origin.py" "${p[@]}" --revision "$tech" --scratch "$J" --output "$X" > "$J/technical.json"
for arch in aarch64 x86_64
do
  for group in kernel firmware
  do
    (cd "$X" && "$PY" -B components/novacoreutils.py run -- "$PY" -IB "$U/rebuild.py" "$X" "$group" "$arch") \
      > "$J/candidate-$group-$arch.log" 2>&1
  done
  "$PY" -IB "$U/native.py" "$X" "$arch" > "$J/candidate-native-$arch.log" 2>&1
done
"$PY" -IB "$U/compare.py" "$J/reference" "$X" "$A" --revision "$tech" --logs "$J" > "$J/comparison.json"
cmp "$J/comparison.json" "$U/evidence/comparison.json"
"$PY" -IB "$U/inventory.py" "$J/reference" "$X" > "$J/inventory.json"
cmp "$J/inventory.json" "$U/evidence/inventory.json"
"$PY" -IB "$U/compare.py" "$J/reference" "$J/final" "$A" --revision "$tip" \
  --technical "$U/evidence/comparison.json" > "$J/tip.json"
```

## Commandes directes / Direct calls

FR — Pour une recette actuelle depuis un assemblage vérifié, passer la commande complète après `run --`. Exemple de compilation seule du service. Conserver les options de chaque profil et contrôler les entrées privées avant toute autre exécution. Les appels directs qui omettent ce contrôle et les recettes Git historiques demandent un examen distinct. Vérifier archives, empreintes, processus, liens et consommateurs avant de retirer uniquement les temporaires créés pour ce rejeu.

EN — In a verified assembly, pass the entire current command after `run --`. The example only compiles the service library. Preserve each profile’s flags and review private inputs before further execution. Bare invocations and historical Git recipes require separate review. Check archives, digests, processes, links and consumers before removing only this replay’s temporary data.

```bash
cd "$J/final"
"$PY" -B components/novacoreutils.py run -- cargo build --locked --offline --lib \
  --manifest-path novaOS/user/novaauth/service/Cargo.toml --target-dir "$J/service-target"
```
