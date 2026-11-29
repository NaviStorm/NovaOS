# Reproduction · Recovery procedure

## Banc et commandes / Lab

Utiliser un worktree de laboratoire dans `OS-worktrees`, les cibles Rust Darwin ARM64 et Darwin x86_64 (Rosetta), les cibles nues de NovaOS, les caisses hors ligne et les dépendances 6F/6F.1. Vérifier 30 Gio libres, une racine de temporaires distincte et le verrou commun. Le constructeur Q35 retrouve le modèle et les firmwares 5J déjà approuvés. Les images P9 sont des fichiers ordinaires synthétiques. La campagne n’ouvre aucun périphérique physique. Les commandes s’exécutent depuis la racine du worktree. [Dépendances du banc](../t4/reproduction.md)

Le laboratoire utilise macOS 27.2.1 sur ARM64, rustc 1.99.1 et Cargo 1.99.1. Les deux émulateurs QEMU installés annoncent la version 11.1.3. Les profils 6F.1 conservent leurs dépendances propres, dont le banc Q35 historique. / Host environment: ARM64 macOS 27.2.1, rustc and Cargo 1.99.1, installed emulator version 11.1.3. The historical Q35 fixture retains its own firmware and model dependencies.

Use the two Darwin targets, Rosetta, the two existing bare Rust targets and the historical 5J/6F/6F.1 prerequisites. Allocate a new private scratch directory under the worktrees’ sibling `tmp`. Functional trials retain the shared NovaOS lock. Official measurements require an exclusive slot; finish builds and other campaigns first. Preserve every refusal and stopped image.

```sh
set -eu
trees=$(dirname "$(git rev-parse --show-toplevel)")
export NOVAOS_TMPDIR="$trees/tmp/novafs-t5-reproduction"
mkdir -m 700 "$NOVAOS_TMPDIR"
export TMPDIR="$NOVAOS_TMPDIR/" CARGO_NET_OFFLINE=true PYTHONDONTWRITEBYTECODE=1
sh novaOS/tests/novafs_t5/campaign.sh all
```

Les étapes `host`, `build`, `guests` et `performance` se lancent séparément. Pour reconstruire une archive après une nouvelle campagne, la commande `evidence.py` ci-dessous réutilise uniquement le contre-exemple T4 du lot publié. Les captures T5 doivent toutes provenir des nouveaux essais. Le lecteur indépendant antérieur est le membre `host/aarch64-apple-darwin/novafs` de l’archive de binaires T4 vérifiée. Les deux lecteurs Darwin peuvent relire l’archive. La commande ci-dessous accepte uniquement un chemin de lecteur fourni explicitement. Le vérificateur crée de petites copies temporaires du support dans le répertoire privé et rouvre les générations en lecture seule. Il recalcule les matrices d’IPC depuis les traces série et les rapproche des E/S terminées.

Une invocation du lanceur hôte a rencontré une erreur de syntaxe alors que le fichier était en cours d’édition. L’invocation complète a été rejouée avec le lanceur final sur les deux architectures. Les totaux retiennent uniquement l’exécution terminée avec succès. / The host launcher was edited while an earlier invocation was running. The final launcher then completed the full host step on both architectures. The reported counts use that completed run only.

Run each named stage separately to resume. Use the verified T4 reader from the binary archive as an independent executable. The verifier checks every member digest, remounts the stopped volumes, reconstructs the actual saved bytes and compares the instrumented actor matrix with driver operations. Guest service exits use separate fault-injection binaries. Random workload epochs, medium identities and timing vary between runs. Success requires the semantic checks and hashes for the individual run.

```sh
proof=novaFS/docs/transactions-natives/t5/evidence
(cd "$proof" && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/tests/novafs_t5/verify.py "$proof/qualification-t5.zip" --reader "$T4_READER"
python3 -B novaOS/tests/novafs_t5/evidence.py "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/reproduction.zip" --historical-baseline "$proof/qualification-t5.zip"
python3 -B novaOS/tests/novafs_t5/verify.py "$NOVAOS_TMPDIR/reproduction.zip" --reader "$T4_READER" >"$NOVAOS_TMPDIR/reproduction.json"
python3 -B novaOS/tests/novafs_t5/measurements.py "$NOVAOS_TMPDIR/reproduction.json"
```

La reproduction du défaut utilise la référence T4. Construire l’invité `novafs-transactions-t3-probe` de T4, figer son ELF et son ISO sous `frozen/nominal/aarch64` dans une campagne privée séparée, puis exécuter `python3 -B novaOS/tests/novafs_t3/guest.py aarch64 512 --case full`. Sauvegarder le JSON et le support avant chaque répétition. Pour localiser le refus, `trace_before.py` exporte cette même référence dans un répertoire neuf, ajoute les seules sondes d’erreur et fige l’invité instrumenté. La reproduction est sensible à l’état des répertoires de commande. L’archive contient tous les résultats acquis sur T4, y compris les réussites. Les essais historiques 6F et T1–T4 gardent leur provenance.

For the original intermittent failure, repeat the T4 `full` workload and freeze each outcome before the next boot. Use a separate clean scratch directory for the instrumented T4 export. Its probes move no allocation floor. Do not run this builder over a candidate’s frozen binaries. The public evidence contains the successful and failed attempts.

## Reprise d’un volume ancien sous-provisionné / Recovery of an under-provisioned volume

1. Suspendre les nouveaux écrivains et conserver le statut exact, le reçu éventuel et l’incarnation. Une issue inconnue doit être réconciliée. / Stop new writers and preserve the status, incarnation and any receipt. Reconcile an uncertain publication.
2. Figer une copie intégrale avant toute administration. Inspecter les deux ancres et leurs graphes avec le lecteur vérifié. Consulter la comptabilité de l’espace, du quota, des réserves et des blocs différés. Une vue cohérente ne prouve pas sa fraîcheur. / Freeze an independent full copy; inspect both generations, integrity, deferred space, quotas and credits.
3. Si une commande admise détient déjà l’autorité requise, fermer proprement les handles devenus inutiles après accord des titulaires, tenter le retrait visé, puis la collecte ordinaire. Respecter les snapshots, clones et résultats incertains. / Release only legitimately held pins and attempt the authorized unlink and normal collection while maintenance credit suffices.
4. En cas de réserve insuffisante, conserver l’original et utiliser le sauvetage en lecture seule du contenu vérifiable vers une destination neuve correctement dimensionnée. Vérifier les noms, tailles et empreintes sur cette destination avant décision de reprise. Ce parcours de sauvetage de contenu exige un traitement explicite des métadonnées, clones, snapshots et politiques de clés. / If safe maintenance cannot fit, retain the original and recover verified content read-only to a new, sufficiently sized volume. Verify the destination independently. Restoring metadata, clone relationships and key policy requires separate evidence. Preserve every ambiguous outcome for the operator.
