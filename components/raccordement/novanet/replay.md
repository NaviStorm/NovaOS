# Rejeu 07B · Replaying 07B

[Français](README.md) · [English](README.en.md) · [Assemblage](../README.md)

**Conditions.** Utiliser les objets locaux complets, un espace privé à rédacteur unique, un répertoire physique sans lien, espace ou virgule, et des sorties neuves dans OS-build. Conserver 30 Gio libres en plus du pic prévu. Les recettes réseau exigent 40 Gio à l’entrée. Le dossier historiquement appelé `NovaFS/lot02b/assembly` fixe le préfixe de compilation des comparaisons. Ne jamais le réutiliser s’il est occupé. Sur un autre chemin, établir deux nouvelles références successives au même chemin et expliquer chaque écart avant de revendiquer l’identité. Ne déplacer aucun travail personnel.

**Conditions.** Use full local Git objects, a private single-writer directory, canonical paths without spaces, commas or links, and fresh OS-build outputs. Reserve 30 GiB beyond expected peak use. Network recipes check 40 GiB at entry. The historical build prefix is significant. Stop if occupied. A different prefix requires two successive builds there and a review of every difference. Do not move personal work.

Profil vérifié / checked environment — macOS ARM64, Python 3.15, GNU Make 3.81, Apple Git 2.54.0, Apple Clang 21.0.0, Rust/Cargo stable 1.99.1, caches Cargo verrouillés, cibles Rust bare metal et Darwin des deux ISA déjà installées. The comparison also reads pkg-config, libslirp 4.9.8 and the Foundation Shell cache record. Keep Apple tools first after Python. No implicit installation. Use a fresh shell without Cargo/Rust flag, wrapper, linker or profile overrides. Never print credentials.

## Pointe et refus · Tip and rejection tests

Bash depuis le dépôt NovaOS au candidat publié. Vérifier indépendamment le SHA de la pointe et celui du manifeste communiqués à la clôture. Les commandes ci-dessous partagent les mêmes variables. Les deux sorties de test JSON et les diagnostics du registre restent hors des dépôts. Les contrôles de provenance n’exigent aucun démarrage invité.

Run Bash at the published NovaOS tip. Independently check the tip and manifest digests from the closure message. Keep the same variables throughout. Output stays outside the repositories. No guest boot is involved.

```bash
set -euo pipefail
umask 077
OS=$(pwd -P)
P=$(cd .. && pwd -P)
BUILD=$P/OS-build
F=$P/OS-Foundation/repos
J=$OS/components/raccordement/novanet
BASE=18148241348f8cff5bb464efe467b39a5eb64349
BUILT=56cc1a5f4c15550b52aa7d042703c7827fd6c498
PY=$(command -v python3)
export PATH="$(dirname "$PY"):/usr/bin:$PATH"
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=''
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 PYTHONDONTWRITEBYTECODE=1
export RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
unset NOVAOS_ETH3_CASE NOVAOS_TCP_ENTROPY NOVAOS_ETH3B_DETAIL
df -k "$BUILD"
git show -s --format='%H %T %P' HEAD
shasum -a 256 "$J/SHA256SUMS"
shasum -a 256 -c "$J/SHA256SUMS"
D=$(mktemp -d "$BUILD/net07b.XXXXXXXX")
export TMPDIR="$D/" NOVAOS_TMPDIR="$D"
six=(--novafs-repo "$F/NovaFS" --novasdk-repo "$F/NovaSDK" --novakernel-repo "$F/NovaKernel"
     --novashell-repo "$F/NovaShell" --novadrivers-repo "$F/NovaDrivers")
deps=(--utils "$F/NovaCoreUtils" --fs "$F/NovaFS" --sdk "$F/NovaSDK" --kernel "$F/NovaKernel"
      --shell "$F/NovaShell" --drivers "$F/NovaDrivers" --net "$F/NovaNet" --scratch "$D")
"$PY" -B components/test_novacoreutils.py "$F/NovaCoreUtils" "$D" \
  --novafs "$F/NovaFS" --novasdk "$F/NovaSDK" --novakernel "$F/NovaKernel" \
  --novadrivers "$F/NovaDrivers" --novashell "$F/NovaShell" --novanet "$F/NovaNet"
"$PY" -IB "$J/test_assembly.py" "${deps[@]}" >"$D/admission.json"
cmp "$D/admission.json" "$J/evidence/admission.json"
"$PY" -IB "$J/prove_origin.py" "${deps[@]}" --output "$D/final" >"$D/origin.json"
(cd "$D/final" && "$PY" -B components/check_sdk_registry.py "$OS")
"$PY" -IB "$J/trace_host.py" "$D/final" "$F/NovaNet" >"$D/host.json"
cmp "$D/host.json" "$J/evidence/host.json"
```

Le témoin sans objets contient le commit et les arbres de la pointe, sans les 71 blobs, parent complet, dépôt distant ou magasin alternatif. Le registre exige séparément le dépôt historique complet. Le test négatif consulte un témoin positif à la base immuable. Il altère uniquement ses magasins jetables. Une sentinelle positive s’arrête volontairement au premier outil. Un refus valide exige le diagnostic prévu et zéro appel à ces outils.

The fixture keeps the tip and trees but omits the 71 blobs, full ancestry, remotes and alternate stores. The registry separately requires full integrator history. Negative tests read one historical control at the fixed base and mutate disposable stores only. Positive sentinels deliberately stop at tool entry. A rejection requires the expected diagnostic and no tool invocation.

## Comparaison complète sur demande · Full comparison when needed

La campagne 07B a exporté la base avant le changement de branche et l’a rangée après contrôle. Pour la reproduire sans toucher au checkout personnel, fournir dans `OLD` une copie isolée existante de NovaOS à la base exacte. Utiliser des objets locaux. La commande directe avec `--revision` sélectionne le même assembleur que Make au commit technique. Les modifications postérieures concernent uniquement les preuves et les guides. Les commandes ne réexécutent aucun test réseau invité ou hôte.

For replay, set `OLD` to an isolated local NovaOS checkout at the exact base with the six-provider assembler. This substitutes for exporting the base before switching branches. The direct revision argument selects the same committed assembler used by Make. The following builds and checks do not run the network guest or host suites.

```bash
test "$(git -C "$OLD" rev-parse HEAD)" = "$BASE"
A="$BUILD/NovaFS/lot02b/assembly"
test ! -e "$A" && test ! -L "$A" || exit 1
mkdir -p "$(dirname "$A")"
"$PY" -B "$OLD/components/novacoreutils.py" assemble "$F/NovaCoreUtils" "$D/base" "${six[@]}"
"$PY" -B components/novacoreutils.py assemble "$F/NovaCoreUtils" "$A" "${six[@]}" \
  --novanet-repo "$F/NovaNet" --revision "$BUILT"
make -j8 -C "$A/novaOS" net-profile NET_PROFILE=arm ARCH=aarch64
make -j8 -C "$A/novaOS" net-profile NET_PROFILE=q35 ARCH=x86_64
make -j8 -C "$A/novaOS" net-profile NET_PROFILE=pci ARCH=x86_64
"$PY" -B "$A/components/raccordement/novashell/readers.py" "$A" >"$D/readers.json"
make -j8 -C "$A/novaOS" kernel ARCH=aarch64
make -j8 -C "$A/novaOS" kernel ARCH=x86_64
compare=("$D/base" "$A" "$F/NovaNet" "$F/NovaShell" "$D/readers.json")
"$PY" -IB "$J/compare.py" "${compare[@]}" >"$D/comparison.json"
cmp "$D/comparison.json" "$J/evidence/comparison.json"
"$PY" -IB "$J/inventory.py" "$D/base" "$F/NovaNet" "$D/comparison.json" >"$D/consumers.json"
cmp "$D/consumers.json" "$J/evidence/consumers.json"
"$PY" -IB "$J/verify_tip.py" "${compare[@]}" "$D/final" "$D/origin.json" >"$D/tip.json"
df -k "$BUILD"
```

Le comparateur exige les produits historiques au préfixe qualifié. Il exclut les sorties `novaOS/build` et `novaOS/target` de la liste des entrées et vérifie séparément le reçu. Les empreintes locales ne sont pas signées. Conserver le relevé final en dehors du commit dont il donne le SHA. Après vérification des preuves et des consommateurs, retirer uniquement les temporaires de ce rejeu.

The comparator requires historical product hashes at the qualified prefix. It excludes the two build output trees from the input list and checks the receipt separately. Digests provide local integrity only. Keep the final tip record outside the commit it identifies. Check evidence and consumers before removing only replay temporaries.

Pour une campagne hôte distincte, l’entrée dans l’assemblage est `make -j8 -C novaOS net-host ARCH=aarch64` ou `ARCH=x86_64` sous Rosetta. Elle contrôle le corpus et lance sept suites Rust. Elle ne lance ni interopérabilité, ni benchmark, ni VM. Les résultats d’exécution réutilisés viennent du [rejeu privé 07A](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/migration/replay.md).

For a separate Darwin run the optional host target above checks the corpus and runs seven Rust suites. Interoperability, benchmarks and VM runs are outside that target. The execution evidence used here comes from the linked private 07A revision.
