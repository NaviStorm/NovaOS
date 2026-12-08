# Rejeu et retour arrière / Replay and rollback

[FR](README.md) · [EN](README.en.md) · [Index](index.md)

FR — Partir d’un checkout complet et propre du candidat, avec les objets de 05B, les cinq dépôts locaux et CUT. Prévoir Git, Make, Python 3.12+ avec cryptography pour la vérification indépendante, Apple Clang pour le registre et les mêmes outils Rust stables et caches Cargo que 05A. Garder la réserve de 30 Gio en plus du pic prévu. Les variables de dépôts peuvent désigner d’autres emplacements. Aucun téléchargement implicite. Ne pas lancer ces commandes depuis un arbre contenant des sorties réutilisées.

EN — Start at the clean, full candidate checkout with 05B objects, five local repositories and CUT. Use Git, Make, Python 3.12+ with cryptography for independent verification, Apple Clang for the registry, and the same stable Rust tools and Cargo caches as 05A. Keep 30 GiB free beyond the expected peak. Adjust repository variables to match local placement. No implicit downloads. Use fresh output trees.

```sh
set -eu
os=$(pwd -P)
repos=$(cd ../OS-Foundation/repos && pwd -P)
u="$repos/NovaCoreUtils"
f="$repos/NovaFS"
s="$repos/NovaSDK"
k="$repos/NovaKernel"
d="$repos/NovaDrivers"
mkdir -p ../OS-build/NovaDrivers
w=$(mktemp -d "$os/../OS-build/NovaDrivers/05c.XXXXXXXX")
export TMPDIR="$w/" NOVAOS_TMPDIR="$w" PYTHONDONTWRITEBYTECODE=1
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 RUSTUP_TOOLCHAIN=stable
export GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
unset CARGO_TARGET_DIR RUSTFLAGS CARGO_ENCODED_RUSTFLAGS RUSTC_WRAPPER RUSTC_WORKSPACE_WRAPPER
p=$(command -v python3)
r=components/raccordement/novadrivers
c="$r/retrait"
base=9ac2510853d98149863b2eb6079dd919a4e34ca8
tested=a863a01b669991e73988872da5eaa3acf41ba210
tip=$(git rev-parse HEAD)
shasum -a 256 -c "$c/SHA256SUMS"
assemble() {
  "$p" -B components/novacoreutils.py assemble "$u" "$2" --revision "$1" \
    --novafs-repo "$f" --novasdk-repo "$s" --novakernel-repo "$k" --novadrivers-repo "$d"
}
assemble "$base" "$w/reference"
assemble "$tested" "$w/tested"
assemble "$tip" "$w/final"
"$p" -B "$c/test_record.py"
"$p" -B "$c/products.py" "$d" "$w/reference" "$w/tested" > "$w/comparison"
cmp "$w/comparison" "$c/comparison.json"
"$p" -B "$c/verify_tip.py" "$d" "$w/reference" "$w/final" "$w"
make -j8 -C "$w/final/novaOS" sources-check
(cd "$w/final" && PATH="$(dirname "$p"):/usr/bin:$PATH" "$p" -B components/check_sdk_registry.py "$os")
"$p" -B components/test_novacoreutils.py "$u" "$w" --novafs "$f" --novasdk "$s" --novakernel "$k" --novadrivers "$d"
"$p" -IB "$r/test_assembly.py" "$u" "$f" "$s" "$k" "$d" "$w" > "$w/gates"
cmp "$w/gates" "$c/gates.json"
"$p" -IB "$r/prove_origin.py" --revision "$tested" "$u" "$f" "$s" "$k" "$d" "$w" > "$w/origin"
cmp "$w/origin" "$c/origin.json"
```

FR — Le même assembleur sert les trois révisions. Le contrôle final examine les objets de chaque fournisseur durant l’assemblage, les cinq entrées du reçu, les modes, l’inventaire et les liens affectés. La comparaison porte sur les entrées des produits déjà qualifiés. Pour comparer à nouveau les binaires, reproduire séparément les chemins et profils de [05B](https://github.com/NaviStorm/NovaOS/tree/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers). La fixture d’origine omet les objets dans un dépôt jetable. Le dépôt de travail et les historiques restent intacts. Conserver les preuves puis retirer uniquement les temporaires sans lecteur. Les commandes ci-dessus ne restaurent aucune sauvegarde privée.

EN — The assembler is common to all three revisions. Assembly checks provider objects. The final check covers the five receipt entries, modes, inventory and affected links. The comparison covers previously qualified product inputs. A separate binary replay requires the original 05B build paths and profiles. The origin fixture omits objects in a disposable repository. Working history stays intact. Preserve evidence and dispose only of unused temporary outputs. These commands do not restore private backups.

## Consommateurs / Consumers

FR — Pour construire, suivre la [recette courante](../../README.md). Dans l’arbre assemblé, lancer les outils directs par `python3 -B components/novacoreutils.py run -- commande arguments`. Les scripts [direct](../direct.py) et [acteurs](../actors.py) montrent les chemins et options. Ils restent des recettes de qualification avec leurs propres prérequis. Le catalogue hors UEFI utilise l’identité de laboratoire. Le gestionnaire lit le document du cycle IPC. E2400 lit ethernet_v1. Le noyau importe notamment inventaire, protocoles EDU et NVMe, HID, reprise et lecture bornée. Backend, canal, services, clients de stockage, session et disposition restent mixtes. Les recettes Git anciennes nécessitent leur historique, leurs correctifs et parfois une disposition précise de OS-build. Consulter la révision de campagne indiquée dans la pièce. La référence 05B de l’index sert à la navigation.

EN — Follow the [current build instructions](../../README.en.md). In the assembly, invoke direct tools through `python3 -B components/novacoreutils.py run -- command arguments`. The direct and actor scripts illustrate paths and options under their own qualification prerequisites. The non-UEFI catalogue uses lab identity. Manager tests read the IPC cycle document. E2400 reads ethernet_v1. Kernel imports include inventory, EDU and NVMe protocols, HID, recovery and bounded reads. Backend, channel, services, storage clients, session and layout remain mixed. Historical Git recipes need their original history, patches and sometimes a specific OS-build layout. Follow each campaign’s recorded revision. The index uses 05B for navigation.

## Retour arrière / Rollback

FR — Avant intégration, conserver main et assembler la révision de référence dans un autre espace privé. Pour revenir au raccordement avec copies, utiliser 05B et ses commandes. Pour restaurer indépendamment, vérifier le SSD et les empreintes des fichiers chiffrés selon le registre privé 05A, déchiffrer localement en espace neuf, vérifier le bundle et restaurer sans alternates. Contrôler `git fsck --full --strict`, le commit, l’arbre, les 200 empreintes, les métadonnées et les modes. Comparer `decisions.py`, `verify_vectors.py` et `check_export.py` sur cette restauration aux preuves du lot. Ne jamais écraser le checkout personnel. Après une éventuelle intégration, proposer sur branche de revue les inverses de 05C du plus récent au plus ancien. Vérifier l’arbre 05B restauré, puis recréer l’assemblage et le registre. Pour revenir à 04C, soumettre séparément les inverses des trois commits 05B. Conserver fournisseurs, preuves et historiques. Aucune réécriture.

EN — Before integration, retain main and assemble the reference revision in a separate private location. To use the connected version with copies, use 05B and its commands. For independent recovery, verify the SSD and ciphertext hashes following the private 05A record. Decrypt locally in fresh storage, verify the bundle and restore without alternates. Check full strict Git integrity, commit, tree, 200 digests, metadata and modes. Compare the decisions, vector and export checks on that restore against this evidence. Never overwrite the personal checkout. After any future integration, submit inverse 05C commits in reverse order on a review branch. Verify the restored 05B tree, rebuild the assembly and check the registry. A return to 04C separately requires review of inverses of all three 05B commits. Retain suppliers, evidence and history without rewriting.
