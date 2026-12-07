# Secours par photographies fixes / Still photo fallback

[FR](README.md) · [EN](README.en.md) · [Mesures détaillées](mesures-qr.json) · [Source de rendu](../../../kernel/src/console/optique.rs) · [Lecteur macOS](../../../boot/collecte-pci/lire-qr.swift)

## Procédure opérateur

Aucune nouvelle autorisation physique dans ce dossier. L'export automatique NOVALOGS a priorité quand le profil dispose réellement du bail. Sur l'image passive, choisir la **deuxième entrée** dans Limine pour récupérer le relevé complet. La première reste la synthèse STANDARD. La troisième force le transport brut. Chaque démarrage produit une acquisition indépendante.

1. Attendre le verdict en bas de l'écran. Tous les symboles restent fixes jusqu'à l'extinction. Photographier la planche de face, sans reflets, en gardant les marges blanches. Si nécessaire, photographier chaque symbole séparément avant d'éteindre. Conserver aussi le verdict. Plus aucune vidéo requise.
2. Pour un numéro manquant, compter à partir de 1, de gauche à droite puis de haut en bas. Ajouter cette photo et relire l'ensemble dans n'importe quel ordre. Ne jamais mélanger les démarrages. Le lecteur tolère les doublons identiques et refuse les contradictions.
3. Sur le Mac, utiliser depuis la racine du dépôt la commande ci-dessous avec un **nouveau** nom de sortie privé et les seules photos de cette acquisition. Le lecteur utilise les outils Swift Apple, Vision, Python 3 et libzstd pour le mode compressé. Il ne télécharge rien. Les fichiers privés doivent rester hors Git.

```sh
sh novaOS/boot/collecte-pci/lire-photos.sh "$HOME/Downloads/releve-nova.json" "$HOME/Downloads/planche.jpg"
```

La commande affiche le SHA-256 et restitue un JSON réversible. Pour retrouver les octets, utiliser la commande ci-dessous. Vérifier la présence du bilan natif, le nombre de fonctions, les retraits, chaque refus et chaque DRHD, notamment FED91000. Une erreur ou une annexe absente interdit de déclarer le relevé complet.

```sh
python3 -B novaOS/boot/collecte-pci/relire.py "$HOME/Downloads/releve-nova.bin" --depuis-json "$HOME/Downloads/releve-nova.json"
```

Il n'y a aucun clavier autorisé après la remise dans ce profil. Les pages sont donc simultanées. Les deux relevés compressés tiennent sur une planche aux trois résolutions testées. Si aucune grille ne contient **tout** le flux à deux pixels entiers par module ou davantage, le noyau signale le refus et conserve la synthèse. Pas de pagination clavier pour ce cas extrême. La troisième entrée est utile sans libzstd ou pour diagnostiquer le codec, si la surface suffit. Ne pas tenter de rassembler des fragments de démarrages différents.

## Operator procedure

No physical operation is authorized here. Automatic NOVALOGS takes precedence where a real lease is available. On the passive image select the **second Limine entry** for the complete record. Entry one remains the STANDARD summary. Entry three forces uncompressed transport. Each boot is independent.

1. Wait for the bottom verdict. The whole sheet stays visible until power-off. Take a straight, glare-free photograph including white margins. Photograph individual symbols before shutdown if necessary. Keep the verdict as well. Video is unnecessary.
2. Count from one, left to right, then top to bottom. Supply missing photographs together with the others in any order. Identical duplicates are safe. Contradictions and mixed acquisitions fail.
3. Run the first command above from the repository root on the Mac. Give a new private output name and only photos from this acquisition. Apple Swift tools, Vision, Python 3 and libzstd for compressed data are needed. No download occurs. Keep private files outside Git. The command prints the digest and produces reversible JSON. The second command recovers the bytes. Check the native summary, functions, unmaps, refusals and all DRHDs, especially FED91000. Missing native data or errors preclude a complete result.

No post-handoff keyboard is authorized. Pages are displayed simultaneously. Both compressed records fit on one sheet at all three tested sizes. If no layout fits the entire stream with at least two physical pixels per module, the kernel reports refusal and retains the summary. There is no keyboard paging in that extreme case. The third entry works without libzstd if space permits. Never join different boots.

## Mesures / Measurements

Relevés réels rejoués, rendu simulé 1920 × 1080. Les codes sont au niveau M. Temps hôte indicatifs. Chaque cellule donne MSI puis Dynabook. Real payloads, simulated Full HD output, error correction M. Indicative host timings. Each cell lists MSI then Dynabook.

| Transport | Octets / bytes | Part restante / retained | QR | Encodage µs / encode | Décodage µs / decode | Planche PNG ms / read |
|---|---:|---:|---:|---:|---:|---:|
| Historique / legacy NVP1 | 13 992 / 17 422 | 100 % | 30 / 37 | — | — | — |
| Zstandard Fastest | 3 169 / 3 565 | 22,65 / 20,46 % | 2 / 2 | 87 / 101 | 39 / 38 | 126 / 130 |
| DEFLATE brut / raw, niveau 6 | 2 196 / 2 447 | 15,69 / 14,05 % | 2 / 2 | 129 / 164 | 6 / 8 | 134 / 139 |
| LZ4 bloc / block | 3 696 / 4 026 | 26,42 / 23,11 % | 3 / 3 | 7 / 8 | 3 / 3 | 221 / 163 |
| NVP2 brut / plain | 13 992 / 17 422 | 100 % | 18 / 22 | — | — | 266 / 315 |

Les [essais](../../../boot/collecte-pci/mesurer_photos.py) comparent les trois codecs sur les mêmes octets. DEFLATE et LZ4 sont encapsulés en données brutes dans le banc seulement, puis décompressés hors noyau. Les dimensions testées sont 1920 × 1080, 1366 × 768 et 1024 × 768 avec 36 lignes de pixels réservées. Trois lectures par couple mesurent la planche PNG, la planche JPEG et les symboles JPEG individuels (75 %, flou 0,45, qualité 80). Chaque codec compressé restitue les octets exacts dans 18/18 lectures. Ce sont des cas déterministes corrélés. Le brut passe 4/9 lectures réalisables et trois grilles sur six refusent faute de place. Voir le détail des pages manquantes. Aucune estimation de fiabilité d'une caméra réelle.

L'encodage Rust mesure la moyenne de 100 préparations avec SHA et choix de grille. Les comparateurs et le décodage utilisent la médiane de 100 appels hôtes avec leurs interfaces respectives. Lecture Vision mesurée une fois avec lancement du processus. Rendu des modules Zstandard autour de 8 ms. Ces durées ne prédisent pas celles du noyau. DEFLATE réduit davantage les octets mais donne ici autant de photos que Zstandard. LZ4 privilégie la vitesse. Nous retenons Zstandard pour les deux codes fixes sur les deux machines, la relecture exacte et l'encodeur Rust sans système hôte sous MIT. Aucun deuxième décompresseur embarqué.

The linked harness compares identical inputs. DEFLATE and LZ4 travel as plain test data and are decompressed outside the kernel. The three sizes above reserve 36 pixel rows. Each pair is read as a full PNG, full JPEG and separate JPEG symbols (75%, blur 0.45, quality 80). Each compressed codec returns exact bytes in 18/18 correlated deterministic cases. Raw transport passes 4/9 feasible reads, with three of six layouts too large. Missing indexes are recorded. Real camera reliability remains unknown.

Rust encoding is the mean of 100 complete preparations including SHA and layout. Comparator and decoding times are medians of 100 host calls with different bindings. Single Vision times include process startup. Rendering Zstandard modules took about 8 ms. Guest times remain unmeasured. DEFLATE saves more bytes at the same photo count. LZ4 favors speed. Zstandard provides two fixed symbols per machine, exact recovery and an MIT Rust encoder without an OS dependency. No second decoder ships in the kernel.

## Format et garde / Format and safeguards

NVP2 utilise le segment QR **Byte** directement. L'hexadécimal sert uniquement au tuyau local Swift vers Python. [Vision](https://developer.apple.com/documentation/vision/vnbarcodeobservation/payloaddata) fournit les octets, avec relecture du segment corrigé si nécessaire. Le lecteur tente aussi des recadrages. Une planche n'est acceptée qu'après reconstruction et SHA-256 intégral. Le [lecteur historique](../../../boot/collecte-pci/relire.py) conserve NVP1 hexadécimal, 480 octets par page.

NVP2 uses a binary Byte segment directly. Hex is confined to local Swift-to-Python transport. Vision provides the bytes with a fallback to the corrected segment. Local crops improve dense-sheet detection. Reassembly and whole-message SHA-256 are mandatory. Legacy hexadecimal NVP1 with 480-byte pages remains readable.

| Octets / bytes | Sens / meaning |
|---|---|
| 0–3 | ASCII NVP2 |
| 4, 5 | 0 brut / plain, 1 Zstd. Réservé / reserved = 0 |
| 6–11 | u16 index depuis zéro / zero-based index, total, charge / stride |
| 12–19 | u32 longueur transportée puis originale / transmitted then original length |
| 20–51 | SHA-256 du binaire original / original binary |
| 52… | fragment exact / exact chunk |

Entiers réseau. Taille de fragment parmi 800, 1 200, 1 800 et 2 250 selon la capacité QR et la grille. Taille totale limitée par le contrat NVPCID01 à 1 Mio + 16. L'encodeur [ruzstd 0.9.1](https://docs.rs/ruzstd/0.9.1/ruzstd/encoding/index.html) sans fonctions par défaut emploie la fenêtre Fastest de 128 Kio, sans dictionnaire. Le brut reste disponible et automatique sans gain. Les allocations du codec dépendent de l'entrée bornée et de ses tables internes. Pas de garantie de reprise sur épuisement global du tas noyau. Le lecteur borne les lignes, les index, le volume cumulé et la sortie avant décompression. Une seule [trame Zstandard](https://www.rfc-editor.org/rfc/rfc8878.html), sans dictionnaire, sans suffixe, taille et SHA exacts. Contrôle d'intégrité sans authentification de provenance.

Network byte order. Payload strides are 800, 1,200, 1,800 or 2,250 according to QR capacity and layout. The NVPCID01 contract bounds the record at 1 MiB + 16. The linked encoder disables default features and uses a 128 KiB Fastest window without dictionaries. Plain mode is selectable and automatic when compression saves nothing. Codec allocations depend on bounded input and internal tables. Global kernel heap exhaustion may still be fatal. The reader bounds lines, indexes, accumulated data and output before decompression. It accepts one dictionary-free Zstandard frame with no trailing bytes and checks exact length and SHA. This provides integrity without source authentication.
