# Qualification élargie des E/S groupées — 13 novembre 2026

**Décision proposée : garder le prototype désactivé et hors de main.** La préparation CoW groupée sait publier un nouveau fichier après une insertion ASCII en tête. Elle ne couvre pas les éditions générales, peut refuser un texte UTF-8 valide et ne garantit pas la seconde sur le profil UTM qualifié. Les résultats ci-dessous portent sur la branche expérimentale issue de `84721b29c38c365e94b55aaa652899dd649ec9c2`. NovaOS livré reste v0.16.5 et NovaFS v0.9.13 P9. [Audit et mesures antérieurs](es-v0.16.6.md) · [Mesures par exécution](validation/es-v0.16.6-elargie.json)

La campagne suivante étend la préparation aux éditions quelconques et au prêt multipage immuable. Les chiffres de cette page restent ceux du premier prototype. [Qualification des plages et du prêt multipage](es-v0.16.6-plages.md)

## Mesure de sauvegarde

Mac ARM64, macOS 27.2 (26B123). QEMU direct 11.1.3, TCG, un vCPU, 256 Mio, disque VirtIO brut en writeback ; application UTM 5.0.8, moteur 10.0.12, Cortex-A72 émulé, 256 Mio, QCOW2, GICv3 sans ITS, TPM CRB et IOMMU sans bypass. L’application UTM a importé et démarré **une nouvelle VM par essai** ; son port série PTY dessert le véritable nsh et le véritable vi. Le firmware privé, les deux GPT, le GUID de la partition et les identités P9 sont contrôlés. Seule la fixture du système jetable active le profil expérimental 42. Il n'est pas nécessaire de réinstaller ni de modifier une VM personnelle.

La source a 4 194 304 octets, 32 768 lignes ASCII/LF et un repère au milieu. La destination est un **nom libre**, expressément confirmé. Le temps mural commence après l'entrée en mode commande, à l'envoi de `w copie`, et finit au message de succès ; OUI est envoyé dès la demande. Recherche, déplacement G, édition, redémarrage et vérification ne sont pas chronométrés. La décision de refus du volume presque plein a aussi été mesurée en ms. Le JSON sépare l'acquittement de F2, le retour au client et les lectures/écritures physiques lorsque la sonde le permet. Une erreur n'est jamais chronométrée comme une sauvegarde réussie. La fenêtre IPC va de BEGIN au retour de SAVE, pas du démarrage à la fermeture de la VM. Les échanges entre processus et le total conservateur (avec les créations et fermetures locales : quatre, ou cinq sur un essai fragmenté) sont indiqués séparément. Les soumissions locales au portail (réservation, copie, position, soumission, fin) sont ventilées dans les mesures instrumentées. Aucun PUT/TAKE ni appel local au portail n'est présenté comme un aller-retour entre processus.

**QEMU direct.** Temps muraux hors sonde (ms), un essai indépendant par cellule. Les IPC de la dernière colonne sont mesurés avec la sonde sur un autre démarrage, même géométrie et mêmes opérations. Les deux générations sont contrôlées par `verify`, puis les octets de la génération active par `salvage`. Source, destination et fichier tiers des volumes fragmentés/saturés ont chacun leur oracle.

| Édition de 4 Mio | AArch64/512 | AArch64/4096 | x86_64/512 | x86_64/4096 | IPC / avec contrôles |
|---|---:|---:|---:|---:|---:|
| Insertion en tête | 271,457 | 255,044 | 271,597 | 268,693 | 54 / 58 |
| En tête après G/gg (référence) | 282,274 | 274,684 | 265,393 | 262,260 | 59 / 63 |
| En tête, fichier fragmenté | 458,903 | 356,036 | 397,640 | 385,413 | 54 / 58–59 |
| Substitution UTF-8 au milieu | 3 783,125 | 3 877,890 | 3 263,779 | 3 108,932 | 52 303 / 52 307 |
| Insertion en fin | 3 847,950 | 3 580,044 | 3 216,090 | 3 046,510 | 52 330 / 52 334 |
| Trois endroits | 3 704,218 | 3 507,428 | 3 256,797 | 3 012,336 | 52 330 / 52 334 |
| Volume presque plein (temps de refus) | 76,611 | 71,161 | 59,885 | 69,262 | non mesuré |

La fragmentation est construite en alternant les allocations de deux fichiers : le moteur compte **983 extents** pour la source contre **128** dans l'image de référence. Le nombre d'extents décrit les enregistrements P9 ; ce n'est pas un nombre de requêtes VirtIO. Les pages d'un lot de 128 au maximum peuvent cibler des adresses distinctes. Le cas de saturation laisse **145 blocs sur 1 280** libres (580 Kio), insuffisants pour une candidate de 1 025 pages. Le remplissage s'arrête aussi si le moteur refuse le prochain lot de 64 Kio pour préserver sa réserve. La sauvegarde refuse avant publication. Les générations 71/72 deviennent 72/73, **exactement comme dans la VM témoin** qui ouvre la même source, l'édite en mémoire et quitte sans écrire. Le contenu du tiers et de la source est intact ; aucune copie n'apparaît. L'avance des générations au montage/à la lecture n'est pas une preuve de publication.

**Pourquoi l'édition générale dépasse les seuils.** Au milieu, deux octets sont remplacés par `é`. En fin, trois octets sont ajoutés ; le cas multiple combine substitution au milieu et insertions aux deux extrémités. Les sorties relues sont exactes. Le courtier ne reconnaît comme plan groupé qu'un octet ASCII graphique suivi du préfixe source non modifié, avec un suffixe encore paginé. Les autres cas rendent le texte à nsh, qui écrit la candidate par lots de 64 Kio via des fragments de 88 octets. Au milieu : **1 027** échanges vi/nsh, **47 752** nsh/moteur, **1 761** sur chacune des deux liaisons bloc, 2 dons et **132 FLUSH**. En fin et en plusieurs endroits : **1 028**, **47 754**, **1 773** par liaison, 2 dons et **134 FLUSH**. En tête sans parcours : respectivement **5**, **7**, **20**, **20**, 2 dons et **2 FLUSH**. Sur 4096, les médianes v0.16.5 publiées étaient de 37,15 s (AArch64) et 33,42 s (x86_64). Pour la référence comparable avec parcours G/gg, l’étape intermédiaire mesurait **5 796 échanges** avant mise en place de la file ; les résultats du banc à cinq processus Darwin (2 777 → 45) ont un périmètre différent.

## Application UTM : résultat et persistance

| Profil | Secteur | Trois temps hors sonde (ms) | Médiane (ms) | Sous 1 s | Temps avec sonde (ms) | IPC / avec contrôles |
|---|---:|---|---:|---:|---:|---:|
| Sans parcours | 512 | 1 444,302 · 426,780 · 238,742 | 426,780 | 2/3 | 1 031,363 | 54 / 58 |
| Sans parcours | 4096 | 253,221 · 250,524 · 244,592 | 250,524 | 3/3 | 2 525,993 | 54 / 58 |
| G/gg préalable | 512 | 261,178 · 1 492,316 · 2 065,129 | 1 492,316 | 1/3 | 248,671 | 59 / 63 |
| G/gg préalable | 4096 | 1 457,342 · 1 974,520 · 1 164,595 | 1 457,342 | 0/3 | 1 379,637 | 59 / 63 |

Deux témoins indexés, lancés après la fin des autres régressions et avant la nouvelle série d’éditions, prennent encore **1 233,781 et 1 145,233 ms** (512/4096). Le temps machine des autres applications macOS n’est pas contrôlé. Même sans autre banc de cette campagne, la limite d’une seconde est dépassée.

Les éditions générales ont également été exécutées dans l’application, hors sonde, avec le même oracle octet par octet après redémarrage. Les compteurs IPC de ces éditions sont ceux du banc instrumenté QEMU direct, pas une mesure IPC QCOW2.

| Édition UTM | 512 (ms) | 4096 (ms) | Pic cadres 512 / 4096 |
|---|---:|---:|---:|
| Milieu | 23 037,385 | 36 374,680 | 5047 / 5047 |
| Fin | 17 134,852 | 15 203,365 | 7115 / 7115 |
| Plusieurs endroits | 14 708,683 | 14 903,390 | 7115 / 7115 |

Chaque mesure hors sonde correspond à une nouvelle image. Chaque image a ensuite redémarré sans support d'installation ; vi a rouvert la copie. Après export du QCOW2 à froid, un lecteur indépendant a validé la GPT, les générations et les **4 194 305 octets** de la destination ainsi que la source inchangée. Pour l’insertion en tête, le pic du compteur de session est de **687 cadres** sans parcours préalable, **943 cadres** avec parcours. L'arrêt forcé de la VM, après restitution des services, n'est pas une coupure électrique du Mac.

Sur UTM/4096 avec index, le passage instrumenté prend **1 379,637 ms** : **1 294,414 ms** jusqu'à la préparation des données, **10,573 ms** pour les métadonnées et F1, **2,129 ms** pour l'ancre et F2 ; la persistance promise par le backend est acquise à **1 307,577 ms**. Sur UTM/512 avec index, elle l'est à **235,537 ms**. Sans index, les mesures instrumentées correspondantes sont 961,298 et 2 421,043 ms (512 puis 4096). Le compte d'échanges reste stable. L'écart temporel se situe principalement avant F1 ; le regroupement réduit les IPC mais le pilote soumet encore plus de 2 000 E/S de page. Le banc ne sépare pas le service de l'hôte, la planification TCG, la journalisation du profil UTM et le coût du QCOW2. La charge n'était pas exclusive et les caches hôte n'ont pas été purgés. Une attribution plus précise demanderait une campagne contrôlée ; aucun dépassement n'a été écarté.

## Sécurité, coupures et compatibilité

- **64 arrêts QEMU**, soit 8 points × 2 tailles × 2 architectures × 2 géométries, avec remontage normal dans une nouvelle VM et comparaison complète avant et après celui-ci. Sources de 524 416 octets (frontière de lot) et 4 194 304 octets (référence). Pendant les pages, après retrait, avant le lot F1, pendant son FLUSH, après F1 et avant le lot F2 : source intacte, destination absente. Pendant le FLUSH de F2 : la nouvelle destination est intégralement lisible sur ce backend, sans acquittement client ; le banc accepte aussi l'ancienne génération intacte à ce point. Après F2 : destination complète obligatoire. Pour les arrêts en vol, `blkdebug` suspend `flush_to_disk` ; QMP exige le retour de `wait_break`. L'arrêt avant un lot précède ses écritures de métadonnées ou d'ancre ; ne pas le confondre avec une suspension entre ces écritures et leur FLUSH. La simulation ci-dessous exerce ces frontières internes.
- **468 injections simulées** du nouveau chemin : par architecture et secteur, 39 frontières × 3 politiques de persistance, 105 anciens états, 9 nouveaux états, 3 refus de montage. Une ancre déchirée ambiguë demeure un refus explicite. Après acquittement et coupure simulée, relecture complète de la nouvelle génération. Aucun état mixte observé. Le support entier, ses caches et son alimentation n'ont pas été physiquement coupés.
- **Révocation et concurrents.** Sur Darwin : deux commandes en attente, retrait en transaction, deux écrivains concurrents vers le même nom, source modifiée, supprimée puis remplacée sous le même nom ; la nouvelle identité et le contenu du tiers survivent au remontage. Dans les invités : retrait après admission d'une page avant consommation du descripteur de complétion, refus de retirer immédiatement, acquittement après complétion et absence de kick supplémentaire. Le vrai courtier détecte la modification via un autre handle, le retrait du nom ouvert est refusé et le renommage suivi d'une recréation ne transfère aucun droit sur le tiers. Le tampon local reste modifié ; les destinations refusées restent absentes sur disque. Les anciens lecteurs restent fonctionnels. Aucun nouveau droit de remplacement, aucun changement P9, aucun PC1.
- **Incompatibilité fonctionnelle reproductible.** Avec la voie historique, la source `bords` (caractère UTF-8 et CRLF à cheval sur les fenêtres) peut être publiée. En profil groupé, l'insertion ASCII en tête déclenche le chemin accéléré ; la validation ultérieure de la source y refuse tout octet hors ASCII/LF/tabulation. Sur les quatre couples, message « argument invalide », tampon conservé, source exacte et destination absente. Le refus protège les données mais perd une fonction de l'ancienne interface dans ce profil. Le test de conflits exerce aussi trois cas avant ce contrôle. Une tentative complémentaire avec l'ancienne fixture de tests de trames v0.16.5 s'est arrêtée au cas `bords` avec « publication incertaine » ; cette fixture modifie les requêtes COPY_RANGE et ne mesure pas le prototype courant. Les oracles de compatibilité cités ici utilisent des binaires séparés et des images neuves.
- **Correction du banc invité.** La fixture liait par erreur le client historique `storage/fileclient` et le nouveau pilote avec le même script à pile de 16 Kio. Les deux clients x86_64 du scénario de namespace faisaient une faute en écriture à `0x3fffffff9d48`. Le témoin sans fixture passait. Le client historique retrouve son script ELF à 256 Kio ; seul le pilote de la file conserve les 16 Kio. Les suites namespace corrigées passent sur les deux architectures et géométries. Aucun quota du noyau n'a été augmenté.

## Mémoire

Maxima **échantillonnés** en Kio des pages privées et de pile. Ordre des valeurs : vi / nsh / moteur NovaFS. Le pic de cadres alloués par le noyau couvre **la session**, pas la seule sauvegarde ; un cadre fait 4 Kio. Ces maxima ne sont pas des allocations simultanées additionnables.

| Cas QEMU / 4096 | AArch64, Kio | x86_64, Kio | Pic de cadres AArch64 / x86_64 |
|---|---:|---:|---:|
| Insertion en tête, sans parcours | 380 / 460 / 1 224 | 384 / 476 / 1 248 | 706 / 717 |
| En tête, source fragmentée | 380 / 460 / 1 544 | 384 / 476 / 1 568 | 786 / 797 |
| Modification au milieu | 8 636 / 9 100 / 1 736 | 8 640 / 9 116 / 1 760 | 5 066 / 5 077 |
| Fin ou plusieurs endroits | 8 636 / 17 356 / 1 736 | 8 640 / 17 372 / 1 760 | 7 134 / 7 145 |

Le pic d'une édition générale atteint environ 28 Mio de cadres pour la session x86_64. Les copies du texte et les allocations de vi et nsh sont visibles dans le profil historique. Le moteur groupé maintient au plus 128 pages par lot de données. Sur le banc Darwin mesuré, 14 341 allocations du moteur contre 33 934 pour la référence et deux barrières contre 138 ; le JSON distingue chaque répétition et le pic du tas moteur du pic résident invité.

## Régressions et périmètre non exécuté

- 25 démarrages par architecture. Chaque invité a en outre exécuté 24 groupes bloc (dont EIO et retrait), ELF, cycle de vie et IPC, courses IPC, fichiers et noms, quatre profils CLI, nsh, scripts, terminal, vi, écran, grands fichiers, sept tests mémoire de vi et trois tests de progression de montage. Voir le bilan par architecture dans le JSON. Le défaut de pile du premier passage et le résultat de la contre-épreuve y sont distingués. Les essais ABI/RAM à 128 et 256 Mio passent ; à **64 Mio**, les deux amorçages s'arrêtent **avant le noyau** (minimum de mémoire du firmware AArch64, allocateur haut du chargeur x86_64). L'endurance courte du démarrage est incluse ; le stress optionnel de deux heures n'a pas été exécuté.
- Darwin ARM64 natif et x86_64 sous Rosetta : **196 standards, 197 instrumentés**, six ignorés dans chaque suite ; **1 000 000** d'opérations différentielles et **2 304 injections historiques** des ancres **par architecture**. Migration, snapshots, clones, chiffrement et compression restent couverts par les suites NovaFS ; quatre échanges P9 croisés entre lecteurs actuels et historiques. Les injections propres au prototype sont comptées à part.
- Le moteur d'UTM a rejoué les **11 profils DMA/GICv3** et les **23 profils DMA séquentielle** avec leurs noyaux et firmwares de qualification. Ils vérifient les protections historiques ; les démarrages de l'application UTM décrits plus haut ont, eux, utilisé le noyau système du prototype.
- Pas de banc de coupure électrique du Mac, pas de revendication sur les caches ou la survie physique d'une écriture acquittée. Les arrêts en vol nouveaux visent le backend brut de QEMU et non l'application UTM. Les coupures sur QCOW2 en plein FLUSH, les pools chiffrés sur la voie groupée et un hôte à charge exclusive ne sont pas qualifiés par ces résultats.

## Reproduire et décider

Dans **des copies de travail distinctes**, appliquer avec `patch -p1 -F0` la [fixture du prototype](../tests/fixtures/io-0166-prototype.patch). Construire les binaires comme dans la [procédure du prototype](es-v0.16.6.md#reproduire-le-prototype-isolé). Pour le temps hors sonde, ne pas appliquer de sonde. Pour les compteurs, ajouter `io-0166-prototype-sonde.patch` **avant** de construire l'invité. Construire aussi le lecteur hôte par `novaFS/lab/run build --offline --bin novafs`, et le générateur d'images par `novaFS/lab/run build --offline --features prototype-es-groupees --example es-groupees`. Les images sont créées exclusivement dans de nouveaux fichiers. Les noms de rapports et répertoires de sortie sont choisis par l'opérateur.

| Banc | Commande depuis la racine de la copie concernée |
|---|---|
| Édition | `python3 -B novaOS/tests/es_groupees_elargies.py ARCH SECTEUR CAS GENERATEUR rapport.json` ; ajouter `--sans-sonde` sur l'invité sans compteur. CAS : debut, index, milieu, fin, multiple, fragmente, sature. |
| Coupure | Ajouter dans l'ordre `io-0166-prototype-coupure.patch` et `io-0166-barrieres.patch`, reconstruire le noyau ; `python3 -B novaOS/tests/coupure_cow_groupee.py ARCH SECTEUR rapport.json --barrieres [--taille 4194304]`. |
| Course | Ajouter dans l'ordre `vi-conflit-source.patch` et `io-0166-course-nom.patch`, reconstruire ; `python3 -B novaOS/tests/es_groupees_conflits.py ARCH SECTEUR rapport.json`. Les mutations sont limitées aux fichiers de test. |
| UTM | Ajouter `io-0166-systeme-qualification.patch` et, pour le compteur seulement, la sonde. Construire avec `cd novaOS && RUSTC="$(rustup which --toolchain stable rustc)" rustup run stable cargo build --release --locked --target aarch64-unknown-none-softfloat --features systeme-gpt`. Puis : `python3 -B novaOS/tests/es_groupees_utm.py PROFIL_SYSTEME.utm ELF_SYSTEME GENERATEUR REPERTOIRE_NEUF SECTEUR`. Options : `--index`, `--sans-sonde`, `--cas debut|milieu|fin|multiple`. Le banc emprunte uniquement configuration et firmware au profil de référence ; il crée sa propre GPT et sa propre image QCOW2. |
| Régressions NovaFS | `python3 novaFS/lab/p51-validation-suites.py ARCH` pour la campagne par cible, `novaFS/lab/run test --offline --lib fs::remplacement -- --nocapture` pour les injections historiques, `python3 -B novaFS/lab/p9-interop.py` pour la relecture croisée. L'exemple Darwin requiert un `NOVAFS_LECTEUR` historique indépendant. |

**Recommandation MOE/MOA.** Conserver les anciennes API comme voie publiée. Avant toute intégration, qualifier un plan d'édition borné sur des plages identifiées par révision, capable de représenter les modifications au milieu et en fin sans repasser tout le texte par nsh. Il devra conserver les contrôles de capacité et de concurrence ainsi que F1/F2. Une incompatibilité UTF-8 doit être détectée avant une écriture ambiguë : ne pas relancer automatiquement une transaction dont le résultat est incertain. Une campagne UTM à charge contrôlée et des mesures séparées des copies de pages, de la soumission VirtIO et du backend devront ensuite expliquer la variabilité restante. Aucune de ces évolutions n'est activée par cet audit.

> Pour reproduire cette recette, utiliser sa révision historique. Pour une construction actuelle, utiliser l’[assemblage verrouillé](../../components/raccordement/novafs/retrait/README.md).
