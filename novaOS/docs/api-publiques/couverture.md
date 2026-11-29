# Matrice fonctionnelle · Functional coverage

Chaque ligne du [registre](registre.csv) compte une seule fois par décision. O, C et N comptent les fonctions qui incluent observation, contrôle ou notification. Une fonction peut apparaître dans plusieurs de ces colonnes. / Each entry has one decision. O, C and N overlap when a function includes several operations.

| Domaine / Domain | Total | O | C | N | Retenu / Retain | Report / Defer | Exclu / Exclude |
|---|---:|---:|---:|---:|---:|---:|---:|
| additional | 5 | 5 | 4 | 4 | 2 | 3 | 0 |
| compat | 3 | 3 | 3 | 3 | 1 | 2 | 0 |
| cpu | 19 | 13 | 5 | 1 | 19 | 0 | 0 |
| desktop | 12 | 7 | 9 | 11 | 0 | 12 | 0 |
| devices | 7 | 4 | 5 | 2 | 6 | 0 | 1 |
| gpu | 13 | 10 | 4 | 6 | 0 | 13 | 0 |
| identity | 6 | 6 | 5 | 4 | 6 | 0 | 0 |
| input | 2 | 2 | 0 | 1 | 2 | 0 | 0 |
| ipc | 3 | 1 | 3 | 2 | 3 | 0 | 0 |
| keystore | 15 | 7 | 8 | 5 | 15 | 0 | 0 |
| memory | 11 | 10 | 5 | 3 | 11 | 0 | 0 |
| network | 45 | 34 | 42 | 22 | 34 | 0 | 11 |
| platform | 9 | 8 | 5 | 7 | 8 | 1 | 0 |
| process | 14 | 10 | 9 | 6 | 13 | 0 | 1 |
| sdk | 7 | 1 | 6 | 0 | 5 | 2 | 0 |
| services | 11 | 11 | 6 | 8 | 11 | 0 | 0 |
| storage | 16 | 13 | 11 | 4 | 16 | 0 | 0 |
| **Total** | 198 | 145 | 130 | 89 | 152 | 33 | 13 |
