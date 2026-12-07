# Relecture des preuves · Evidence replay

[Rapport français](physique.md) · [English report](physical.md) · [Empreintes publiques / Public digests](preuves-physiques.json)

## Entrées privées · Private inputs

Depuis la racine OS sur macOS, utiliser Python 3, libzstd, ImageMagick, sips et les outils Swift. Les six HEIC originaux, les pages et les rapports décodés restent dans l’archive privée. Le rapprochement avec la campagne précédente requiert aussi ses témoins 5729.bin et 5732.bin. Contrôler visuellement les six écrans, en particulier les verdicts STANDARD et le cadrage partiel de 5739. Le script compare les données numériques. L’association au support démarré repose sur le relevé opérateur.

Run from the OS root on macOS with Python 3, libzstd, ImageMagick, sips and Swift tools. Keep all six original HEIC files, frames and decoded reports private. The earlier 5729.bin and 5732.bin references are required for comparison. Inspect all six screens manually, especially the STANDARD verdicts and the partial crop of 5739. The script checks digital records. The operator identifies the boot medium.

```sh
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1
D=novaOS/docs/validation/v025-courtier-passif
A=../OS-archives/v025-courtier-passif
P="$A/physique"
H=../OS-archives/v025-remise-ethernet/physique
(cd "$D" && shasum -a 256 -c SHA256SUMS)
(cd "$A" && shasum -a 256 -c SHA256SUMS)
(cd "$P" && shasum -a 256 -c SHA256SUMS)
B=$(mktemp -d ../OS-build/relecture-courtier.XXXXXXXX)
xcrun swiftc -O -module-cache-path "$B/modules" novaOS/boot/collecte-pci/lire-qr.swift -o "$B/lire"
python3 -B "$D/relire_physique.py" "$P" "$H" "$B/rapports" --lecteur "$B/lire" > "$B/preuves.json"
cmp "$B/preuves.json" "$D/preuves-physiques.json"
diff -qr "$B/rapports" "$P/rapports"
```

Les deux comparaisons doivent réussir sans différence. Pour contrôler uniquement la reconstruction à partir des pages archivées, remplacer `--lecteur "$B/lire"` par `--pages "$P/rapports"`, omettre la compilation et employer un nouveau dossier de sortie. Le cadrage dépend des deux photos brutes originales. Les empreintes de pages portent sur les octets NVP2 avant assemblage, après décodage hexadécimal. Les SHA-256 vérifient l’intégrité. Ils ne signent ni le firmware ni le support physique. Après contrôle, retirer uniquement le temporaire privé de cette relecture.

Both comparisons must return success with no differences. To check reconstruction from archived frames alone, replace `--lecteur "$B/lire"` with `--pages "$P/rapports"`, skip compilation and use a fresh output directory. Cropping is specific to the two original raw panels. Frame digests cover the hex-decoded NVP2 bytes before assembly. SHA-256 checks integrity and cannot authenticate firmware or physical media. After verification, remove only this replay’s private temporary directory.

## Préparation Git · Git readiness

Au contrôle initial, main pointait sur `6ec4b2adf993928109907cd0b391c5b34897437d`, ancêtre du candidat à neuf commits de distance. La clôture documentaire s’ajoute à ces neuf commits. Recontrôler les deux pointes au moment de la décision, ainsi que la destination GitHub unique, les protections et la désactivation de la synchronisation historique. Toute divergence exige une nouvelle revue. Aucune intégration autorisée ici.

At review, main pointed to the ancestor above, nine commits behind the candidate. The documentation closure adds one commit. Recheck both tips against the approved full hashes, GitHub-only destination, protections and disabled historical sync at decision time. Review any change. This procedure grants no integration approval.

```sh
set -eu
url=https://github.com/NaviStorm/NovaOS.git
branch=codex/v025-ethernet-physique-integre
base=6ec4b2adf993928109907cd0b391c5b34897437d
tip=$(git rev-parse "refs/heads/$branch")
test "$(git ls-remote --exit-code "$url" refs/heads/main | cut -f1)" = "$base"
test "$(git ls-remote --exit-code "$url" "refs/heads/$branch" | cut -f1)" = "$tip"
git merge-base --is-ancestor "$base" "$tip"
git rev-list --left-right --count "$base...$tip"
git diff --stat 0d1b245bfd59998d99d16daa89219ca4416ad103 "$tip"
```

Attendu pour cette clôture, 0 et 10, puis uniquement le dossier de preuves et la documentation. Soumettre le SHA complet publié à la MOE. Seule une décision ultérieure peut autoriser une avance rapide sans forçage vers ce SHA précis, suivie d’une relecture distante. A8 reste fermé.

Expect 0 and 10 for this closure, followed only by evidence and documentation changes. Submit the published full hash to the MOE. Only a later decision can authorize a non-forced fast-forward to that exact hash, followed by remote verification. A8 remains closed.
