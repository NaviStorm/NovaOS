# Contrelecture reproductible du dossier

[Audit](README.md) · [Matrice des futures campagnes](qualification.md)

## Admission S/X sur un petit domaine

Calcul effectué pendant l’audit. Trois titulaires se présentent en ordre connu. Chacun demande en une fois un des huit ensembles non vides construits sur deux objets A et B, en modes absent, S ou X. Une demande incompatible avec un détenteur ou avec une demande conflictuelle plus ancienne reste en file. Toute acquisition ou terminaison permise peut survenir au pas suivant. La recherche parcourt **512 configurations et 5 508 états visités cumulés**. Chaque état terminal a trois transactions finies, aucun état accessible n’accorde d’exclusions incompatibles. Le nombre de pas par chemin est borné car chaque transition fait progresser un titulaire d’une phase. La variante qui conserve A en attendant B et conserve B en attendant A produit les deux arêtes du cycle.

Pour reproduire, exécuter le bloc avec Python 3. Il travaille en mémoire. Cette exploration porte sur des rangs fixes, deux objets sans hiérarchie et des détenteurs qui peuvent terminer en un pas. Elle ne simule ni NovaFS, ni une arrivée continue, ni les files IPC, ni une panne. Les essais Q01–Q18 restent à réaliser sur les mécanismes candidats.

```python
from itertools import product

def conflict(left, right):
    return any(a and b and 2 in (a, b) for a, b in zip(left, right))

def explore(claims):
    # 0 queued by rank, 1 granted in full, 2 completed
    start = (0,) * len(claims)
    seen, todo = {start}, [start]
    while todo:
        state = todo.pop()
        moves = []
        for i, phase in enumerate(state):
            if phase == 2:
                continue
            if phase == 0 and any(
                conflict(claims[i], claims[j]) and
                (other == 1 or (other == 0 and j < i))
                for j, other in enumerate(state) if i != j
            ):
                continue
            next_state = list(state)
            next_state[i] += 1
            moves.append(tuple(next_state))
        assert moves or all(s == 2 for s in state), (claims, state)
        for i, j in product(range(len(state)), repeat=2):
            if i < j and state[i] == state[j] == 1:
                assert not conflict(claims[i], claims[j])
        for move in moves:
            if move not in seen:
                seen.add(move)
                todo.append(move)
    return len(seen)

sets = [s for s in product(range(3), repeat=2) if any(s)]
cases = list(product(sets, repeat=3))
print(len(cases), sum(explore(c) for c in cases))
# Negative control: partial grants A then B / B then A.
held = [(2, 0), (0, 2)]
wanted = [(0, 2), (2, 0)]
edges = {(i, j) for i, j in product(range(2), repeat=2)
         if i != j and conflict(wanted[i], held[j])}
assert edges == {(0, 1), (1, 0)}
print("AB/BA")
```

## Références numériques relues

Depuis la racine du dépôt, les deux observateurs indiqués dans l’audit vérifient les preuves 6F/6F.1. Le bloc suivant complète la vérification des causes observables, de la durée et des injections. Les identifiants de révision et les SHA publiés par les campagnes restent leurs références d’origine.

```python
import gzip
import json
from pathlib import Path

p = Path("novaOS/docs/validation/nsh-novafs-6f")
obs = json.loads(gzip.decompress((p / "observations.json.gz").read_bytes()))
rows = [obs["final"]["native-aarch64-full-4096" + suffix]["saturation"]
        for suffix in ("", "-trial-2", "-trial-3")]
assert [(r["copies_before_full"], r["status"], r["remove_status"], r["create_status"])
        for r in rows] == [(20, 23, 0, 0), (20, 23, 23, 23), (20, 23, 0, 0)]
metrics = json.loads((p / "mesures.json").read_bytes())["durable_save_reference"]
for isa, ms in (("aarch64", 1169.859), ("x86_64", 1032.936)):
    r = metrics[isa]
    assert sum(r["round_trips"].values()) == 5796
    assert r["with_acknowledged_gifts"] == 5798
    assert r["bytes"] == 4194304 and r["save_wall_ms"] == ms
faults = Path("novaFS/docs/validation/v0.9.13/ancres-dechirees.json")
for isa in ("aarch64", "x86_64"):
    r = json.loads(faults.read_bytes())["architectures"][isa]["ancre_autonome"]
    assert (r["ancien"], r["nouveau"], r["refus_ro_et_rw"]) == (1288, 656, 360)
print("6F, P9 OK")
```

## Déclarations SDK

Les trois blocs de [déclarations](interfaces.md) ont subi un contrôle de syntaxe C11/C++20 et de types Rust stable `no_std` pour Darwin ARM64 et x86_64. Clang reçoit `-arch arm64` ou `-arch x86_64`, le SDK macOS courant, `-Wall -Wextra -Werror -pedantic-errors -fsyntax-only`. Pour C++, précéder le bloc C++ des déclarations C placées sous `extern "C"`. Pour Rust, préfixer le bloc de `#![no_std]` et utiliser `rustup run stable rustc --edition=2024 --crate-name audit_tx_doc --crate-type=lib --target <architecture>-apple-darwin -Dwarnings --emit=metadata` dans le temporaire privé du projet. Pour Rust ARM64, le nom d’architecture est `aarch64`.

Ces six contrôles statiques n’exécutent aucun client. La liaison, l’encodage, les appels en cible nue et la qualification des trois SDK nécessitent le service futur. Aucun démarrage QEMU ni aucune modification de support pendant l’audit.
