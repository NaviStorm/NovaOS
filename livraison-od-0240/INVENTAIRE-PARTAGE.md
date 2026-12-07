# Inventaire exhaustif du lot partagé OD

Commit : `33bfa7c67cc805b56ccb81619774ee54005b2fcb` ; parent : `4b648031698f6855ee6caa88458ef1f2d27b9ed5`.

Les chemins ci-dessous désignent le worktree conservé. Le [diff exact des cinq fichiers noyau](diff-noyau-partage.patch) est extrait de ces deux commits. Les empreintes de gel sont dans [noyau-gele.json](noyau-gele.json). Cette analyse ne modifie aucun fichier noyau.

| Chemin complet | Fonctions ou objet et justification |
|---|---|
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/exec-client/Cargo.lock` | Dépendance locale nova-system requise par la base actualisée |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/exec-client/src/io.rs` | Launch::read_stdin_partial, with_input_partial et aiguillage privé input ; méthodes historiques conservées |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/libraries/documentation.rs` | Catalogue OD et Page::render/version pour FR/EN |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/libraries/lib.rs` | Réexport du module od_documentation |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/libraries/od_documentation.rs` | Consultation pure réutilisant le parseur et les documents OD |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/libraries/process.rs` | Façade pipe_read_partial avec validation de capacité et de réponse, sans repli |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/od/src/args.rs` | Adaptation crate:: vers super:: pour réutiliser le module dans le catalogue, sans changement algorithmique |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/od/src/engine.rs` | Adaptation crate:: vers super:: pour réutiliser le module dans le catalogue, sans changement algorithmique |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/od/src/float.rs` | Adaptation crate:: vers super:: pour réutiliser le module dans le catalogue, sans changement algorithmique |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/shell/doc_options.rs` | answer : consultations OD avec priorités et statuts propres |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/components/shell/script.rs` | Engine : consultations OD avant sélection de capacités et accès P9 |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/LOT-PARTAGE.en.md` | Justification technique FR/EN et limites d’intégration MOE |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/LOT-PARTAGE.md` | Justification technique FR/EN et limites d’intégration MOE |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/build-loader-lab.sh` | Construction du chargeur QEMU sous verrou |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/fichiers-lot-partage.json` | Inventaire exhaustif du présent commit partagé et justification par fichier |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/loader-lab.py` | Réemploi de correctifs existants sur copie Limine de laboratoire |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/noyau-gele.json` | Empreintes des cinq sources noyau gelées |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/qemu-lab.py` | Images jetables, paramètres et contrôle des magasins firmware |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/qualification-docs.py` | Quatre profils documentaires, contrôle zéro écriture P9 |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/qualification-shared.py` | Suite IPC native deux ISA et géométries mémoire |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/livraison-od-0240/tests-shared.sh` | Orchestration des non-régressions hôte sous verrou |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/abi/generated/nova_abi.h` | Déclaration ou génération du nouveau sélecteur IPC_PIPE_READ=0x1003c ; ABI v1 existante préservée |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/abi/native.rs` | Déclaration ou génération du nouveau sélecteur IPC_PIPE_READ=0x1003c ; ABI v1 existante préservée |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/abi/native.rs.in` | Déclaration ou génération du nouveau sélecteur IPC_PIPE_READ=0x1003c ; ABI v1 existante préservée |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/abi/syscalls.toml` | Déclaration ou génération du nouveau sélecteur IPC_PIPE_READ=0x1003c ; ABI v1 existante préservée |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/docs/api-publiques/registre.csv` | Documentation et registre de l’extension proposée, qualification non définitive |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/docs/ipc-pipes-partiels.en.md` | Documentation et registre de l’extension proposée, qualification non définitive |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/docs/ipc-pipes-partiels.fr.md` | Documentation et registre de l’extension proposée, qualification non définitive |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/docs/registre-abi.md` | Documentation et registre de l’extension proposée, qualification non définitive |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/kernel/src/sched/process/ipc/pipe.rs` | Pipe.remainder : suffixe d’offre synchrone |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/kernel/src/sched/process/ipc/probes/contract.rs` | formats : préserver le sélecteur réservé 0x1002b |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/kernel/src/sched/process/ipc/probes/pipe.rs` | lifecycle, dword, partial_wire, read_prefix, partial : sondes natives positives/négatives |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/kernel/src/sched/process/ipc/traffic.rs` | Head, next_rank, head, check_wait, deliver, start_call : admission bornée et conservation ordonnée |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/kernel/src/sched/process/syscall.rs` | call : dispatch IPC_PIPE_READ |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/tests/abi_registre.py` | Non-régression des anciens appels, réservations et dispositions binaires |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/tests/documentation_catalogue.rs` | Catalogue, priorités OD, deux langues, absence de rôle statique |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/tests/ipc.py` | Remplacer le seul contrôle mémoire inadapté aux grandes RAM par check_memory |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/tests/ipc_memory.py` | Contrôle exact de restitution et des acquisitions, séparation de la pagination initiale |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/tests/ipc_memory_test.py` | Contre-exemples permanents de fuite, comptabilité, données manquantes et quotas |
| `/Users/thierry/SynologyDrive/Personnel/StudioProjects/OS-worktrees/od-natif-0240/novaOS/tests/pipe_partial_client.rs` | Façade réelle : capacités, sentinelles, réponses invalides, ancien contrat |

## Périmètre

40 fichiers : cinq sources noyau (trois de fonctionnement, deux de sondes), cinq fichiers ABI/registre généré, bibliothèques et routes documentaires, tests, bancs et documentation. La liste est contrôlée contre `git diff --name-only` du commit partagé. Aucun fichier NovaFS ou Ethernet ; aucune source nova-system propre modifiée.

L’ABI est étendue par un nouveau sélecteur. Préserver les anciennes valeurs et dispositions ne signifie pas que l’ABI reste identique : les anciens binaires conservent leurs entrées, mais un nouveau client qui invoque IPC_PIPE_READ a besoin d’un fournisseur prenant en charge cette extension. Cette publication de proposition ne vaut pas disponibilité native approuvée.

L’analyse de nécessité, les alternatives Ring 3, les impacts sur la mémoire, les performances, la sécurité, les autres clients et le démarrage sont détaillés dans [LOT-PARTAGE.md](LOT-PARTAGE.md).
