# Rejeu 09C / Reproducing 09C

[FR](README.md) · [EN](README.en.md) · [Index](index.md)

Depuis la racine de la branche qualifiée, utiliser un historique NovaOS complet incluant `cc4f80099881c580d7c8d3632b55a0ee641fa7be`, neuf dépôts locaux aux objets verrouillés et les [prérequis communs](../../README.md). Le répertoire `repos/NovaKeyStore` peut être une restitution indépendante vérifiée. Le rejeu depuis un clone ordinaire ne démontre pas à lui seul la restauration SSD. Réserver au moins 30 Gio libres après les temporaires. Garder les traces en privé.

Start at the qualified checkout root with complete NovaOS history including the lateral commit above, all nine pinned local providers and the [shared prerequisites](../../README.en.md). Point `repos/NovaKeyStore` at a verified independent recovery for the restoration case. A normal clone alone does not demonstrate SSD recovery. Keep at least 30 GiB free throughout and retain raw traces privately.

```sh
set -eu
umask 077
export GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
export GIT_OPTIONAL_LOCKS=0 PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0
os=$(pwd -P)
repos=${REPOS:-$(cd ../OS-Foundation/repos && pwd -P)}
repos=$(cd "$repos" && pwd -P)
build=$(cd ../OS-build && pwd -P)
work=$(mktemp -d "$build/keystore-09c.XXXXXXXX")
export TMPDIR="$work/" NOVAOS_TMPDIR="$work"
py=$(command -v python3)
export PATH="$(dirname "$py"):/usr/bin:/bin:$PATH"
review="$os/components/raccordement/novakeystore/retrait"
base=86942c20123ca37da584fd06e4e4466c6173f367
git rev-parse HEAD
git cat-file -e cc4f80099881c580d7c8d3632b55a0ee641fa7be^{commit}
shasum -a 256 -c "$review/SHA256SUMS"
git init --template= "$work/base"
git -C "$work/base" fetch --no-tags --no-recurse-submodules "$os" "$base"
git -C "$work/base" checkout --detach "$base"
(cd "$work/base" && shasum -a 256 -c components/raccordement/novakeystore/SHA256SUMS)
assemble() {
  make -C "$1/novaOS" assemble ASSEMBLY="$2" \
    COREUTILS_REPO="$repos/NovaCoreUtils" NOVAFS_REPO="$repos/NovaFS" \
    NOVASDK_REPO="$repos/NovaSDK" NOVAKERNEL_REPO="$repos/NovaKernel" \
    NOVADRIVERS_REPO="$repos/NovaDrivers" NOVASHELL_REPO="$repos/NovaShell" \
    NOVANET_REPO="$repos/NovaNet" NOVAAUTH_REPO="$repos/NovaAuth" \
    NOVAKEYSTORE_REPO="$repos/NovaKeyStore"
}
assemble "$work/base" "$work/reference"
assemble "$os" "$work/candidate"
for a in reference candidate; do
  (cd "$work/$a" && "$py" -B components/check_sdk_registry.py "$os")
done
"$py" -B components/test_novacoreutils.py "$repos/NovaCoreUtils" "$work" \
  --novafs "$repos/NovaFS" --novasdk "$repos/NovaSDK" --novakernel "$repos/NovaKernel" \
  --novadrivers "$repos/NovaDrivers" --novashell "$repos/NovaShell" \
  --novanet "$repos/NovaNet" --novaauth "$repos/NovaAuth" --novakeystore "$repos/NovaKeyStore"
"$py" -B "$review/navigation.py" "$repos" "$work/candidate" > "$work/index.md"
cmp "$work/index.md" "$review/index.md"
"$py" -B "$review/../prove.py" "$repos" "$work" "$work/candidate" > "$work/admission.json"
"$py" -B "$review/verify.py" "$os" "$work/reference" "$work/candidate" "$work/private" > "$work/comparison.json"
```

Le comparateur vérifie les deux sorties directes de `python3 -B novaOS/scripts/catalogue_api_externes.py` dans les assemblages avec index privé. Il exige le code 1, le diagnostic historique et l’identité des traces après substitution du seul préfixe d’assemblage. Il échoue si le diagnostic change. Les commandes groupées ci-dessous sont à lancer séparément dans le même environnement. Chacune doit signaler l’échec avec le code 2. Ne pas masquer ce résultat.

The comparator checks both direct runs of the full catalogue command with private indexes. It requires exit 1 and matching historical diagnostics after replacing only the assembly prefix. Run each combined command separately in the same environment. Both must report failure with exit 2. A successful comparison leaves the full check failed.

```sh
(cd "$work/reference" && "$py" -B components/check_sdk_registry.py "$os" --catalogue)
```

```sh
(cd "$work/candidate" && "$py" -B components/check_sdk_registry.py "$os" --catalogue)
```

Comparer les verdicts et leurs motifs à [admission.json](evidence/admission.json). Les révisions et les reçus changent avec le commit. Les nouveaux documents doivent expliquer entièrement le delta après la mesure. Examiner toute différence de chaîne ou d’entrée avant réemploi. Après conservation des preuves et vérification des lecteurs, retirer uniquement le temporaire de ce rejeu.

Compare verdicts and reasons with the recorded results. Commit IDs and receipts change between revisions. Only the documented review files may explain the final delta. Review tool and input differences before reusing evidence. After preserving evidence and checking dependencies, remove only this run’s temporary directory.
