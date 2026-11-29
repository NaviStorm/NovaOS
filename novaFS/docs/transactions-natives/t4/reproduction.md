# Reproduction et reprise administrative · Reproduction and administrative recovery

## Rejouer le lot · Reproducing the campaign

Prérequis du banc Darwin Apple Silicon. Installer préalablement les deux cibles Darwin, Rosetta et les cibles Rust `aarch64-unknown-none-softfloat` et `x86_64-unknown-none` conformément à T3. Les caisses sont disponibles hors ligne. Les scripts empruntent le banc ArmVirt 6F, le modèle Q35/VT-d de 6F.1 et ses entrées 5J identifiées. Les versions, firmwares et empreintes vérifiés figurent dans le relevé d’environnement. Prévoir un worktree séparé, un nouveau répertoire de campagne sous le `tmp` frère et au moins 30 Gio disponibles. Les essais QEMU prennent le verrou commun. Les mesures utilisent les exécutables hôtes déjà compilés, sur créneau exclusif. Aucune commande de ce protocole ne cible un périphérique physique. [Dépendances](../t3/reproduction.md) · [Empreintes](evidence/environment.json)

On an Apple Silicon Darwin host, provision the two Darwin targets, Rosetta, both bare Rust targets, offline crates and the existing 6F/6F.1 and 5J laboratory resources listed above. Use a dedicated worktree and new private campaign directory under its sibling `tmp`. Maintain at least 30 GiB free. Functional QEMU trials take the shared lock. Timing acquires its own exclusive slot after builds and guest trials finish. All virtual disks are disposable regular files.

Depuis la racine du worktree / From the worktree root:

```sh
set -eu
trees=$(dirname "$(git rev-parse --show-toplevel)")
export NOVAOS_TMPDIR="$trees/tmp/novafs-t4-reproduction"
mkdir -m 700 "$NOVAOS_TMPDIR"
export TMPDIR="$NOVAOS_TMPDIR/" PYTHONDONTWRITEBYTECODE=1 CARGO_NET_OFFLINE=true
sh novaOS/tests/novafs_t4/campaign.sh all
```

Les sous-commandes `host`, `build`, `guests`, `costs` permettent une reprise sélective. L’étape hôte attend une divergence précise du binaire de référence T3 puis vérifie la correction et les régressions applicables. Un autre mode d’échec du témoin T3 interrompt la campagne. Le contre-exemple du premier observateur QMP conservé dans la livraison est une preuve historique facultative lors d’une nouvelle génération d’archive. Les identifiants de volume, époques, empreintes des images nouvellement formées et temps mesurés peuvent varier entre campagnes. Vérifier les invariants et l’identité des supports de chaque campagne.

Run individual stages to resume. The baseline control must fail the original T3 assertion with status 22, while the same assertion must pass on T4. An unrelated baseline failure stops the run. The rejected QMP observer control in the delivered archive is historical and optional in a fresh collection. New volumes and boot epochs are independently generated. New campaign hashes and timings can differ. Compare semantic invariants and cross-check the hashes of the actual binaries and media used by each run.

```sh
set -eu
tools=novaOS/tests/novafs_t4
pub="$NOVAOS_TMPDIR/qualification-t4.zip"
python3 -B "$tools/evidence.py" "$NOVAOS_TMPDIR" "$pub"
for isa in aarch64 x86_64; do
    reader="$NOVAOS_TMPDIR/outils-hotes/$isa-apple-darwin/release/novafs"
    python3 -B "$tools/verify.py" "$pub" --reader "$reader"
done
T4_ARCHIVE="$pub" python3 -B "$tools/test_evidence.py"
python3 -B "$tools/measurements.py" "$pub"
python3 -B "$tools/environment.py"
python3 -B "$tools/archive.py" "$NOVAOS_TMPDIR" "$pub" "$trees/archives-novafs-t4-reproduction"
(cd novaFS/docs/transactions-natives/t4/evidence && shasum -a 256 -c SHA256SUMS)
```

Le contrôle de la dernière ligne concerne les fichiers livrés par Git. Pour une reproduction, calculer aussi les empreintes de sa propre archive publique et du manifeste privé. L’archive privée contient les noyaux intégrant leurs acteurs, les supports effectivement démarrés, les lecteurs et exécutables de test. Les sorties publiques conservent les 44 disques synthétiques, les trames de test, les événements du bloc, les observations de traduction, les sorties des oracles et les mesures. Les journaux administratifs finaux et les contrôles négatifs figurent aussi dans les preuves adjacentes à l’archive. Les contrôles négatifs rejettent le membre d’archive absent ou altéré, la mauvaise requête de FLUSH, le mauvais statut et la restitution prématurée. Conserver les archives hors du répertoire temporaire et les relire avant nettoyage.

The final checksum command verifies the delivered Git evidence. Hash each new run’s public archive and private manifest separately. The private bundle contains exact guest kernels with their embedded actors, actual boot media, host readers and test executables. Public evidence retains the 44 synthetic disks, test frames, block events, translation observations, oracle output and raw timing samples. The final administrative and negative-control results are also provided alongside the archive. Negative controls detect missing or changed members, a wrong FLUSH, a wrong ring status and premature release. Read back the permanent archives before cleaning the campaign directory.

## Reprise administrative sur copie · Offline administrative procedure

1. Suspendre les admissions et identifier l’écrivain, l’époque, le volume et le dernier état connu du bloc. Vérifier la fin ou la quarantaine de toute ancienne E/S avant d’autoriser une autre activité. Si un écrivain peut encore atteindre le disque, maintenir l’arrêt des écritures. Conserver les reçus, journaux et supports d’origine.
2. Obtenir une **copie ordinaire, complète, hors ligne et détenue exclusivement**, avec une provenance P9 établie, une géométrie connue et un relevé indépendant des identifiants FS et LV autorisés. Dater et hacher cette copie. Le hash assure la fidélité à la collecte. Il n’établit pas sa fraîcheur. Une copie modifiable par un autre acteur n’est pas admissible.
3. Lancer le lecteur P9 de référence sur la copie en lecture seule. Le contrôle fixe le fichier ouvert, vérifie les deux ancres et graphes, l’espace et l’identité, puis compare les empreintes et métadonnées du fichier avant/après. Les résultats `volume`, `transaction` et `freshness` sont distincts.
4. `VerifiedPair` (sortie 0) permet l’examen des données de cette copie. `RecoveryRequired` (1) maintient la quarantaine. `NotEvaluated` (2) signifie qu’une précondition ou le lecteur n’a pas permis de conclure. Dans les deux derniers cas, conserver la source intacte. L’outil ne publie, ne répare et ne monte aucun volume en écriture.
5. Conserver la décision historique authentifiée lorsqu’elle existe. Sans autorité indépendante, ne pas requalifier une ancienne transaction, réémettre une opération non idempotente ni reprendre automatiquement les écritures à partir d’une image restaurée. Soumettre une éventuelle reprise à l’autorité administrative avec la provenance, la perte potentielle, les droits courants et l’exclusion d’un ancien écrivain.

1. Freeze admissions. Identify the writer, incarnation, volume and last known block state. Prove completion or quarantine of previous I/O before admitting more work. Keep writes stopped if an earlier writer can still reach the device. Retain the original receipts, logs and media.
2. Obtain a complete, offline, exclusively held regular-file copy. Establish the P9 provenance of the source and pin the expected sector geometry and FS/LV identities from a separate trusted inventory. Timestamp and hash the capture. Its hash identifies those bytes and cannot establish their age.
3. Run the unchanged P9 reader in read-only mode. The wrapper holds a stable descriptor, checks both anchors, graphs, space and authorized identities, and compares file identity and digest before and after. Read the volume, transaction and freshness results independently.
4. `VerifiedPair` (exit 0) permits inspection of this copy. `RecoveryRequired` (1) retains quarantine. `NotEvaluated` (2) indicates unmet preconditions or an unusable reader. Preserve the source in the latter two cases. The tool performs no write, repair or writable mount.
5. Preserve any independently authenticated historical decision. Without independent authority, do not infer a ticket outcome from a matching file, retry a non-idempotent operation or resume writes automatically from an older copy. Administrative review needs provenance, possible data loss, present rights and exclusion of old writers.

Exemple sur la seule image synthétique de l’archive / Example for this archived synthetic fixture only:

```sh
set -eu
e=novaFS/docs/transactions-natives/t4/evidence
copy="$NOVAOS_TMPDIR/sample-t4-offline.raw"
(test ! -e "$copy" && set -C && unzip -p "$e/qualification-t4.zip" host/aarch64/crash-512-0-old.raw > "$copy")
python3 -B novaFS/lab/transactions_t4/recover.py \
    --reader "$NOVAOS_TMPDIR/outils-hotes/aarch64-apple-darwin/release/novafs" \
    --sector 512 --fs 01010101010101010101010101010101 \
    --lv 02020202020202020202020202020202 "$copy"
```

Le résultat attendu est `VerifiedPair / Indeterminate / Unknown`. Les identifiants de cet exemple sont fictifs. / The expected result is `VerifiedPair / Indeterminate / Unknown`. The identifiers are specific to this synthetic fixture. [Outil / Tool](../../../lab/transactions_t4/recover.py)
