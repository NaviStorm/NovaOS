# Reproduire la qualification / Reproducing the qualification

**FR.** Utiliser un checkout du commit T2 avec l’objet Git T1 `898ca9a7001d01b699c9e45a355e49267a0ccb06`, Darwin ARM64, Rosetta 2, Python 3.12 ou ultérieur pour l’extraction d’archive et Rust stable. Les cibles nécessaires sont `aarch64-apple-darwin`, `x86_64-apple-darwin`, `aarch64-unknown-none-softfloat` et `x86_64-unknown-none`. L’interpréteur système universel `/usr/bin/python3` rejoue les témoins T1. Le compilateur exact de la campagne figure dans le relevé. [Environnement](evidence/environment.json)

**EN.** Use the T2 checkout with the named T1 Git object, Darwin ARM64, Rosetta 2, Python 3.12 or later for archive extraction, and stable Rust with the four targets above. The universal system Python replays T1 counterexamples. The report records the exact compiler. [Environment](evidence/environment.json)

**FR.** Depuis la racine, définir `T2_SCRATCH` vers un répertoire privé existant, distinct des archives et des autres campagnes. Le script suivant copie depuis le cache local les seuls paquets verrouillés, après comparaison SHA-256. Il exige une destination Cargo neuve et un index crates.io local déjà alimenté. Le banc utilise uniquement des fichiers ordinaires jetables. La commande de qualification crée le sous-répertoire `run` et refuse de l’écraser.

**EN.** From the repository root, set `T2_SCRATCH` to an existing private scratch directory outside archives and other campaigns. The following procedure copies only the locked packages from the local cache and verifies SHA-256. It requires a fresh destination Cargo cache and a populated crates.io index. The harness uses disposable ordinary files. The qualification command creates the `run` subdirectory and refuses to overwrite it.

```sh
: "${T2_SCRATCH:?private absolute scratch directory required}"
registry_source="${CARGO_HOME:-$HOME/.cargo}"
export CARGO_TARGET_DIR="$T2_SCRATCH/target" CARGO_HOME="$T2_SCRATCH/cargo-home"
mkdir "$CARGO_TARGET_DIR"
python3 -B novaFS/lab/transactions_t2/offline_cache.py "$registry_source" "$CARGO_HOME"
sh novaFS/lab/transactions_t2/qualify.sh "$T2_SCRATCH/run"
(cd "$T2_SCRATCH/run/evidence" && shasum -a 256 -c SHA256SUMS)
cmp "$T2_SCRATCH/run/evidence/transactions.json" novaFS/docs/transactions-natives/t2/evidence/transactions.json
```

**FR.** Le collecteur vérifie l’architecture des exécutables, la géométrie des cas, les nombres d’E/S et l’égalité des observations sémantiques. Il compile le témoin T1 depuis `git archive` et y ajoute uniquement le programme hôte de lecture/génération de fixture. Les quatre images compressées et la chronologie des coupures sont comparables octet pour octet. Les mesures temporelles et empreintes des binaires dépendent de l’environnement de construction. Après vérification, archiver les preuves, binaires qualifiés et empreintes. Supprimer uniquement les intermédiaires de cette exécution après contrôle des dépendances. [Lanceur](../../../lab/transactions_t2/qualify.sh) · [Vérificateur](../../../lab/transactions_t2/evidence.py)

**EN.** The collector validates executable architecture, case geometry, I/O counts and identical semantic observations. It builds the T1 witness from `git archive` and adds only the host fixture reader/generator. The four compressed images and crash timeline allow byte comparisons. Timings and binary digests depend on the build environment. Archive verified evidence, qualified binaries and hashes before removing this run’s unused intermediates after checking dependencies. [Runner](../../../lab/transactions_t2/qualify.sh) · [Verifier](../../../lab/transactions_t2/evidence.py)

**Témoin archivé 6F / Archived 6F witness.** Le lanceur inclut ce contrôle si `T2_ARCHIVE_6F` est exporté avant son démarrage. Pour une relecture séparée, la commande suivante vérifie son SHA-256 et celui de son index, lit le membre sur une copie en mémoire et compare les résultats aux observations déjà publiées. Les quatre Mio sont relus intégralement. Un accès en lecture seule au dossier d’archive suffit. / The runner includes this check when `T2_ARCHIVE_6F` is exported before launch. To rerun it separately, this command verifies the archive and index SHA-256, reads the member into memory and checks both readers against the original published observation, including all four MiB. Read-only archive access is sufficient.

```sh
: "${T2_ARCHIVE_6F:?read-only historical archive directory required}"
python3 -B novaFS/lab/transactions_t2/archive_6f.py "$T2_ARCHIVE_6F" > "$T2_SCRATCH/run/evidence/archive-6f.json"
python3 -B novaFS/lab/transactions_t2/evidence.py "$T2_SCRATCH/run"
(cd "$T2_SCRATCH/run/evidence" && shasum -a 256 -c SHA256SUMS)
```
