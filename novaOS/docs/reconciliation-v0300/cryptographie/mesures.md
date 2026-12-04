# Tailles, mémoire et coûts · Size, memory and cost

[Audit FR](README.md) · [EN](README.en.md) · [Profils et normes / Profiles and standards](profils.md)

## Témoin local · Local baseline

Le 4 décembre 2026, Darwin sur Apple Silicon, Rust 1.99.1 release, Dalek 2.2.0 sans options par défaut. [Mesure brute](mesure.txt) · [Versions](versions-mesure.txt) · [Programme](mesure.rs). Vecteur public [RFC 8032 §7.1](https://www.rfc-editor.org/rfc/rfc8032.html#section-7.1), message vide, refus du message modifié, préchauffage de 128 vérifications, puis 25 lots de 128 appels à `verify_strict`. Quantiles des moyennes entières de lot, rangs 13 et 24. RSS maximal du processus selon `/usr/bin/time -l`, bibliothèques et traduction éventuelle comprises selon la comptabilité Darwin. Les premiers essais de liaison directe ont échoué sur le profil de panique, le bitcode et la résolution de dépendance. Le témoin livré laisse Cargo lier les deux cibles dans un répertoire neuf. Les 23 triplets nom/version/empreinte du verrou temporaire sont inclus dans le verrou 5R.

On 4 December 2026, Darwin on Apple Silicon, Rust 1.99.1 release, Dalek 2.2.0 without default features. See raw data, versions and source above. Public RFC 8032 test 1, empty input, altered message rejected, 128 warm-up verifications, then 25 batches of 128 strict verifications. Quantiles of integer per-batch means at ranks 13 and 24. Darwin process maximum RSS includes whatever libraries and translation Darwin charges to the process. Early direct links failed on panic profile, bitcode and dependency resolution. Cargo links both targets in a fresh directory. All 23 package/version/hash triples in the reduced lock are in the 5R lock.

| Hôte / Host | p50 ns | p95 ns | RSS octets / bytes |
|---|---:|---:|---:|
| Darwin ARM64 natif / native | 30 805 | 31 447 | 1 982 464 |
| Darwin x86_64 Rosetta | 48 743 | 49 699 | 3 633 152 |

Depuis OS, réserve de 30 Gio et caches Rust hors ligne requis. From OS, retain 30 GiB free and use offline Rust caches. Requires both Darwin targets, Rosetta, Python 3.12 and a new destination.

```sh
sh novaOS/docs/reconciliation-v0300/cryptographie/mesurer.sh ../OS-build/mesure-ed25519
```

Mesures exploratoires du vérificateur classique. Ni durée de démarrage, ni performance Intel native, ni empreinte isolée de pile. Les deux architectures cibles NovaOS restent à mesurer avec le fournisseur sélectionné. / Exploratory classical verifier measurements. Boot time, native Intel performance, isolated stack and the selected provider on both NovaOS architectures remain unmeasured.

## Données externes · External data

Cycles publiés par PQ Code Package. Sources primaires [ML-KEM](https://pq-code-package.github.io/mlkem-native/dev/bench/) et [ML-DSA](https://pq-code-package.github.io/mldsa-native/dev/bench/). [Extrait numérique et commits exacts](cycles.json). Rejouer `python3 cycles.py mlkem-data.js mldsa-data.js` dans ce dossier sur les deux instantanés publics `data.js` correspondants. Le collecteur lit les chiffres sans exécuter le JavaScript et refuse une révision absente. Une série glissante peut perdre ces observations. Les modes sont ceux du fournisseur. Comparer uniquement à configuration égale.

Cycles published by PQ Code Package. See primary dashboards, numeric extract and pinned commits above. Run the command above here with the two dashboards' matching public `data.js` snapshots. Extraction reads numbers without executing JavaScript and fails if a revision is missing. Rolling series may lose these observations. Modes are upstream labels. Compare only like configurations.

| Machine et mode / Machine and mode | ML-KEM-768 génération, encapsulation, décapsulation / keygen, encaps, decaps | ML-DSA-65 génération, signature, vérification / keygen, sign, verify |
|---|---|---|
| Graviton3 AArch64 | 30520 / 32855 / 41563 | 118132 / 337535 / 116504 |
| Graviton3 no-opt | 64618 / 72161 / 87796 | 247781 / 797620 / 244698 |
| Xeon 6 c8i x86_64 | 17482 / 18780 / 25257 | 62576 / 203507 / 65232 |
| Xeon 6 c8i no-opt | 50960 / 59946 / 73215 | 168189 / 589662 / 171786 |

## Budget par opération · Per-operation sizing

Octets encodés selon [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final), [204](https://csrc.nist.gov/pubs/fips/204/final) et [TLS hybride](https://www.rfc-editor.org/rfc/rfc10024.html). Les mêmes tailles s'appliquent aux deux ISA. / Encoded bytes per those standards on both ISAs.

| Objet / Object | Octets / Bytes |
|---|---|
| ML-KEM-768 public / secret / encapsulé / secret partagé · public / private / ciphertext / shared secret | 1184 / 2400 / 1088 / 32 |
| ML-DSA-65 public / secret / signature | 1952 / 4032 / 3309 |
| Paire de signatures ML-DSA-65 + Ed25519 / two signatures | 3373 |
| Deux clés publiques / two public keys | 1984 |
| TLS X25519MLKEM768 client / serveur, sans enveloppe / server, payload only | 1216 / 1120 |

Clés publiques et signatures brutes occupent ensemble 5 357 octets si simultanément résidentes. Deux pages de 4 Kio sont alors nécessaires à partir d'une base alignée. À 64 vérifications simultanées sans partage, ces seuls objets occupent 342 848 octets avant arrondi. Ce scénario illustre un coût, sans fixer de plafond. Ajouter transcript, certificats, encodages, alignement, pile, temporaires du fournisseur, copies IPC et état des sessions. Pour N sessions, compter code et ancres partagés une fois puis additionner les pics privés effectivement concurrents. Préférer des lectures bornées et des espaces de travail loués à la demande, effacés avant restitution, avec quotas par titulaire. Une coupure de fragment ne doit jamais déclencher une signature sur des données incomplètes.

Mesurer au jalon de choix sur chaque cible `*-unknown-none` puis sur matériel autorisé. Chronométrer génération, accord, signature, refus, vérification, certificat et connexion complète à froid et à chaud, aux quantiles 50/95/99. Marquer la pile, instrumenter l'allocateur et les cartes de l'éditeur de liens pour isoler les maxima, la taille texte/données et les copies. Tester vérificateur précoce sans allocation implicite, faible RAM, concurrence, entrée maximale, saturation et annulation. Comparer chemin scalaire et accéléré. Vérifier ISA et sauvegarde du contexte SIMD par cœur, y compris après migration. Vérifier l'absence de dépendance flottante/SIMD non disponible avec les cibles noyau. Sans qualification, rester sur le chemin portable vérifié ou refuser. Aucun budget de pile PQ ni résultat de temps constant établi ici.

Public keys and raw signatures occupy 5,357 bytes if resident together, at least two 4 KiB pages when aligned. At 64 concurrent unshared verifications these objects alone take 342,848 bytes before rounding. This example imposes no limit. Add transcript, certificates, framing, alignment, stack, provider scratch, IPC copies and session state. Count shared code and trust anchors once plus simultaneous private peaks across N sessions. Prefer bounded reads and demand-allocated workspace cleared before reuse with per-holder quotas. Never sign a partial message at a fragment boundary.

At provider selection measure each `*-unknown-none` target and subsequently authorised hardware. Time generation, agreement, signing, denial, verification, certificates and full cold/warm connections at p50/95/99. Use stack watermarks, allocator instrumentation and link maps for peaks, code/data and copies. Exercise early verification without implicit allocation, low memory, concurrency, maximum inputs, exhaustion and cancellation. Compare scalar and accelerated paths. Check per-core ISA and SIMD context preservation including migration. Exclude unsupported FP/SIMD on kernel targets. Use only qualified portable paths or deny. PQ stack and constant-time behaviour remain unqualified.
