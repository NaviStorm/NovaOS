# Reproduire et relire la phase 6E · Reproducing and verifying phase 6E

[Rapport](rapport.md) · [Report](report.en.md) · [Manuel français](../../nsh-6e.md) · [English manual](../../nsh-6e.en.md)

## Vérification hors VM · Offline verification

Depuis la racine du worktree, Python 3.11 ou ultérieur et la bibliothèque standard suffisent pour recalculer les percentiles, les recensements de pages et contrôler les scénarios. Le lecteur 6D décode à nouveau toutes les traductions des deux témoins archivés. Les SHA-256 identifient les octets conservés.

From the worktree root, Python 3.11 or later and its standard library are sufficient to recompute the quantiles and page census and check each scenario. The 6D reader independently decodes all translations in the two retained samples. SHA-256 identifies the archived bytes.

```sh
p=novaOS/docs/validation/nsh-6e
(cd "$p" && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/tests/nsh_6e/proof.py "$p"
```

## Campagne · Lab run

Le banc de référence est un Mac ARM64 avec Rosetta, les outils du dépôt et deux cibles Rust nues. Il faut LLVM (`llvm-nm`), xorriso, les deux émulateurs et les firmwares identifiés en 6D, OpenSSL pour les reçus historiques et les dépendances Cargo déjà disponibles. Q35 exige le modèle PIO 5J et son firmware aux empreintes contrôlées. ArmVirt utilise le contrôleur branché après le firmware derrière SMMUv3. Les deux mécanismes sont des dépendances du banc.

The reference host is an ARM64 Mac with Rosetta, the repository tools and both Rust bare-metal targets. LLVM (`llvm-nm`), xorriso, both emulators and the firmware identified in 6D are required, along with OpenSSL for the historical receipts and the cached Cargo dependencies. Q35 requires the hash-checked 5J PIO model and firmware. ArmVirt attaches its controller behind SMMUv3 after firmware boot. Both authorities belong to the lab. [Prérequis détaillés / Detailed prerequisites](../clavier-6d/reproduction.md)

```sh
set -eu
export NOVAOS_TMPDIR="$(mktemp -d "$(dirname "$PWD")/tmp/nsh6e.XXXXXXXX")"
export PYTHONDONTWRITEBYTECODE=1
t=novaOS/tests/nsh_6e
for phase in build host session fixtures operator regressions legacy historical measures; do
    sh "$t/campagne.sh" "$phase" >"$NOVAOS_TMPDIR/$phase.log" 2>&1
done
sh "$t/provenance.sh"
mkdir -p "$NOVAOS_TMPDIR/preuves"
python3 -B "$t/archive.py" "$NOVAOS_TMPDIR" "$NOVAOS_TMPDIR/preuves"
python3 -B "$t/proof.py" "$NOVAOS_TMPDIR/preuves" --collect "$NOVAOS_TMPDIR"
```

`session` exerce les baux natifs et la saisie sur deux dispositions. `fixtures` injecte uniquement des trames HID fictives dans le profil série séparé. `operator` utilise un pseudo-terminal avec un texte public. `legacy` utilise des copies NovaFS jetables à secteurs de 512 et 4 096 octets. `historical` relit des preuves signées existantes avec la clé publique. Une exécution normale de `console` exige un terminal de premier plan et ne prend pas de chemin de transcription. Le lancement, les performances et les essais de refus sont placés sous le verrou QEMU commun.

`session` exercises native leases and both layouts. `fixtures` injects synthetic HID frames through a separate serial fixture profile. `operator` uses a pseudo-terminal with public test text. `legacy` uses disposable NovaFS copies with 512- and 4,096-byte sectors. `historical` rechecks archived signed evidence with the public key. Human `console` mode requires a foreground terminal and rejects a transcript destination. Boot, timing and rejection scenarios use the shared exclusive QEMU lock.

## Conservation · Retention

`archive.py --output CHEMIN_NEUF.tar.gz` accepte un fichier d’archive neuf en plus des deux arguments de la commande précédente. Il regroupe les noyaux exacts, les ELF témoins, les supports nécessaires et les preuves choisies, puis relit chaque entrée par longueur et SHA-256. Pour réutiliser le candidat, extraire l’archive vérifiée dans un répertoire **neuf** sous `OS-worktrees/tmp`, y faire pointer `NOVAOS_TMPDIR` et suivre le manuel. Au terme d’une reproduction, vérifier l’archive hors de `tmp`, libérer le verrou et vérifier les processus avant de nettoyer uniquement les intermédiaires de cette campagne.

`archive.py --output NEW_FILE.tar.gz` takes a new archive path in addition to the two positional arguments above. It packages exact kernels, witness ELFs, necessary media and selected evidence, then reopens and hashes every entry. To reuse a candidate, extract its verified archive into a **new** folder under `OS-worktrees/tmp`, set `NOVAOS_TMPDIR` to that folder and follow the manual. After a rerun, verify the durable archive outside `tmp`, release the lock and check for remaining processes before cleaning that campaign's intermediates.
