# Reproduction et conservation · Reproduction and retention

## Entrées / Inputs

Banc de clôture / Closure host — macOS 27.2.1 (26B131), ARM64, QEMU 11.1.3 pour les deux émulateurs / both emulators. Les profils UART utilisent le firmware edk2 livré avec QEMU. Q35 HID utilise le banc 5J. / UART uses QEMU’s bundled edk2 firmware. Q35 HID uses the preserved 5J lab.

Depuis un worktree dédié de la branche T6, employer les chemins frères imposés par AGENTS.md. Le script de préparation exige un répertoire de campagne neuf. Les programmes invités et les lecteurs sont extraits de l’archive binaire T5 vérifiée. La configuration 6F.1 utilise aussi le banc OVMF 5J conservé dans son worktree historique. Outils utilisés sur le Mac de laboratoire : Python 3, QEMU, xorriso, Limine du dépôt, Cargo/Rust stable hors ligne, les firmwares QEMU et Rosetta pour le second lecteur. Aucun média physique. / Run in a dedicated T6 worktree with a fresh sibling scratch directory. Preparation verifies all historical public manifests and the T5 binary archive before using its guests and readers. Preserve the 5J OVMF lab required by the 6F.1 harness. The host uses Python 3, QEMU, xorriso, repository Limine, offline stable Rust/Cargo, QEMU firmware and Rosetta for the second historical reader. Only ordinary disposable files are attached.

| Provenance | Objet vérifié / verified object | SHA-256 |
|---|---|---|
| [T1](../t1/evidence/SHA256SUMS) | Manifeste des six fichiers publics / six-file public manifest | `58ccfbf56dcd19a8efc3324b50962d2b210f60334530bb117b245bd0069a8903` |
| [T2](../t2/evidence/SHA256SUMS) | qualification-t2.zip | `633155da3f65fbe4d04589afa227f306a06ada73ac1effcaf92aad7663e97282` |
| [T3](../t3/evidence/SHA256SUMS) | qualification-t3.zip | `9cb3daa3b7351f73f81cd277fc29c2639465e6205941372317f6e53b7ce84e53` |
| [T4](../t4/evidence/SHA256SUMS) | qualification-t4.zip | `9ef6b3e9a4e8b5789e14e31525e1629173b6c3329e31c750c6e0174ad22261d9` |
| [T5](../t5/evidence/SHA256SUMS) | qualification-t5.zip | `ecd4e3d9b60348b795f7ab85bbe8ff21a01b17beef6038ff5fbb55e923ceeb46` |
| [T5 privé / private](../t5/evidence/artefacts.json) | binaires-t5.zip | `4ebfabb790f449f20eacd0d30c14584b910722898c63bf86879f2dff8caf861c` |
| [T6 public](evidence/qualification-t6.zip) | 59 membres, traces, séries brutes, médias de données arrêtés et surveillances / 59 members | `ef97f9c4e1a4da58529a8cc48d73fe7296bb324749b1ea32afc23d96712bbf7f` |
| T6 privé / private | medias-t6.zip, 8 ISO UART et 1 support FAT Q35 distinct / 8 UART ISOs and 1 distinct Q35 FAT medium | `3fcce4f7ab934a99f1568bba67997fbea895bcaa3094799b19b5ed5e8f9049ee` |

Les images ARM du profil HID sont déjà conservées dans l’archive T5. L’inventaire `media.json` du ZIP public relie les supports nouveaux à leurs empreintes. Les archives privées résident sous `OS-worktrees/archives-novafs-transactions-t5/` et `OS-worktrees/archives-novafs-transactions-t6/`. / The ARM HID medium is preserved in T5. The public archive indexes the new boot media by digest. The private archives live under the two sibling directories named above.

## Exécution / Execution

Chaque appel QEMU du parcours prend le verrou partagé. Les quatre sauvegardes mesurées exigent zéro autre émulateur, une surveillance des processus et une réserve de 30 Gio. Exécuter les étapes en série. Les acquisitions fonctionnelles et les copies de relecture restent hors fenêtre chronométrée. / Every guest takes the shared lock. Run the stages sequentially. Official saves require exclusive execution, monitored emulators and at least 30 GiB free. Functional runs and readback copies are outside the save timing.

```sh
set -eu
root=$(git rev-parse --show-toplevel)
cd "$root"
trees=$(dirname "$root")
export NOVAOS_TMPDIR="$trees/tmp/novafs-t6-reproduction"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1
testdir=novaOS/tests/novafs_t6
proof=novaFS/docs/transactions-natives/t6/evidence

python3 -B "$testdir/prepare.py" "$NOVAOS_TMPDIR" "$trees/archives-novafs-transactions-t5/binaires-t5.zip"
for stage in saturation transactions save reboot; do
    sh "$testdir/campaign.sh" "$stage"
done
python3 -B novaOS/tests/abi_registre.py >"$NOVAOS_TMPDIR/logs/abi.log" 2>&1
python3 -B novaOS/scripts/controle_api_publiques.py >"$NOVAOS_TMPDIR/logs/catalog.log"
python3 -B "$testdir/archive.py" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/new-public.zip" "$NOVAOS_TMPDIR/new-media.zip"
for arch in aarch64 x86_64; do
    python3 -B "$testdir/check.py" "$NOVAOS_TMPDIR/new-public.zip" "$NOVAOS_TMPDIR/p9-t4-$arch" >"$NOVAOS_TMPDIR/new-$arch.json"
done
cmp "$NOVAOS_TMPDIR/new-aarch64.json" "$NOVAOS_TMPDIR/new-x86_64.json"
(cd "$proof" && shasum -a 256 -c SHA256SUMS)
python3 -B "$testdir/check.py" "$proof/qualification-t6.zip" "$NOVAOS_TMPDIR/p9-t4-aarch64" >"$NOVAOS_TMPDIR/published.json"
cmp "$NOVAOS_TMPDIR/published.json" "$proof/verification.json"
```

Les UUID de volume, les temps et les supports de démarrage générés peuvent varier entre acquisitions. Le contrôle des preuves publiées doit rendre le rapport publié octet pour octet. Pour une nouvelle acquisition, comparer les deux rapports de cette acquisition et ses critères sémantiques. Archiver hors du temporaire et relire toute nouvelle preuve à conserver avant nettoyage. / A fresh run can change UUIDs, timing and generated boot media. Replay of the published capture must reproduce the published report byte for byte. Compare both readers within each new acquisition, using the semantic acceptance criteria. Archive and read back any new evidence to be kept before cleaning scratch space.

**Incident de banc.** L’ajout de la conservation des ISO UART pendant l’exécution du premier lanceur a entraîné un appel final avec l’argument `transactions`, refusé par le collecteur ISO (code 2). Les quatre commandes de transaction avaient déjà abouti. Leurs images, traces et résultats ont tous été vérifiés indépendamment. Les acquisitions UART ont utilisé le lanceur figé, avec huit contrôles d’ELF et d’ISO réussis. / Adding UART media retention while the first shell driver was running caused its trailing ISO call to reject the argument `transactions` (exit 2). All four guest transactions had completed. Their stopped images, traces and results were independently verified. The frozen driver then completed all eight UART media and ELF checks.
