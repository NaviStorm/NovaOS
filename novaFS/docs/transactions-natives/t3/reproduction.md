# Reproduire la qualification · Reproducing the qualification

**Relecture hors VM.** Depuis le worktree, vérifier l’empreinte de l’archive publique, puis lancer le vérificateur. La relecture complète utilise le lecteur P9 indépendant. Le lancer sans `--reader` vérifie le manifeste, les empreintes, les observations invitées, les mesures et les traces, sans reconstruire les contenus par le lecteur. Le chemin désigné par `NOVAOS_TMPDIR` appartient exclusivement au lot.

**Offline replay.** From the worktree, verify the public archive checksum. The full verifier reopens each disk image through a separate P9 reader. Omitting `--reader` verifies the archive, hardware observations and benchmark records without reopening the filesystem. Use an empty, privately owned scratch directory dedicated to this campaign.

```sh
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
export NOVAOS_TMPDIR="$(dirname "$root")/tmp/novafs-t3-reproduction"
mkdir -m 700 "$NOVAOS_TMPDIR"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
e=novaFS/docs/transactions-natives/t3/evidence
(cd "$e" && shasum -a 256 -c SHA256SUMS)
NOVAFS_TARGET=aarch64-apple-darwin CARGO_TARGET_DIR="$NOVAOS_TMPDIR/outils-hotes" \
    sh novaFS/lab/run build --offline --bin novafs
reader="$NOVAOS_TMPDIR/outils-hotes/aarch64-apple-darwin/release/novafs"
python3 -B novaOS/tests/novafs_t3/proofs.py verify "$e/qualification-t3.zip" --reader "$reader"
python3 -B novaOS/tests/novafs_t3/proofs.py saturation "$e/enospc-armvirt-preliminaire.zip" --reader "$reader"
```

**Campagne complète.** Utiliser un Mac Apple Silicon avec Rosetta, les deux cibles Darwin, les deux cibles Rust nues, Clang/LLVM, les dépendances Cargo en cache et le banc de démarrage 6F.1 disponible. Pour Q35, le banc utilise notamment le firmware du laboratoire 5J. Vérifier les prérequis de [6F](../../../../novaOS/docs/validation/nsh-novafs-6f/reproduction.md) et de [6F.1](../../../../novaOS/docs/validation/nsh-novafs-6f1/). Un worktree placé à côté du répertoire partagé `tmp` et les artefacts historiques du banc sont nécessaires pour relancer les invités. Chaque volume de données est créé dans un fichier ordinaire. Les images de démarrage et les cibles Cargo sont privées. Chaque essai invité et la série de mesures exclusives prennent le verrou commun.

**Full campaign.** Use an Apple Silicon Mac with Rosetta, both Darwin and freestanding Rust targets, Clang/LLVM, cached Cargo dependencies and the documented 6F.1 lab. The Q35 fixture uses the historical 5J firmware. Place the worktree next to the laboratory’s shared `tmp` directory. Each guest uses a fresh regular file. No physical disk or USB medium participates. The common lock is acquired for every guest and again for exclusive measurements.

```sh
sh novaOS/tests/novafs_t3/host.sh
for mode in baseline nominal prepare-death publication-death historical; do
    sh novaOS/tests/novafs_t3/campaign.sh "$mode"
done
python3 -B novaOS/tests/novafs_t3/exclusive.py
python3 -B novaOS/tests/novafs_t3/proofs.py pack "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/replay.zip"
python3 -B novaOS/tests/novafs_t3/proofs.py verify "$NOVAOS_TMPDIR/replay.zip" --reader "$reader"
python3 -B novaOS/tests/novafs_t3/measurements.py "$NOVAOS_TMPDIR/replay.zip"
```

Les 23 démarrages comprennent deux contrôles des profils 6F ArmVirt et 6F.1 Q35 compilés sans T3, deux témoins file-v2 sur service T3, quatre nominaux, quatre décès durant PREPARE, quatre décès durant COMMIT, quatre saturations et trois retraits indépendants. Le profil publication utilise un handle préouvert en écriture sur le seul fichier témoin ; les ouvertures par chemin en écriture sont refusées. Le profil préparation observe la première lecture réelle du service bloc. Le témoin brut de Q35 contient les IRQ, WAIT et changements d’entrée traduite. Le témoin ArmVirt conserve les opérations du domaine bloc. Les fichiers de preuve incluent la sortie série et l'image NovaFS de fin de chaque essai. Les époques, résultats d’ordonnancement, durées et empreintes des nouvelles images peuvent varier lors d'une reproduction.

The 23 boots cover two control boots of the existing 6F and 6F.1 profiles compiled without T3, two unextended file-v2 workloads against the T3 service, four nominal cells, four exits during prepare, four exits during commit, four disk-full cells and three independent lease withdrawals. The publication fixture gives the peer a single pre-opened write-only handle. Both the witness path and an unrelated path reject a writable open. The preparation fixture observes an actual block read. Q35 records IRQs, WAIT completions and translations. ArmVirt records block-domain operations. Evidence retains the serial output and final NovaFS image for each case. Boot epochs, schedules, timings and hashes of freshly generated images may vary.

## Conservation des exécutables · Retaining exact binaries

Le constructeur d’archive privée rapproche chaque ELF et support amorçable des empreintes observées par les invités, retrouve les acteurs effectivement incorporés dans les noyaux et relit chaque membre de l’archive par SHA-256. Fournir une destination neuve hors du répertoire temporaire. Les exécutables hôtes restent dans cette archive locale.

The private archive builder matches ELF files and boot media against guest observations, locates the exact actors embedded in each kernel and rereads every archive member by SHA-256. Supply a new directory outside scratch. Host test executables remain in the private archive.

```sh
private_archive="$(dirname "$root")/archives-novafs-t3-reproduction"
python3 -B novaOS/tests/novafs_t3/archive.py "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/replay.zip" "$private_archive"
(cd "$private_archive" && shasum -a 256 -c SHA256SUMS)
```
