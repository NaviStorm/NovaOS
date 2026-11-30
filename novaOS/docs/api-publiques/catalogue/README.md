# Catalogue externe et portage par recompilation

[Extension du catalogue et couverture observée](inventaire-integral.fr.md) · [Bilan chiffré avant et après](bilan-integral.fr.md) · [Preuves de qualification](integral/qualification.json)

[Référence locale des API](../reference/index.html) · [Manuel Markdown natif](../reference/manuel.fr.md) · [Couverture et régénération](../reference-locale.md)

Le catalogue a pour cible l’intégralité des API publiques documentées de Linux, POSIX, macOS et Windows, et les principaux frameworks et standards utilisés par leurs applications. Il sert aux développeurs qui portent une source vers NovaOS et aux responsables des fournisseurs natifs qui doivent décider d’une lacune. Le premier lot comprend **26 symboles étudiés**, dont des méthodes, un opérateur, un type et une constante. Les huit références et les dix-sept domaines ouverts constituent un point de départ. L’exhaustivité reste à établir par édition, profil et module. [English](README.en.md) · [Matrice par symbole](entrees.csv) · [Domaines et fournisseurs pressentis](domaines.csv)

Le mandat de constitution a livré les collecteurs, les instantanés par édition et la recherche de cycle de vie. Le tableau précédent de 26 fiches conserve sa portée de revue manuelle. [Bilan et consultation FR](constitution.fr.md) · [Reproduction et politique de livraison](reproduction.md) · [English results](constitution.en.md)

## Périmètre et identité

L’autorité qui définit le contrat détermine son origine. POSIX et Vulkan sont des standards indépendants. Les interfaces propres à Linux, AppKit et Win32 relèvent d’un système. Qt et glibc ont leurs propres éditeurs et versions. Une bibliothèque livrée avec un système conserve son identité. Pour un même appel POSIX disponible sur plusieurs systèmes, relier le contrat normatif aux profils de chaque fournisseur, avec leurs extensions et différences. L’inventaire couvre aussi les interfaces documentées exposées par messages, fichiers virtuels, interfaces objet, langages, frameworks et protocoles. Étendre les domaines lorsqu’une documentation publique révèle un nouveau périmètre. Les interfaces privées restent hors inventaire public. Les enveloppes libc d’extensions Linux comme `eventfd` décrivent ici l’interface applicative. Distinguer dans l’extraction la déclaration libc du contrat UAPI du noyau. [Références versionnées et éditeurs](sources.csv) · [Taxonomie ouverte](domaines.csv)

Une entrée possède un identifiant stable indépendant de l’édition. Distinguer langage, espace de noms, surcharge et variante conditionnelle à la création de l’identifiant. Conserver cet identifiant pour suivre une signature modifiée. Un renommage conserve une relation explicite avec l’ancienne entrée. Les déclarations initiales sont des relevés manuels simplifiés. Les références qui suivent les mises à jour de l’éditeur doivent être recoupées avec les octets de l’édition avant toute revendication de couverture. Une fiche complète détaillera options, convention d’appel, disponibilité, dépréciation, unités, propriété, erreurs, effets, concurrence et garanties de sécurité. [Champs, statuts et vocabulaires FR/EN](schema.toml)

## Lire la matrice de correspondance

Pour chaque symbole, joindre `source_id` aux sources, `domain` aux domaines et chaque `native_ids` au registre NovaOS pour obtenir le fournisseur, l’API précise et son état actuel. Un tiret signale l’absence de cible. `authority` et `cost_model` renvoient à deux descriptions bilingues. La différence de contrat est explicitée en FR et EN. Une lacune portant sur une API native seulement proposée conserve son identifiant de conception. Une incompatibilité doit nommer le conflit de contrat ou de sécurité. [Registre natif](../registre.csv) · [Matrice externe](entrees.csv)

| Champ | Interprétation |
|---|---|
| `mechanism` | Dans l’ordre, alias si tous les contrats concordent, conversion contrôlée des types ou paramètres, adaptation du comportement. `none` ou `unassessed` rendent explicite l’absence de solution. |
| `assessment` | Équivalence directe, adaptation nécessaire, sous-ensemble partiel, fonctionnalité manquante, incompatibilité justifiée ou étude en attente. |
| `implementation` / `qualification` | Deux décisions indépendantes de l’évaluation documentaire. Pour ces 26 lignes, aucun adaptateur livré et aucun essai de compatibilité. |
| `lifecycle` | État amont. Une omission lors d’une extraction ouvre une enquête. Une suppression requiert une preuve de l’éditeur. |

Ainsi, `pread` a un candidat natif avec décalage explicite, mais les conversions signées et les erreurs restent à qualifier. `read` exige en plus la gestion du curseur partagé. L’énumération Vulkan et la méthode Qt figurent déjà dans le catalogue alors que leurs fournisseurs natifs restent à développer. [Matrice](entrees.csv)

## Contrat des trois bibliothèques

NovaCompatPOSIX porte les sources POSIX et les extensions Linux annoncées. NovaCompatDarwin porte les API macOS. NovaCompatWin32 porte les API Windows. Les trois bibliothèques optionnelles en espace utilisateur appellent exclusivement les API publiques natives. La cible est une recompilation des sources inchangées lorsque toutes les dépendances sont couvertes. La compatibilité binaire étrangère reste hors périmètre. Les frameworks tiers peuvent utiliser plusieurs fournisseurs natifs et le même port sur plusieurs systèmes. Le noyau conserve ses contrats natifs.

À chaque appel, préserver droits, révocation, propriété, durées de vie, isolation et conventions d’erreur, y compris les accès concurrents. Un PID, un descripteur, un handle ou un droit administrateur étranger n’accorde aucune capacité. Définir notamment la traduction des erreurs POSIX, des retours directs pthread, des erreurs CF et de Win32 selon l’API. Une opération refusée n’annonce aucun succès. Réutiliser NovaFS, NovaAuth, NovaKeyStore, NovaGPU, NovaWM, NovaUI et leurs successeurs selon leurs responsabilités. Aucun service système dupliqué.

Charger à la demande par module. Pour une application native qui n’utilise aucune couche, le budget attribuable est de zéro allocation, page mappée, TLS, thread ou IPC d’initialisation. Les utilisateurs d’un module partagent ses pages de code physiques en lecture seule et exécutables, sans alias inscriptible. Comptabiliser séparément l’état mutable privé nécessaire au premier usage. Aucun service permanent ajouté pour une couche inutilisée. Le chargeur ELF historique a un profil de liaison statique. L’élimination de code inutilisé à l’édition de liens ne prouve ni le chargement à la demande ni le partage physique. La recette de ces propriétés est un préalable à leur annonce. [Contrat des bibliothèques et du chargeur](../../reconciliation-v0300/contrat-rust-threads.md)

## Extraction, licences et changements

1. **Figer les entrées.** Les versions de départ sont des bases de comparaison choisies, sans prétention d’actualité. Pour chaque édition, consigner origine officielle, version, architecture, SDK, profils et options, empreinte SHA-256 des entrées, droits applicables et versions de l’extracteur. Conserver les SDK soumis à licence localement. Dans Git, ne publier que métadonnées redistribuables, références, résumés originaux et attributions requises. Revoir les termes par fichier, module ou registre avant import. Bloquer la publication des éléments aux droits incertains et comptabiliser l’écart.
2. **Énumérer par plusieurs voies.** Croiser index documentaire et déclarations publiques. Pour Linux, combiner UAPI générée par ISA, documentation ABI, libc et métadonnées de protocoles. Pour POSIX, indexer XBD, XSH et XCU avec options et corrigenda. Pour macOS, joindre en-têtes, modules, interfaces Swift/Objective-C et disponibilités DocC. Pour Windows, joindre en-têtes, IDL, WinMD, COM/WinRT et Learn. Pour les autres éditeurs, utiliser les registres XML, documents de spécification, métadonnées d’opérateurs, QDoc, signaux, propriétés et index de modules selon le format. Un symbole exporté sans source publique documentée reste à examiner.
3. **Normaliser et conserver les preuves.** Parcourir les AST et métadonnées avec profils de macros/ISA déclarés. Préserver signatures structurées, types et champs, valeurs ou expressions de constantes, unités, tailles, alignements et variantes. Séparer clés de symboles et empreintes de contenu. Dédupliquer les déclarations réellement identiques. Émettre les définitions conditionnelles ou surchargées séparément. Rattacher les comportements documentés à des références versionnées et écrire leurs synthèses FR/EN. Une revue humaine traite les comportements absents des en-têtes.
4. **Comparer deux instantanés.** Conserver dans Git les inventaires normalisés, manifestes d’extraction, versions des outils, exceptions et résultats de revue. Comparer à périmètre constant les ajouts, absences, signatures, types, constantes, disponibilités, dépréciations et changements sémantiques. Une évolution de version seule ne prouve aucun changement de comportement. Conserver les entrées retirées et les relations de migration. Le comparateur hors ligne fourni produit un différentiel JSON du format initial. L’acquisition automatisée et les extracteurs par écosystème relèvent du mandat de constitution.
5. **Mesurer la couverture.** Publier, par édition, module, profil et catégorie, les nombres attendus selon les index officiels, extraits, appariés, non documentés, à revoir et bloqués par licence. Réconcilier les écarts dans les deux sens et relever les divergences entre sources. Une édition n’obtient le statut exhaustif qu’après dénominateur reproductible, justification des exclusions et revue. Publier séparément les chiffres d’implémentation et de qualification.

## Ordre de livraison et recette

| Lot | Résultat attendu |
|---|---|
| Constitution du catalogue sous mandat dédié | Collecteurs reproductibles et inventaires par édition. Commencer par le profil serveur et ouvrir en parallèle les index des frameworks. Étendre en continu à chaque domaine, y compris IA, multimédia, accessibilité, impression et calcul parallèle. |
| Avant la pré-stable autonome v0.30.0 | Choisir des applications témoins du serveur et de l’environnement de développement, figer leurs versions et dépendances, obtenir les API POSIX effectivement requises et distinguer les extensions Linux. Comparer les empreintes des sources, compiler et exécuter les mêmes parcours sur les deux ISA. Consigner tout ajustement de source et chaque lacune bloquante. |
| Après v0.30.0 · POSIX/Linux étendu, Darwin et Win32 | Qualifier par sous-ensemble et fournisseur. Des appels console peuvent précéder la pile graphique. Metal et D3D dépendent de NovaGPU, fenêtres et événements de NovaWM, widgets et assistance de NovaUI. La couverture intégrale des API externes suit les versions successives. |
| Ressources et acceptation | Comparer une application native témoin sans module installé, le même binaire avec module installé mais inutilisé, un port au premier usage puis à chaud et deux processus partageant le code. Figer charges, seuils de non-régression et répétitions avant mesure. Relever pages physiques uniques/partagées/privées, allocations, CPU, IPC, débit et latences p50/p95/p99. Qualifier refus de capacités et révocation, contrôler les résultats fonctionnels et publier les profils par ISA. |

Depuis la racine du dépôt, `python3 -B novaOS/scripts/catalogue_api_externes.py` contrôle les données locales. `python3 -B novaOS/scripts/catalogue_api_externes.py ancien.csv nouveau.csv` compare deux inventaires de même schéma. [Feuille de route officielle](../../reconciliation-v0300/proposition.md)

Le profil expérimental UDP v1 ajoute 35 déclarations issues des signatures Rust, C11 et C++ et des opérations IPC. Les observations portent sur les deux architectures de laboratoire. Les dates de stabilisation et de distribution restent ouvertes. [Observations UDP](udp-v1.csv) · [Contrat et qualification](../../architecture-ethernet/udp-natif.md)

```sh
python3 -B novaOS/scripts/inventaire_externe/udp_natif.py verify
python3 -B novaOS/scripts/inventaire_externe/historique.py list novaos v0.25.0-udp-lab --status lab
```

Le catalogue TCP v1 regroupe 51 déclarations pour 13 opérations SDK, dont la construction locale, et 12 messages IPC. [Observations TCP](tcp-v1.csv) · [Contrat](../../architecture-ethernet/tcp-natif.md)
