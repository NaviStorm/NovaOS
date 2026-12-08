# Rejeu hors ligne · Offline replay

Utiliser le checkout NovaOS du candidat, les neuf dépôts locaux avec les objets verrouillés et l’historique complet NovaOS incluant l’édition latérale `cc4f80099881c580d7c8d3632b55a0ee641fa7be`. Les sources Foundation peuvent être privées. Fournir Python 3.12 ou ultérieur, Git, Make et les prérequis du [guide commun](../README.md). Garder 30 Gio disponibles pendant le rejeu et dimensionner aussi la copie Git locale. Travailler dans un emplacement privé neuf. Les traces brutes et les reçus restent privés.

Use the candidate checkout, nine local repositories with pinned objects, and complete NovaOS history including the lateral edition above. Foundation access may be private. Supply Python 3.12 or later, Git, Make and the [shared prerequisites](../README.en.md). Allow space for the local Git copy and keep 30 GiB free. Use a fresh private directory. Keep raw logs and receipts private.

```sh
set -eu
umask 077
export GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
export GIT_OPTIONAL_LOCKS=0 PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
os=$(pwd -P)
repos=$(cd ../OS-Foundation/repos && pwd -P)
build=$(cd ../OS-build && pwd -P)
work=$(mktemp -d "$build/keystore.XXXXXXXX")
export TMPDIR="$work/" NOVAOS_TMPDIR="$work"
py=$(command -v python3)
export PATH="$(dirname "$py"):/usr/bin:/bin:$PATH"
review="$os/components/raccordement/novakeystore"
base=23a80e9e43ec57871b0205628e01f20d03eb3257
git rev-parse HEAD
shasum -a 256 -c "$review/SHA256SUMS"
git cat-file -e cc4f80099881c580d7c8d3632b55a0ee641fa7be^{commit}
git init --template= "$work/base"
git -C "$work/base" fetch --no-tags --no-recurse-submodules "$os" "$base"
git -C "$work/base" checkout --detach "$base"
assemble() {
  source_root=$1
  destination=$2
  shift 2
  make -C "$source_root/novaOS" assemble ASSEMBLY="$destination" \
    COREUTILS_REPO="$repos/NovaCoreUtils" NOVAFS_REPO="$repos/NovaFS" \
    NOVASDK_REPO="$repos/NovaSDK" NOVAKERNEL_REPO="$repos/NovaKernel" \
    NOVADRIVERS_REPO="$repos/NovaDrivers" NOVASHELL_REPO="$repos/NovaShell" \
    NOVANET_REPO="$repos/NovaNet" NOVAAUTH_REPO="$repos/NovaAuth" "$@"
}
assemble "$work/base" "$work/reference"
assemble "$os" "$work/candidate" NOVAKEYSTORE_REPO="$repos/NovaKeyStore"
"$py" -B components/test_novacoreutils.py "$repos/NovaCoreUtils" "$work" \
  --novafs "$repos/NovaFS" --novasdk "$repos/NovaSDK" --novakernel "$repos/NovaKernel" \
  --novadrivers "$repos/NovaDrivers" --novashell "$repos/NovaShell" \
  --novanet "$repos/NovaNet" --novaauth "$repos/NovaAuth" --novakeystore "$repos/NovaKeyStore"
(cd "$work/candidate" && "$py" -B components/check_sdk_registry.py "$os")
"$py" -B "$review/inventory.py" "$repos" > "$work/readers.json"
cmp "$work/readers.json" "$review/evidence/readers.json"
"$py" -B "$review/prove.py" "$repos" "$work" "$work/candidate" > "$work/admission.json"
"$py" -B "$review/compare.py" "$os" "$work/reference" "$work/candidate" "$work/private" > "$work/comparison.json"
```

Le comparateur exige l’identité du diagnostic historique. Son succès signifie que la comparaison a abouti. La vérification intégrale du catalogue **échoue**. La commande directe `"$py" -B novaOS/scripts/catalogue_api_externes.py` sort avec 1 dans chacun des deux assemblages à index privé. Le contrôle groupé ci-dessous conserve cet échec et sort avec 2. Il exécute auparavant la référence historique, les quinze tests de cycles, le registre et les fiches. Aucun recours à une commande de génération ou de scellement. Examiner tout autre résultat.

The comparator requires the same historical diagnostic. A successful comparison still records **failed full catalogue verification**. The direct command above exits 1 in both private-index assemblies. The combined command below propagates the failure with exit 2 after checking the registry, cards, historical anchor and fifteen cycle tests. No generation or sealing command is used. Investigate any other result.

```sh
(cd "$work/candidate" && "$py" -B components/check_sdk_registry.py "$os" --catalogue)
```

Les fichiers de preuve versionnés identifient le commit mesuré. Comparer les verdicts, la liste des entrées identiques et les limites à la pointe. Les chemins, les durées, la version de Python et la révision du reçu influent sur certaines empreintes. Vérifier les lecteurs, archiver les preuves minimales puis retirer seulement les temporaires de ce rejeu.

Versioned evidence identifies the measured commit. Compare verdicts, unchanged inputs and limitations at the tip. Paths, timings, Python version and receipt revision can affect individual digests. Check dependencies and archive essential evidence before removing only this replay’s temporary files.
