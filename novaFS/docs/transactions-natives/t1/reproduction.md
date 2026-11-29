# Reproduire T1 / Reproduce T1

[Rapport FR](README.md) · [English report](report.en.md) · [Manifest of evidence](evidence/SHA256SUMS)

**FR.** Depuis la racine du checkout T1, choisir un répertoire temporaire privé du projet hors des worktrees. Le test hôte nécessite Python 3.9 ou ultérieur avec sa bibliothèque standard. Le bloc ci-dessous reproduit le profil qualifié sur Mac Apple Silicon avec Rosetta disponible. Il crée deux répertoires de résultats neufs. Le rejeu croisé vérifie la propriété, l’état final et le préfixe du témoin ou sa boucle. Les quatre JSON sémantiques doivent être identiques aux preuves archivées. Les mesures dépendent de l’hôte. Pour un autre hôte, lancer `python3 -B .../run.py qualify --out <répertoire neuf>` et identifier le profil séparément.

**EN.** Start at the T1 checkout root with a private project temporary directory outside the worktrees. The host model needs Python 3.9 or later and its standard library. The commands reproduce the qualified Apple Silicon Mac profile with Rosetta available. They create two fresh output directories. Cross-replay checks the violated property, final state and witness prefix or loop. All four semantic JSON files must match the archived evidence. Timing and memory depend on the host. On a different host run `python3 -B .../run.py qualify --out <new directory>` and identify that profile separately.

```sh
set -eu
: "${NOVAOS_TMPDIR:?set the private project temporary directory first}"
scratch=$(mktemp -d "$NOVAOS_TMPDIR/t1.XXXXXXXX")
export TMPDIR="$scratch/" PYTHONDONTWRITEBYTECODE=1
runner=novaFS/lab/transactions_t1/run.py
proof=novaFS/docs/transactions-natives/t1/evidence
arch -arm64 /usr/bin/python3 -B "$runner" qualify --out "$scratch/arm64"
arch -x86_64 /usr/bin/python3 -B "$runner" qualify --out "$scratch/x86_64"
arch -arm64 /usr/bin/python3 -B "$runner" replay "$scratch/x86_64/counterexamples.json"
arch -x86_64 /usr/bin/python3 -B "$runner" replay "$scratch/arm64/counterexamples.json"
for name in results counterexamples certificates schedules
do
    cmp "$scratch/arm64/$name.json" "$scratch/x86_64/$name.json"
    cmp "$scratch/arm64/$name.json" "$proof/$name.json"
done
(cd "$proof" && shasum -a 256 -c SHA256SUMS)
arch -arm64 /usr/bin/python3 -B "$runner" schedule joint-f2 --seed 512
```

**FR.** `results.json` relie les compteurs aux empreintes des 16 sources. `counterexamples.json` conserve toutes les traces négatives, `certificates.json` les parcours positifs nommés et la paire indiscernable. `schedules.json` contient la première trace et l’empreinte des douze traces ordonnées par scénario. La commande `schedule` reconstitue chaque trace. Les temps `elapsed_ns_instrumented` sont mesurés avec `perf_counter_ns` sous `tracemalloc`. `python_peak_bytes` mesure les allocations Python tracées pendant le lot, `process_peak_rss_bytes` le maximum résident du processus complet. Les entrées `max_single_graph_steps`, `wait_steps` et `retries` expriment des bornes logiques. Dans `joint-f2` les compteurs d’attente par acteur relèvent des projections dédiées. Pour clore la campagne, relire les preuves durables et nettoyer uniquement le répertoire `scratch` créé pour cette exécution, après contrôle des utilisateurs du chemin.

**EN.** `results.json` binds counters to all 16 source digests. `counterexamples.json` preserves all negative traces, `certificates.json` named positive paths and the indistinguishable pair. `schedules.json` holds the first trace and a digest of all twelve ordered traces per scenario. The `schedule` command reproduces each trace. `elapsed_ns_instrumented` uses `perf_counter_ns` under `tracemalloc`. `python_peak_bytes` counts traced Python allocations during the group, `process_peak_rss_bytes` the whole process high-water RSS. `max_single_graph_steps`, `wait_steps` and `retries` are logical bounds. Per-actor waiting in `joint-f2` is measured by the dedicated projections. At campaign close, re-read the durable evidence and clean only the `scratch` directory created by this run after checking for users of that path.
