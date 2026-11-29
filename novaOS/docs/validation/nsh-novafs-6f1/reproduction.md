# Reproduction de la phase 6F.1 / Reproducing phase 6F.1

[Rapport français](rapport.md) · [English report](report.en.md) · [Archive publique](qualification-6f1.zip) · [Empreintes](artefacts.json)

## Contrelecture sans VM / Offline replay

Depuis la racine du dépôt, exécuter les trois commandes ci-dessous. La première vérifie les fichiers publiés. La seconde interprète les captures de tables, la file QI et les traces de traductions et d’interruptions. La troisième exerce les cas négatifs de l’observateur. Les secteurs des volumes de laboratoire ont été relus à la clôture de chaque VM.

Run these three commands from the checkout root. The first verifies the published files. The second independently decodes table snapshots, the QI ring, DMA and interrupt traces. The third exercises the observer's negative cases. A separate host reader checked the laboratory volume contents after each VM closed.

```sh
(cd novaOS/docs/validation/nsh-novafs-6f1 && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/tests/nsh_6f1/verify.py novaOS/docs/validation/nsh-novafs-6f1/qualification-6f1.zip
python3 -B novaOS/tests/nsh_6f1/test_oracle.py
```

## Rejouer sur le banc / Running the fixtures

Utiliser un worktree dédié sous `OS-worktrees`, le Rust stable du projet, les deux cibles nues, les deux cibles Darwin, Rosetta, LLVM, xorriso et le lecteur hôte NovaFS. Le banc Q35 reprend le modèle PIO QEMU 11.1.3 et OVMF de 5J. Les SHA-256 du modèle, du firmware et du magasin se trouvent dans `manifest.json` de l’archive publique. ArmVirt conserve le montage 6F et ses deux contrôleurs d’isolation. Tous les supports de ces essais sont des fichiers ordinaires appartenant au banc. [Installation du banc 6F](../nsh-novafs-6f/reproduction.md)

Use a dedicated checkout under `OS-worktrees`, the project's stable Rust toolchain, both bare-metal and Darwin targets, Rosetta, LLVM, xorriso and the NovaFS host reader. The Q35 fixture uses the 5J QEMU 11.1.3 PIO model and OVMF. The public archive's `manifest.json` records the model, firmware and variable-store hashes. ArmVirt uses the existing 6F topology and both isolation controllers. All test media are regular files owned by the harness. [6F fixture setup](../nsh-novafs-6f/reproduction.md)

```sh
set -eu
umask 077
trees=$(cd .. && pwd -P)
export NOVAOS_TMPDIR=$(mktemp -d "$trees/tmp/nsh-6f1.XXXXXX")
df -Pk "$NOVAOS_TMPDIR" | awk 'END {exit ($4 < 30*1024*1024)}'
p=novaOS/tests/nsh_6f1
for stage in build host q35 refusals regressions evidence; do
    sh "$p/campaign.sh" "$stage"
done
```

Chaque essai QEMU prend le verrou `.qualification-utilitaires-exclusive.lock`. Si des VM Ubuntu indépendantes et autorisées tournent, le responsable du banc peut renseigner `NOVA6F_EXTERNAL_VM_ROOT` avec leur seul répertoire de disques vérifié. Les contrôles 6F.1 surveillent les processus, la RAM et la réserve disque. Les anciens bancs qui exigent un créneau exclusif doivent attendre sa disponibilité. Une nouvelle campagne attribue une nouvelle époque, une nouvelle identité de volume et ses propres empreintes de résultats.

Every QEMU cell acquires `.qualification-utilitaires-exclusive.lock`. When approved independent Ubuntu guests are running, the operator can set `NOVA6F_EXTERNAL_VM_ROOT` to their verified disk directory. The 6F.1 cells monitor processes, RAM and free space. Schedule older exclusive-only harnesses when the host is available. A new run uses fresh boot epochs and volume identities and produces its own result hashes.

## Console opérateur / Operator console

Après `build`, exécuter cette commande dans un terminal au premier plan, avec le même `NOVAOS_TMPDIR`. Les caractères saisis sont envoyés au clavier USB émulé, avec une disposition américaine. `cat /marque` affiche `persistant`. `cp /marque temoin` puis `cat temoin` vérifient une écriture et sa relecture. `exit` ferme la session. Ctrl+] demande le retrait du clavier. Le volume est jetable. La console n’exporte aucun historique opérateur.

After `build`, run this command in a foreground terminal with the same `NOVAOS_TMPDIR`. Typed characters go through the emulated US-layout USB keyboard. `cat /marque` prints `persistant`. Run `cp /marque temoin` then `cat temoin` to write and read back a file. `exit` closes the session. Ctrl+] requests keyboard withdrawal. The volume is disposable. The console exports no operator history.

```sh
python3 -B novaOS/tests/nsh_6f1/run.py console 4096
```

## Archivage et clôture / Archiving and cleanup

Pour archiver une nouvelle campagne, fournir au dernier argument un nom de dossier frère neuf. Le script vérifie les empreintes des binaires, des images et de chaque membre après relecture de l’archive. Conserver le dossier d’archive durable et le rapport. Vérifier les dépendances et les processus avant de libérer les seuls intermédiaires privés et le worktree publié, conformément à AGENTS.md. Mesurer de nouveau l’espace disponible. [Clôture de la qualification livrée](cloture.json)

For a new campaign choose a fresh sibling directory for the last argument. The script verifies kernel and media hashes and rereads every archived member. Keep the durable archive and report. Check dependencies and processes before releasing private intermediates and the published worktree under AGENTS.md. Measure the final disk space. [Delivered campaign cleanup](cloture.json)

```sh
python3 -B novaOS/tests/nsh_6f1/archive.py "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/public" "$trees/archives-nsh-6f1-reproduction"
(cd "$trees/archives-nsh-6f1-reproduction" && shasum -a 256 -c SHA256SUMS)
```
