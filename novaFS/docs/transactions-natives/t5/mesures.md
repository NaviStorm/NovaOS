# T5 · Mesures / Measurements

La référence historique est la sauvegarde dans un nom libre, après insertion de `X` au début d’un document de 4 194 304 octets. Le document source et les 4 194 305 octets du résultat sont relus hors invité. La durée murale additionne transfert avant confirmation et publication jusqu’au retour, en excluant l’attente de l’opérateur. Les originaux 6F indiquaient 1 032,936 ms sur Q35 et 1 169,859 ms sur ArmVirt. La comparaison ci-dessous utilise le même scénario sur la base T4 et sur T5.

The historical vi save inserts one byte at the beginning of an existing 4 MiB document and saves it under a free name. The stopped image supplies both exact file contents. Wall time includes the actual transfer and confirmed publication on either side of the operator prompt. Five independent exclusive boots of each build per cell were interleaved in alternating order. The UTF-8 fixture contains 128-byte ASCII lines. Compression, frequently edited binary content and other edit patterns require their own measurements. The observed extrema describe this sample. Population tail latency is unqualified.

| Machine | Secteur / sector (B) | T4 médiane / median (ms) | T5 médiane / median (ms) | T5 min–max (ms) | T5 Mio/s · MiB/s | Objectifs / passes |
|---|---:|---:|---:|---:|---:|---:|
| ArmVirt | 512 | 1217.610 | 417.524 | 409.995–462.908 | 9.580 | 5/5 |
| ArmVirt | 4096 | 1179.008 | 408.160 | 404.317–444.487 | 9.800 | 5/5 |
| Q35 | 512 | 1094.129 | 453.958 | 448.176–479.476 | 8.811 | 5/5 |
| Q35 | 4096 | 1099.506 | 458.506 | 451.159–493.257 | 8.724 | 5/5 |

Le cycle initial de huit démarrages est conservé hors statistiques. Un contrôle local d’archive chevauchait le début du cycle. La décision d’exclure le cycle entier a été enregistrée avant les séries suivantes. Les statistiques utilisent les cycles 2 à 6. / The entire first eight-boot cycle is preserved outside the official statistics because an archive scan overlapped its start. The replacement cycle was specified before subsequent results were available.

## Frontières et charge / Boundaries and traffic

| Sauvegarde seule / save only | T4 | T5 |
|---|---:|---:|
| vi ↔ nsh | 36 | 4 |
| nsh ↔ NovaFS | 122 | 8 |
| NovaFS ↔ relais | 2818–2819 | 25 |
| Relais ↔ pilote bloc | 2818–2819 | 25 |
| Total synchrone / synchronous | 5794–5796 | 62 |
| Transferts de capacités acquittés compris / including acknowledged grants | 5796–5798 | 64 |
| Pilote → périphérique · lectures / device reads | 1239–1240 | 1041 |
| Écritures / writes | 1445 | 1048 |
| Barrières / flush completions | 134 | 2 |
| PUT réussis / successful | 2684–2685 | 2095 |
| TAKE réussis / successful | 2684–2685 | 2095 |
| Reprises PUT / put retries | non instrumenté / unmeasured | 2034–2043 |
| Reprises TAKE / take retries | non instrumenté / unmeasured | 2034–2044 |
| Dépôts asynchrones / asynchronous deposits | 58–72 | 18–28 |

Les plages de compteurs ci-dessus conservent les variations par démarrage. Chaque différence de lecture est rapprochée des deux échanges de contrôle correspondants dans la même trace. / Counter ranges include observed boot-to-boot variation. The oracle reconciles each device operation with the actual messages on its two lower boundaries.

Les cinq contrôles de groupe T5 portent sur 1 024 lectures et 1 047 écritures. Chaque page utilise la boîte de 4 Kio et atteint le portail du pilote. Les reprises de boîte, les attentes de crédit et les opérations physiques sont donc essentielles à l’interprétation du seuil IPC. Les 64 échanges comprennent deux dons acquittés. Une paire de PUT/TAKE complète le transfert d’une page dans un seul sens. Le relais compte ses propres requêtes/réponses.

Five grouped controls cover 1,024 reads and 1,047 writes. The driver still validates and completes each device operation. The 64 figure counts synchronous control requests and two acknowledged capability transfers. The separate mailbox counters expose successful one-way page transfers and failed attempts before the slot became available. Counting every kernel entry or cross-process dependency gives a larger number.

## Transaction explicite / Explicit transaction

| Machine | Secteur (B) | Client ↔ NovaFS | NovaFS ↔ relais | WRITE_FROM | PREPARE | COMMIT | Autres / other | Lectures, écritures, FLUSH / device pages and barriers |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| ArmVirt | 512 | 11 | 26 | 18 | 0 | 6 | 2 | 1042, 1047, 2 |
| ArmVirt | 4096 | 11 | 26 | 18 | 0 | 6 | 2 | 1042, 1047, 2 |
| Q35 | 512 | 11 | 26 | 18 | 0 | 6 | 2 | 1042, 1047, 2 |
| Q35 | 4096 | 11 | 26 | 18 | 0 | 6 | 2 | 1042, 1047, 2 |

La sonde suit un seul titulaire et ticket, de ID_NEW à la première réponse COMMITTED, y compris la répétition de WRITE_FROM. L’ouverture des handles, HELLO, le second COMMIT et la consultation du reçu se trouvent hors de cette fenêtre. Une première implémentation mesurée dépensait 1 048 échanges NovaFS/relais, dont 1 040 pour WRITE_FROM. Elle lisait la source une page à la fois. Le changement suivant regroupe les lectures d’une source encore identique à la génération publiée. Les deux FLUSH subsistent. Les contrôles détaillés relais/pilote de la sauvegarde vi ont leur propre sonde.

A separate service probe attributes work to the same ticket from ID_NEW through the first confirmed commit, including the duplicate WRITE_FROM. Opening handles, negotiation and later receipt reconciliation are outside this window. The intermediate ungrouped source incurred 1,048 block-service round trips, including 1,040 in WRITE_FROM. A private change to the source keeps transaction-local read semantics. The full lower actor matrix was instrumented on the vi workload.

## Mémoire et CPU / Heap and CPU

| Hôte Darwin / host | Secteur (B) | Tas de préparation, pic / incremental peak (B) | Plan retenu / retained (B) | Préparation mur / CPU (ms) | Publication mur / CPU (ms) |
|---|---:|---:|---:|---:|---:|
| aarch64 | 512 | 4370864 | 4370768 | 11.967 / 11.968 | 21.129 / 5.182 |
| aarch64 | 4096 | 4370864 | 4370768 | 11.721 / 11.716 | 22.550 / 5.340 |
| x86_64 | 512 | 4387200 | 4387104 | 18.644 / 18.651 | 20.607 / 4.850 |
| x86_64 | 4096 | 4387200 | 4387104 | 18.690 / 18.697 | 21.441 / 4.916 |

Médianes de cinq processus par hôte et géométrie, sur fichier synthétique. Le compteur porte sur le tas supplémentaire du moteur pendant la préparation. Le tampon de 4 Mio fourni par l’application est déjà alloué au départ. Le cas hôte précrée les deux fichiers et utilise 1 025 pages de données et 20 pages de métadonnées. La fixture qui crée également un nom pendant le lot mesure 21 pages de métadonnées. Sur le service invité, la copie depuis un fichier publié emploie aussi une fenêtre réutilisable d’au plus 2 Mio et ses deux listes de références. Les plans d’autres transactions peuvent être évincés sous contrôle de l’autorité. L’éditeur du banc rapporte 352, 416 et 480 Kio aux trois points de sa télémétrie.

Host heap increments exclude the caller-owned input, fixture and file cache already present before preparation. CPU values measure the host thread. The 1,025 data pages include the second file. Metadata cost depends on whether its name already exists. The guest source-copy window can add up to 2 MiB plus its reference lists to the retained destination plan. Emulator RSS and CPU below are peak host process samples over the whole boot. They include firmware, kernel and other actors.

| Machine | Secteur (B) | RSS QEMU T4 / T5 (Kio) | Pic CPU hôte T4 / T5 (%) |
|---|---:|---:|---:|
| ArmVirt | 512 | 365168 / 365120 | 108.5 / 105.7 |
| ArmVirt | 4096 | 365248 / 365168 | 106.7 / 105.3 |
| Q35 | 512 | 231776 / 233504 | 104.1 / 104.7 |
| Q35 | 4096 | 232768 / 233712 | 103.9 / 104.9 |

## Commande cp par clavier USB / Existing HID cp

| Machine | Secteur (B) | Temps / time (ms) | Mio/s · MiB/s | Lectures / reads | Écritures / writes | FLUSH |
|---|---:|---:|---:|---:|---:|---:|
| ArmVirt | 512 | 18756.563 | 0.2133 | 2761 | 4321 | 1030 |
| ArmVirt | 4096 | 18371.053 | 0.2177 | 2761 | 4321 | 1030 |
| Q35 | 512 | 16213.170 | 0.2467 | 2761 | 4321 | 1030 |
| Q35 | 4096 | 16295.852 | 0.2455 | 2761 | 4321 | 1030 |

Une observation exclusive par cellule. Cette commande garde le protocole historique de copie et son coût. Le seuil de sauvegarde de vi et la transaction multifichier portent sur d’autres parcours. / One exclusive boot per cell for HID cp. It still uses its historical command path. Its timings are reported independently from the editor save and the explicit transaction.
