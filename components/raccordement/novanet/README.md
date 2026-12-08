# NovaNet 07B · Raccordement à NovaOS

[English](README.en.md) · [Rejeu](replay.md) · [Empreintes](SHA256SUMS) · [Guide courant](../README.md)

**Décision demandée à la MOE.** Examiner le raccordement seul sur `codex/raccordement-novanet`. Les 71 copies restent dans Git. Dans l’assemblage, leur seule source est [NovaNet privé](https://github.com/NovaOS-Foundation/NovaNet/tree/2ec802c3eac30bafda509eaa32a383b2714567de). Le retrait et l’intégration dans main exigent des décisions ultérieures.

## Provenance et construction

La [base à six fournisseurs](https://github.com/NaviStorm/NovaOS/tree/18148241348f8cff5bb464efe467b39a5eb64349) reste la référence historique. Le [verrou](../../novanet.lock.json) fixe la livraison, son arbre `b50fde6dbc3b2ba56b02c0bf73bcccf9ba1f10e1`, la projection `ca9b8dbff198fa36f43909d765cb23721d60a3f6`, son arbre `66937db89e8987caac97486e5c9c59c7c471bd73`, les inventaires et le manifeste 07A. La notice MIT `novaOS/LICENSE` reste fournie une seule fois par NovaSDK. Les six verrous antérieurs, CUT compris dans son verrou d’origine, restent inchangés.

| Fournisseur | Commit |
|---|---|
| NovaCoreUtils | `543aeb997dc2edca011e4ed5123c615a3c9eeb27` |
| NovaFS | `f38b6404a2b0a7b14dabf732706744b76b408ebc` |
| NovaSDK | `df8e59aafca7ca75aa57413f09644721fd7a99ec` |
| NovaKernel | `f3efc891e01352b49225941d15b74cb28be73910` |
| NovaDrivers | `e362d17a641f6885f64853c5bf73e39f9bcebe25` |
| NovaShell | `b9e283e801f67ebc536d7ae235f768375cd03da3` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Le raccordement `3920db1c8a2e8c68969da0e18bf721b03829a4c8` étend [l’assembleur](../../novacoreutils.py), [le contrôle NovaNet](../../novanet_source.py), le contrôle Shell, [le registre](../../check_sdk_registry.py), Make, [les recettes](recipes.py) et les tests communs. L’export exclut les 71 chemins dès le départ. Il installe les objets Git locaux après Kernel, avant Shell et Drivers. Ni le checkout fournisseur ni le simulateur 07A ne décident du contenu. Une révision manquante arrête l’opération. Le reçu paraît après installation complète et validation. Repartir d’une destination neuve en cas d’échec.

[Composition vérifiée](evidence/checks.json) des deux répertoires mixtes, sous-répertoire phase2b compris

| Autorité | Chemins | Contrôle |
|---|---:|---|
| NovaNet | 71 | 41 sous user/ethernet et 30 sous tests/ethernet_v1, 588 815 octets en 100644 |
| NovaSDK | 11 | Clients, témoins et interfaces du verrou SDK |
| NovaDrivers | 1 | adaptateur.rs |
| NovaOS | 45 | Objets et modes de la révision exportée, revérifiés dans Git par le registre |

Les 128 chemins sont contrôlés par nom exact, casse, composition, type, absence de liens, mode Git, objet et SHA-256. Le reçu lie chaque voisin à son propriétaire. Les deux anciennes entrées intégrateur de la section Shell, client et config_app, passent dans la section Net. Le schéma strict refuse doublons, champs imprévus et recouvrements. Le contrôle local recalcule les empreintes avant outil. La somme du reçu détecte les changements accidentels. Un auteur capable de remplacer ensemble les contrôles, les sources et le reçu peut la recalculer. Exiger un hôte de confiance, des références vérifiées indépendamment et un répertoire privé sans écriture concurrente. La vérification autonome du reçu ne relit pas Git à chaque compilation.

## Résultats différentiels

Le premier Make réel a révélé que le contrôle de racine conservait le segment relatif `..` de l’appel depuis novaOS. Le [correctif compilé](https://github.com/NaviStorm/NovaOS/commit/56cc1a5f4c15550b52aa7d042703c7827fd6c498) normalise le chemin et vérifie aussi la résolution physique. Le témoin relatif passe et l’alias symbolique échoue. Deux erreurs du banc ont été corrigées avant validation, la syntaxe des arguments du témoin privé et le diagnostic attendu quand une casse incorrecte est refusée avant le recouvrement. Les refus restent obligatoires.

[Comparaison nominative](evidence/comparison.json). Les 8 180 entrées de référence, modes inclus, retrouvent le relevé 07A. Sur les 8 183 entrées de la révision compilée, seuls changent le raccordement et la somme du reçu. Le reçu lui-même est comparé séparément. Les sorties de compilation sont exclues de ce décompte. Même préfixe de compilation, sources métier, configurations, options, Apple Clang et chaîne Rust. Les archives Cargo sont contrôlées par empreinte. La version d’inspection Git peut différer du relevé 07A, les objets et les entrées finales concordent.

| Comparaison par profil | AArch64 | x86_64 | Traitement 07B |
|---|---:|---:|---|
| auto-shell | 49 | 51 | Nouvelles constructions, identiques |
| PCI vtd-natif-q35 | — | 49 | Nouvelle construction, identique |
| SDK et ELF client/config_app | 4 | 4 | Reconstruits, identiques, dépendances relues |
| Ordinaire, bibliothèque CLI comprise | 56 | 58 | Reconstruits, identiques |
| vi_memoire | 1 | 1 | Preuve de compilation seule réutilisée |
| Produits Darwin | 13 | 11 | Paires 07A réutilisées |

Les **271 comparaisons nouvelles** comptent les sorties par profil, noyaux, bibliothèques, objets et données compris. Les familles peuvent recouvrir des produits identiques. Les 149 premières correspondent à la partie système des 173 paires 07A. Les 24 autres concernent Darwin. Sur les 116 références ordinaires, 114 ont été reconstruites et deux témoins vi conservés sur preuve. Les huit sorties SDK/Shell sont comptées séparément. Les dépendances noyau mesurées comprennent respectivement 7, 7 et 9 chemins réseau pour arm, q35 et pci.

Pour Darwin, le corpus binaire de 1 764 octets, les entrées de test, la configuration, les outils et les dépendances de compilation correspondent aux [preuves privées 07A](https://github.com/NovaOS-Foundation/NovaNet/blob/2ec802c3eac30bafda509eaa32a383b2714567de/migration/evidence/comparison.json). Les **328 passages historiques** correspondent à 82 tests par arbre et par ISA sur deux arbres et deux ISA, ARM natif et x86 sous Rosetta. Aucun nouveau passage n’est compté. Le [contrôle de net-host](evidence/host.json) a réellement vérifié le corpus pour les deux ISA. Il a intercepté et comparé les 14 commandes de compilation et de lancement par ISA, sans les exécuter. Les échanges sur sockets locales et le cas libslirp restreint ARM gardent leur portée historique.

- [Provenance](evidence/origin.json). Assemblage réussi sans les 71 blobs historiques, sans alternates, distant ou copie de travail de ces sources. Même empreinte de reçu que l’export ordinaire de la révision compilée.
- [Admission](evidence/admission.json). 58 refus de bout en bout sans lancement de compilateur, quatre refus unitaires de recouvrement, douze témoins atteignant les sentinelles et un import correct malgré un checkout altéré. Objets absents ou falsifiés, commits, arbres, projection, destination, reçus, liens, casse, modes, corpus, voisin imbriqué, notice et parseur sont exercés. Les appels Make réels incluent `-j8`. Une sentinelle atteste l’entrée dans l’outil uniquement.
- [Contrôles](evidence/checks.json). Neuf tests communs. L’index Git privé couvre 862 chemins dont 55 Rust NovaNet. Neuf tests ABI dont les en-têtes C/C++, 48 sélecteurs, 257 fonctions, 17 domaines, 12 paires FR/EN et cinq tests des fiches. Aucun changement de contrat, droit, format P9 ou constructeur noyau.
- [Contrôle de pointe](verify_tip.py). Refaire les refus, l’export privé et le registre à la pointe. Comparer les sources et reçus avec la révision compilée. Seuls les guides, outils de preuve, pièces justificatives et identifiants de provenance peuvent évoluer. Le relevé externe de clôture donne le SHA, l’arbre et le condensat du manifeste final sans autoréférence.

## Préparation de 07C

La [matrice](evidence/consumers.json) conserve par chemin le blob, le mode, la taille, l’empreinte, les lecteurs observés et possibles, les renvois et la décision conditionnelle. Les indices de lien commencent à zéro. Les 247 pistes de 07A sont complétées par 14 sélections de recette, notamment les rôles construits dynamiquement. Les déclarations Python, Rust, C et C++ sont relevées séparément des dépendances mesurées. Les 117 pistes de recette incluent 37 indices Git. Une mention, une dépendance transitive possible ou une directive conditionnelle ne prouve aucune exécution.

- Construire depuis l’assemblage vérifié. Make contrôle les profils, les noyaux et les suites hôtes. Le témoin Shell vérifie les lecteurs. Pour un appel direct compatible, utiliser `components/novacoreutils.py run --` via Python dans l’assemblage. Les appels Cargo/rustc bruts et les anciens exports Git échappent à cette garantie. Les campagnes instrumentées exigent leur commit et leurs profils originaux.
- Le client SDK tcp_app lit config_app, qui lit netctl_command de NovaShell et les interfaces SDK. Le client Net lit echo. Les modules privilégiés restent Kernel. Sous cfg(test), lib.rs inclut retrait_dma de NovaOS qui lit le mécanisme Kernel. Le pair TCP utilise cycle_vie.pages_retenues. Les onze pairs et relecteurs spécialisés restent liés à leurs bancs. pair_auto et config_console restent intégrateur. Préserver vecteurs.bin, son générateur et les en-têtes des clients. Aucun nouveau cycle de construction entre dépôts.
- Sur 33 pages d’architecture, huit proviennent du SDK dans l’assemblage et 25 de NovaOS. Les objets des deux contextes sont contrôlés séparément. Le relevé trouve 94 liens dans 18 documents de base et 60 liens dans cinq versions spécifiques à l’assemblage. Les 154 cibles existent, les 92 intervalles de lignes sont bornés. Cette vérification locale ne certifie aucun site externe. Préserver au minimum les 19 versions signalées, dont 17 citées par empreinte. Examiner aussi le rôle des quatre autres avant tout changement. Pour une preuve, indexer son document à sa révision de campagne. Pour la navigation courante, pointer sur la livraison privée ou le contexte NovaOS pertinent. Les anciens manifestes restent inchangés, y compris celui du [guide 06B](https://github.com/NaviStorm/NovaOS/tree/1311086c7189b156b9ad3d6402cd023a43f6548c/components/raccordement).
- Aucune suppression dans ce lot. Les 71 candidats nécessitent une nouvelle décision, une restitution ciblée et un contrôle actualisé des consommateurs, chemins dynamiques, liens et recettes Git. Les [neuf arbres secondaires](evidence/suspended.json) gardent leurs versions propres. Quatre contiennent chacun quinze chemins, avec des versions différentes de client.rs et service.rs. Aucun rattachement indispensable au checkout actif n’a été démontré dans les chemins examinés. Les fichiers ignorés et usages externes restent à recontrôler avant retrait.

## Conservation, retour et limites

[Conservation](evidence/conservation.json). Les trois chiffrés indépendants ont été relus par empreinte. Les restaurations 07A restent applicables aux mêmes objets, dont la livraison complète et les 72 entrées avec notice. Aucune nouvelle restitution globale. Avant retrait, restaurer le bundle en privé sans alternates, vérifier Git strict, livraison, arbre, manifeste et modes contre le verrou, puis contrôler la reprise locale. Les archives privées ne sont pas publiées.

Pour revenir à six fournisseurs, utiliser la base immuable dans un contexte isolé et refaire un export neuf avec le guide de cette base. Avant intégration, main n’a rien à annuler. Après une éventuelle intégration, soumettre en revue les inverses des seuls commits 07B du plus récent au plus ancien. Requalifier les entrées et le registre. Conserver l’historique et les archives.

Les empreintes dépendent du chemin. Restent ouverts l’écart libc++ Homebrew hors profil, deux anciens ELF SDK 0.2.0 non reproduits, le formatage historique 5U et le SIGTRAP hors profil inexpliqué. documentation_catalogue échoue historiquement à compiler avec E0061, tests non exécutés. Les sept sondes et stream_display restent hors qualification ordinaire. Aucun nouvel essai invité, matériel, visuel ou de performance. Les profils expérimentaux conservent leurs limites. A8 fermé, R2 et utilitaires suspendus, gel de 33bfa7c6 maintenu.
