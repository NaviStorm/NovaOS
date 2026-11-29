# Catalogue des API et historique des versions

**9 257 identifiants distincts**, dont **8 778 externes** et **479 natifs**, représentent **22 379 observations**. Un identifiant conserve son histoire à travers les éditions et architectures. Les 26 fiches initiales restent consultables. **233 identifiants externes** disposent d’une évaluation de correspondance avec NovaOS. Les autres conservent leur statut d’étude. [English](constitution.en.md) · [Profils de correspondance](rapprochements.csv) · [Historique et règles](cycle-schema.toml)

## Couverture obtenue

| Fournisseur et édition | Périmètre rapproché | Résultat |
|---|---|---|
| POSIX.1-2024, Issue 8 | Index XSH et en-têtes XBD rapprochés des déclarations de musl 1.2.5 | 1 227/1 227 noms. Déclaration retrouvée pour 1 123 (91,52 %). Les 104 autres ont une référence et une signature inconnue. |
| POSIX.1-2017 | Deux en-têtes, avec musl 1.2.4 | 180/180 dans ces deux profils. |
| Linux man-pages 6.10 et 6.12 | Noms des pages de manuel sélectionnées et synopsis. Numéros bruts supplémentaires pour la table noyau x86_64 v6.12 | 18/21 puis 135/149. Les révisions du manuel et du noyau ont des axes distincts. |
| GNU libc 2.39 et 2.40 | Noms documentés du corpus POSIX/Linux confrontés aux versions ELF de libc.so.6 | À chaque édition, 910/1 159 sur AArch64, 911/1 159 sur x86_64. Les tags GLIBC_* concernent la version du symbole sur cette architecture. |
| macOS SDK 14.5, 15.2, 26.5 et 27.2 | Déclarations publiques de 21 en-têtes, limitées au jeu de noms choisi, puis liaison effective sur chaque ISA | Respectivement 347, 347, 349 et 351 fonctions liées par architecture. Aucun échec dans ces dénominateurs. Le répertoire local 15.5 ne contient pas le manifeste nécessaire. |
| Apple DocC | 15 pages publiques macOS, dont Metal, audio, vidéo, accessibilité et impression | 15 déclarations. Dénominateurs de frameworks inconnus. |
| Win32 windows-sys 0.56.0 et 0.58.0 | Pages Learn de fonctions et déclarations de liaison Microsoft | 13/13 dans le lot Pipes ancien. 1 472/2 623 entrées de module dans les 13 profils récents. |
| Microsoft Win32Metadata 71.0.14-preview et 71.0.45-preview | Méthodes publiques WinMD et pages Learn de 29 dossiers, y compris les méthodes COM | 3 682/3 821 à chaque édition. Le supplément Direct3D 12 de la seconde est lu. Le recensement structurel de cette édition distingue 325 espaces de noms, 35 329 types publics de premier niveau, 70 689 méthodes et 243 374 champs. Ces totaux dépassent le périmètre rapproché d’une documentation par symbole. |
| Vulkan-Headers 1.3.290 et 1.3.296 | Exigences explicites des features core 1.0 à 1.3, incluant les constantes promues | 451/451, 272/272, 142/142 et 210/210 par édition. Les extensions facultatives ont un dénominateur distinct à établir. |
| OpenCL-Docs 3.0.16 | Sept features du registre XML | 704/704 occurrences. |
| Qt Widgets 6.8 | Ancres du sommaire QWidget et déclarations détaillées | 245/258. Le verrou identifie la page exacte de la série 6.8. |
| ONNX 1.16.0 et 1.17.0 | Index des opérateurs du domaine ai.onnx | 193/193 à chaque édition. Le changelog 1.17.0 fournit aussi 542 fiches de schéma dans les opsets 1 à 22. Upsample expérimental de l’opset 1 conserve une version d’introduction inconnue. |
| Node.js 20.19.0 et 22.14.0 | En-têtes de référence et JSON officiels de fs, net, timers et worker_threads | 240/245 puis 247/252 identités dans les profils retenus. Trois avis datés supplémentaires suivent le retrait de l’option recursive de fs.rmdir. |
| NovaOS et nova-system 0.2.0 | Registre transversal, révisions Git et archive officielle du SDK | 196 familles, 48 sélecteurs, 62 opérations IPC et 173 identités du SDK. L’index rustdoc contient 97 éléments directs par ISA et 76 méthodes ou champs supplémentaires. |

Les pourcentages se calculent par édition et module. Un module vide et un dénominateur inconnu restent identifiables. L’addition de lignes entre versions compterait plusieurs fois les mêmes API. Les inventaires de macOS et Windows mesurent les surfaces des éditions citées. Les tests de portage d’un logiciel vers NovaOS demandent leurs propres résultats. [Mesures par module](couverture.csv) · [Écarts nommés](ecarts.csv) · [WinMD](winmd-couverture.csv) · [Écarts WinMD](winmd-ecarts.csv) · [SDK NovaOS](sdk-nova-couverture.csv)

## Versions et consultation

Chaque ligne indique son fournisseur, l’édition consultée, le module, la provenance et la portée. Le lecteur ajoute l’axe de l’édition et l’axe des événements. Une valeur inconnue devient `null` en JSON. Une édition de bibliothèque, un namespace de symbole ELF et une version du système gardent leurs significations respectives. Les versions affectées à plusieurs branches par l’éditeur restent explicites. Une disparition du relevé ouvre une vérification. Une suppression documentée reste recherchable dans les versions suivantes.

L’historique possède 611 identifiants avec introduction renseignée, 25 avec première disponibilité effective attribuée, un avec version de stabilisation, sept avec version de dépréciation, un avec date de dépréciation et deux avec retrait effectif. Aucune version de retrait projetée n’est attestée dans ce lot. Les signatures, conditions et empreintes documentaires successives sont accessibles par identifiant. Une différence d’empreinte invite à lire les deux références. Les changements sémantiques confirmés disposent d’un événement et d’une justification. [Événements revus](evenements.json) · [Sources et empreintes](collecte.lock.json)

- `node.fs.fsPromises` conserve les stabilisations v10.17.0 et v11.14.0 sur leurs branches. L’option récursive de `fs.rmdir` a reçu un avis documentaire le 15 octobre 2020 en 14.14.0, une dépréciation à l’exécution le 20 avril 2021 en 16.0.0 et un retrait le 15 octobre 2025 en 25.0.0. La fonction elle-même demeure distincte. Son remplacement pour cette opération est `fs.rm`. [Avis Node.js](https://nodejs.org/download/release/v22.14.0/docs/api/deprecations.html#dep0147-fsrmdirpath--recursive-true-) · [Retrait 25.0.0](https://github.com/nodejs/node/blob/v25.1.0/doc/changelogs/CHANGELOG_V25.md)
- `linux.create_module` conserve son retrait dans la ligne stable Linux 2.6. `linux.epoll_wait` conserve la précision 2.5.44 donnée par les auteurs pour la branche de développement. Réserver un numéro d’appel maintient son identité même après retrait de l’opération. [Archive primaire 6.12](https://www.kernel.org/pub/linux/docs/man-pages/man-pages-6.12.tar.xz)
- Le différentiel natif de `SPAWN` conserve séparément le contrat historique et les règles de la variante `EXEC_TICKET`. Le registre donne également les groupes cibles de composants encore proposés, notamment NovaKeyStore. [Erratum du projet](https://github.com/NaviStorm/NovaOS/blob/a94b4a6e869122edde227ebdd293aedbcf5dc43f/novaOS/abi/syscalls.toml)

Ces commandes se lancent depuis la racine du dépôt, avec Python 3.12 ou supérieur pour la reproduction complète. Les lignes JSON conviennent au futur portail et à une installation locale déconnectée.

```sh
catalogue=novaOS/scripts/inventaire_externe
python3 -B "$catalogue/historique.py" editions
python3 -B "$catalogue/historique.py" history node.fs.rmdir.option.recursive
python3 -B "$catalogue/historique.py" list apple-sdk 15.2 --arch aarch64 --available
python3 -B "$catalogue/historique.py" list nova-sdk 0.2.0 --arch x86_64 --status delivered
python3 -B "$catalogue/historique.py" list novaos audit-cc4f800 --status planned
python3 -B "$catalogue/historique.py" platform apple-sdk 27.2 10.11 --id mac.clock_gettime
python3 -B "$catalogue/historique.py" opset 13 --id onnx.Relu
python3 -B "$catalogue/historique.py" diff node 20.19.0 22.14.0 --module fs
```

Le filtre de version exacte utilise les observations de l’édition demandée. `--available` inclut les déclarations documentées du profil, les symboles liés ou livrés et les opérations dispatchées. Chaque résultat indique la nature de la preuve. La requête `platform` applique les bornes publiées par le fournisseur. Satisfaire une borne inférieure laisse l’exécution sur l’OS demandé à vérifier. Avec Windows, un minimum client ou serveur est renvoyé si son libellé correspond exactement au minimum Learn. Une édition non indexée produit une erreur. Les lecteurs affichent version livrée et cible planifiée dans des champs séparés. Prévoir filtres d’ISA et de fournisseur, lien vers le remplacement, chronologie et affichage explicite des inconnues dans les deux langues. [Schéma des lecteurs](cycle-schema.toml)

## Témoins P0 et politique de livraison

Les témoins C, C++ et Rust utilisent un fichier synthétique ou une paire de sockets locale. Les trois exécutables ont terminé sur Darwin ARM64 natif et x86_64 sous Rosetta. Les six essais positifs et les quatre refus attendus portent sur les objets eux-mêmes. Les imports directs vérifiés sont au nombre de huit pour C, six pour C++ et deux appels FFI pour Rust. Les API de bibliothèque de langage sont relevées séparément. Il reste à mesurer les dépendances transitives de rustc, Cargo, LLVM, de l’éditeur de liens et d’une charge serveur complète sur NovaOS. [Sources](temoins) · [Résultats et empreintes](temoins.json)

Le contrôle normal du catalogue applique les règles natives à chaque composant. Une annonce publique lie le titulaire du contrat, son ID, la version, la date, le remplacement, la migration FR/EN et la décision. Une échéance de retrait source respecte 24 mois calendaires et la date effectivement promise. Un 29 février atteint son échéance le 28 février lorsque la deuxième année n’est pas bissextile. Les décisions MOA documentées suivent le contrat transversal. Une nouvelle version cible demande la commande `controle.py --release VERSION`. La référence 0.30.0 et toutes les livraisons ultérieures exigent le dossier binaire décrit dans la recette. L’absence actuelle de dossier 0.30.0 provoque le refus attendu. [Portes et reproduction](reproduction.md) · [Registre des annonces et livraisons](cycles-natifs.json)

## Suite du catalogue

1. **P0.** Reconstituer les signatures manquantes de XSH, les variantes par ISA et les préconditions de droits. Compléter les 233 correspondances revues par des essais sur les dépendances des logiciels serveur et de développement choisis. Comparer les erreurs, la concurrence, la durée de vie et les coûts lorsque des adaptateurs feront l’objet d’un mandat.
2. **P1.** Étendre les rangs documentés par module, les attributs WinMD, les extensions Khronos, les interfaces Swift/Objective-C et le reste de Qt. Vérifier les composants d’accessibilité et d’impression, dont les seules références XPS documentent ici cinq méthodes sur le profil WinMD d’impression. Rapprocher les domaines des API de NovaFS, NovaAuth, NovaKeyStore, NovaGPU, NovaWM et NovaUI.
3. **P2.** Ajouter chaque nouvelle édition avec ses droits, entrées immuables, dénominateur et comparateur. Vérifier les suppressions chez l’éditeur, conserver les anciens contrats, attribuer toute correction d’historique. Maintenir les fiches FR/EN et générer le portail et le manuel depuis le même jeu de données. La pré-stable conserve la priorité au sous-ensemble serveur. [Feuille de route](../../reconciliation-v0300/proposition.md)
