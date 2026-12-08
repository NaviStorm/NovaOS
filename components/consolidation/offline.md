# Rejeu hors ligne · Offline replay

[Français](README.md) · [English](README.en.md) · [Prérequis / Requirements](../raccordement/README.md)

## Conservation

Restaurer dans un espace privé distinct, sans réseau, sans dépôt de remplacement ni magasin partagé. Contrôler les empreintes des archives chiffrées, la fermeture des objets et `git fsck --full --strict`. Les sauvegardes de reprise conservent aussi les générations de références, les HEAD détachés, les index, les changements locaux, les modes et les liens utiles. Une clé non exportable reste sur son support. La reprise n’en garantit pas la restitution. Ne jamais publier ces états privés.

La lignée de main seule ne suffit pas au registre. Conserver localement les objets latéraux ci-dessous, y compris les ancêtres nécessaires. Les noms sous `refs/conservation/consolidation/` sont locaux. Les pages sont conservées pour consultation. Les branches latérales et les objets privés ne deviennent pas parents de F. Conserver la source publique [NovaFS MPL](https://github.com/NaviStorm/NovaOS/tree/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS) et les notices.

## Recovery

Restore into an independent private location with networking disabled. Reject replacements, shallow or partial history and alternate object stores. Verify encrypted archive digests, object closure and strict Git integrity. Keep reference generations, detached heads, indexes, local changes, modes and links private. Recovery cannot recreate a non-exportable key that remains on its original device.

Main history alone is insufficient. Retain the following local auxiliary objects and required ancestors under `refs/conservation/consolidation/`. Preserve the Pages revision for reference. Do not attach lateral or private parents to F. Keep the public MPL source above and distribution notices.

[Objets historiques à conserver / Historical objects to retain](history.txt)

| Fournisseur / Provider | Commit | Arbre Git / Git tree |
|---|---|---|
| CUT | `d6f459e64b48bb3dfc6ef068b39308d23c481cfc` | `1c340338a209b999b57e0a418e6df51f58a54504` |
| NovaAuth | `f435bae92ba42df60faebb8021a97232b0546ce2` | `24724e5879030c895b648abd086d4fb8cbd72861` |
| NovaCoreUtils | `543aeb997dc2edca011e4ed5123c615a3c9eeb27` | `b34853650a7708484af38718376ba4cc92973dfc` |
| NovaDrivers | `e362d17a641f6885f64853c5bf73e39f9bcebe25` | `ebb480e87735611de257ebf0da54a7d14d546c84` |
| NovaFS | `f38b6404a2b0a7b14dabf732706744b76b408ebc` | `0abbc21df1c355a1b0fc1c17198bd59eab0a7587` |
| NovaKernel | `f3efc891e01352b49225941d15b74cb28be73910` | `db26e1aa7e8ecabe41cf119a62c73ea2fc7b73da` |
| NovaKeyStore | `435c7db3051354460eed9dd3ee752c371e109763` | `5fe55ffd65ec60af9c00a02c9ca407acb63f53f1` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | `b50fde6dbc3b2ba56b02c0bf73bcccf9ba1f10e1` |
| NovaSDK | `df8e59aafca7ca75aa57413f09644721fd7a99ec` | `4c387c5f54ef47f8c1abaf9bffacda7998599914` |
| NovaShell | `b9e283e801f67ebc536d7ae235f768375cd03da3` | `ae36b0aa131427fbfd558661911c1f63c4b4f397` |

CUT partage le dépôt NovaCoreUtils. Les sous-arbres et empreintes d’import sont définis par les neuf verrous. CUT shares the NovaCoreUtils store. The nine locks specify the imported subtrees and digests.

## Références locales · Local references

Dans un clone de travail neuf, importer depuis la restitution les cinq références nommées dans l’inventaire. Vérifier leurs SHA avant et après. Ne jamais écraser une référence existante. Ne pas publier ces noms. L’objet roadmap conserve les 42 preuves du registre. Les dix autres liens Git du registre utilisent la révision MPL. Contrôler aussi les instantanés natifs, les appels historiques du registre ABI et le témoin 09B. Le contrôle 09C qui attend une erreur appartient à son ancienne révision.

In a fresh working clone, import the five named auxiliary refs from the restored store. Check their hashes on both sides. Never overwrite an existing ref or publish these names. The roadmap object preserves 42 registry evidence links. Ten other Git links use the MPL revision. Also check native snapshots, ABI history and the 09B witness. The 09C failure comparator belongs to its historical revision.

```sh
# RESTORED = magasin local vérifié / verified local store
set -eu
export GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
while read -r sha name rest
do
  case "$name" in
    refs/conservation/consolidation/*)
      test "$(git -C "$RESTORED" rev-parse "$name")" = "$sha"
      if git show-ref --verify --quiet "$name"
      then
        test "$(git rev-parse "$name")" = "$sha"
      else
        git fetch --no-tags --no-recurse-submodules "$RESTORED" "$name"
        git update-ref "$name" "$sha" ""
      fi
      test "$(git rev-parse "$name")" = "$sha"
      ;;
  esac
done < components/consolidation/history.txt
```

## Commandes communes · Shared commands

Partir du checkout isolé de F. Définir `REPOS` vers les neuf magasins indépendants nommés comme les fournisseurs et `WORK` vers un espace neuf sous OS-build. Sélectionner par commande le Python, Git, Make, Rust et Clang du profil vérifié. Réserver au moins 32 Gio libres pendant le site, 30 Gio ailleurs. Pour comparer deux révisions, reprendre le même chemin après conservation des preuves et libération contrôlée de la première sortie.

Start in the isolated F checkout. Set `REPOS` to the parent of the nine independent provider stores and `WORK` to fresh space under OS-build. Select the reviewed Python, Git, Make, Rust and Clang per command. Leave at least 32 GiB free during site verification and 30 GiB otherwise. For comparisons, reuse the same absolute path after preserving evidence and safely releasing the first output.

```sh
set -eu
umask 077
os=$(pwd -P)
: "${REPOS:?}" "${WORK:?}"
mkdir "$WORK/tmp"
export TMPDIR="$WORK/tmp/" NOVAOS_TMPDIR="$WORK/tmp"
export GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
export GIT_OPTIONAL_LOCKS=0 PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
export CARGO_INCREMENTAL=0 RUSTUP_AUTO_INSTALL=0
for h in $(cat components/consolidation/history.txt | cut -d ' ' -f 1)
do
  git cat-file -e "$h^{commit}"
done
assemble() {
  out=$1
  shift
  python3 -B components/novacoreutils.py assemble "$REPOS/NovaCoreUtils" "$out" \
    --novafs-repo "$REPOS/NovaFS" --novasdk-repo "$REPOS/NovaSDK" \
    --novakernel-repo "$REPOS/NovaKernel" --novadrivers-repo "$REPOS/NovaDrivers" \
    --novashell-repo "$REPOS/NovaShell" --novanet-repo "$REPOS/NovaNet" \
    --novaauth-repo "$REPOS/NovaAuth" --novakeystore-repo "$REPOS/NovaKeyStore" "$@"
}
assemble "$WORK/os"
python3 -B "$WORK/os/components/novacoreutils.py" check
python3 -B components/test_novacoreutils.py "$REPOS/NovaCoreUtils" "$WORK" \
  --novafs "$REPOS/NovaFS" --novasdk "$REPOS/NovaSDK" --novakernel "$REPOS/NovaKernel" \
  --novadrivers "$REPOS/NovaDrivers" --novashell "$REPOS/NovaShell" \
  --novanet "$REPOS/NovaNet" --novaauth "$REPOS/NovaAuth" --novakeystore "$REPOS/NovaKeyStore"
python3 -B components/raccordement/novakeystore/prove.py "$REPOS" "$WORK" "$WORK/os"
(
  cd "$WORK/os"
  python3 -B components/check_sdk_registry.py "$os" --catalogue
  python3 -B novaOS/tests/reference_api.py -v
  python3 -B novaOS/tests/catalogue_integral.py -v
  # CHROMIUM = executable path / chemin de l’exécutable
  node novaOS/tests/reference_api_navigateur.mjs
)
# Laboratoire facultatif, sortie distincte / Optional separate laboratory export
assemble "$WORK/cut" --with-cut
python3 -B "$WORK/cut/components/novacoreutils.py" check --with-cut
```

Le reçu est écrit en dernier. Sa somme locale détecte une incohérence accidentelle et ne signe aucune origine. Vérifier les verrous et les objets de confiance avant usage. Les appels directs hors des entrées contrôlées restent hors garantie. Le registre emploie son propre index temporaire. Une sentinelle Make confirme une admission ou un refus avant outil, sans exécuter une suite métier. CUT ne reprend aucun portage suspendu.

The receipt is written last. Its unsigned local digest detects accidental inconsistency. Check trusted locks and objects before use. Raw calls outside checked entry points remain outside this guarantee. The registry uses a temporary private index. A Make sentinel demonstrates admission or rejection before delegation. It runs no product suite. The optional CUT export does not resume a suspended port.
