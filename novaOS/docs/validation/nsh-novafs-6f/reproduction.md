# Reproduire les essais 6F / Reproducing the 6F tests

Base Git `bcc84c7ea1916a2e56d7a6428666500e7f458b2b`. Use a dedicated checkout under `OS-worktrees`. All disk images below are regular files. / Utiliser un worktree dédié sous `OS-worktrees`. Toutes les images ci-dessous sont des fichiers ordinaires.

## Banc / Test bench

Le Mac de référence exécute les tests hôtes sur Darwin ARM64 et sous Rosetta x86_64. Les cibles noyau sont `aarch64-unknown-none-softfloat` et `x86_64-unknown-none`. Utiliser les outils Rust stable, LLVM, xorriso, les firmwares et les exécutables QEMU du banc. Le profil Q35 xHCI vérifie les empreintes du modèle PIO et d’OVMF de 5J. L’autorité qui accorde le bail 6F est le processus qui possède la VM. [Banc 6D](../clavier-6d/reproduction.md) · [Profils 6E](../nsh-6e/reproduction.md)

The reference Mac runs host tests on native ARM64 Darwin and x86_64 under Rosetta. Build both bare-metal targets above with the project’s stable Rust toolchain, LLVM, xorriso and the qualified QEMU firmware/models. The Q35 xHCI profile verifies the 5J PIO model and OVMF hashes. The private process owning the VM grants the data lease.

Depuis la racine du worktree, réserver au moins 30 Gio libres, créer un répertoire privé vide et y construire l’outil hôte. / From the checkout root, retain at least 30 GiB free, create an empty private workspace and build the host verification tool there.

```sh
set -eu
worktrees=$(cd .. && pwd -P)
export NOVAOS_TMPDIR=$(mktemp -d "$worktrees/tmp/nsh-6f.XXXXXX")
chmod 700 "$NOVAOS_TMPDIR"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
export CARGO_TARGET_DIR="$NOVAOS_TMPDIR/cargo" NOVA_RELAIS_TARGET_DIR="$NOVAOS_TMPDIR/relais"
export RUSTC=$(rustup which --toolchain stable rustc)
df -Pk "$NOVAOS_TMPDIR" | awk 'END {exit ($4 < 30*1024*1024)}'
NOVAFS_TARGET=aarch64-apple-darwin CARGO_TARGET_DIR="$NOVAOS_TMPDIR/outils-hotes" sh novaFS/lab/run build --offline --bin novafs
sh novaOS/tests/nsh_6f/build.sh
sh novaOS/tests/nsh_6f/host.sh examples
sh novaOS/tests/nsh_6f/host.sh fs
sh novaOS/tests/nsh_6e/campagne.sh host > "$NOVAOS_TMPDIR/host-6e.log" 2>&1
python3 -B novaOS/tests/nsh_6f/test_contract.py -v > "$NOVAOS_TMPDIR/host-observer.log" 2>&1
```

## Coexistence autorisée / Approved coexistence

Pour des contrôles fonctionnels sur le même Mac que des VM Ubuntu indépendantes, affecter à `NOVA6F_EXTERNAL_VM_ROOT` le chemin du répertoire privé du projet indépendant explicitement autorisé. Chaque cellule identifie les processus, vérifie les chemins de leurs disques, prend le verrou NovaOS et échantillonne CPU, RSS et espace disponible toutes les deux secondes. Une ressource étrangère non attribuée invalide la cellule. La console opérateur utilise le même verrou.

For functional checks sharing a Mac with independent Ubuntu VMs, point `NOVA6F_EXTERNAL_VM_ROOT` at the expressly approved independent project's workspace. The harness checks processes and disk paths, locks each cell and samples CPU, RSS and disk space every two seconds. An unidentified workload invalidates the cell. Interactive console sessions use the same lock.

```sh
sh novaOS/tests/nsh_6f/campaign.sh functional
```

Les mesures de performance exigent un créneau exclusif. Pour la reconstruction des deux noyaux témoins et l’instrumentation du temps de sauvegarde, suivre la campagne exclusive ci-dessous avec la variable de coexistence absente. Les ressources des autres projets restent sous leur propre contrôle.

Performance measurements require an exclusive slot. Rebuild the ordinary and instrumented reference kernels using the campaign below with the coexistence variable unset. Other projects retain control of their resources.

## Campagne exclusive / Exclusive campaign

```sh
unset NOVA6F_EXTERNAL_VM_ROOT
for suite in nominal measures regressions; do
    sh novaOS/tests/nsh_6f/campaign.sh "$suite"
done
sh novaOS/tests/nsh_6e/campagne.sh historical
sh novaOS/tests/nsh_6e/campagne.sh legacy
python3 -B novaOS/tests/nsh_6f/reference.py
sh novaOS/tests/nsh_6f/meters.sh
```

| Suite | Observation FR / EN |
|---|---|
| `nominal` | Véritable clavier xHCI, volumes 512/4096, commandes, arrêt, remontage et lecteur indépendant. / Real xHCI keyboard, both sector sizes, commands, shutdown, remount and independent reader. |
| `controls` | RID étranger, époque périmée, profil NOVALOGS, identité de disque discordante, géométrie incorrecte, retrait, perte d’isolation et refus Q35. / Wrong requester, stale epoch, NOVALOGS profile, mismatched serial or geometry, withdrawal, isolation loss and Q35 refusal. |
| `framed` | Rapports HID transportés sur UART vers le vrai décodeur et le vrai stockage de chaque invité. / HID reports over UART to the real decoder and real storage stack in each guest. |
| `failures` | Saturation et tentative de libération de place, arrêt de la VM pendant une copie et relecture P9. / Full volume, attempted space recovery, stopping the VM during a copy and P9 verification. |
| `measures` | Lecture et copie de 4 Mio sur Q35 UART, puis 64 appels `df` après échauffement sur ArmVirt USB et Q35 UART. La cellule de 4 Mio sur ArmVirt est exécutée par `nominal`. / Q35 UART 4 MiB read and copy, then 64 warmed `df` calls on ArmVirt USB and Q35 UART. The ArmVirt 4 MiB cell runs in `nominal`. |
| `faults` | Écriture, F1, F2 et succès sur les deux architectures/géométries, puis témoins de DMA en vol et permissions. / Write, F1, F2 and success for both geometries and architectures, followed by in-flight DMA and permission controls. |
| `regressions` | Rejeu ciblé 6B.1, 6C, 6D et 6E. / Targeted 6B.1, 6C, 6D and 6E regression cells. |

Le test de coupure arrête les vCPU d’une VM dont le processus possède le seul volume de données et dont l’hôte reste alimenté. Il vérifie les écritures déjà soumises, puis fait un nouveau démarrage. Les injections F1 et F2 portent sur le moteur de bloc QEMU. Le banc indépendant NovaFS exerce aussi les écritures déchirées et pertes de durabilité simulées.

The interruption test stops vCPUs during a copy while the host stays powered, checks that writes reached the device and starts a fresh VM. F1 and F2 error injection target QEMU’s block layer. Independent NovaFS host tests exercise torn writes and simulated loss of volatile writes.

Les débits intégrés utilisent les octets logiques et la durée entre Entrée et retour de l’invite. Les compteurs QMP distinguent octets et opérations du périphérique. Le témoin de sauvegarde durable utilise l’éditeur sur UART, son fichier de 4 Mio, sa confirmation et le lecteur P9 après arrêt. `meters.sh` instrumente une exportation Git privée de 6E. Les rôles sont relevés lors de la création des acteurs. Chaque paire d’IPC est rapprochée dans les deux directions et les opérations de bloc sont comptées séparément des dépôts asynchrones.

Integrated throughput uses logical bytes and the time from Enter to the next prompt. QMP reports device operations and bytes separately. The durable-save reference uses the UART editor, its 4 MiB file, confirmation and post-shutdown P9 verification. `meters.sh` instruments a private Git export of 6E. Runtime publication identifies the participating PIDs. The counter reconciles each IPC pair in both directions and distinguishes block operations from asynchronous deposits.

## Contrelecture hors VM / Offline verification

Après archivage, depuis la racine du dépôt, la commande suivante vérifie les identités des noyaux et des supports, le confinement, les résultats transactionnels, les refus et les empreintes publiées. / After archiving, run the following from the checkout root to verify release and boot-media identity, confinement, transaction outcomes, expected refusals and published checksums.

```sh
python3 -B novaOS/tests/nsh_6f/verify_public.py novaOS/docs/validation/nsh-novafs-6f
```

## Conservation / Retention

`evidence.py SCRATCH PUBLIC` produit un jeu JSON compressé et les mesures. Il classe chaque cellule 6F selon le SHA du noyau observé et sépare les résultats intermédiaires et les témoins. `archive.py SCRATCH PUBLIC NOUVELLE_ARCHIVE.tar.gz` crée une archive privée neuve et relit chaque membre. Conserver hors du répertoire temporaire l’archive et le manifeste de ses membres avant le nettoyage. / Use the same scripts to produce compressed public observations and measurements, classify evidence by kernel SHA and write a new private archive. Each archived member is read back and hashed before cleanup. Keep the archive and its member manifest outside the scratch directory.
