# Lot 03B · Raccordement de NovaSDK

[English](README.en.md) · [Construction](../README.md) · [Rejeu](replay.md) · [Verrou](../../novasdk.lock.json) · [Comparaison](comparison.json) · [Contrôles](checks.json) · [Consommateurs](consumers.json) · [SHA-256](SHA256SUMS)

**Raccordement qualifié pour revue MOE.** Aucun retrait de source. L’intégration et le retrait exigent deux décisions distinctes.

## Provenance effective

La base NovaOS est `ba398f73d57c37738fabfc0e0f1fae6bbee55532`. L’assembleur exige le dépôt local de [NovaSDK](https://github.com/NovaOS-Foundation/NovaSDK/tree/df8e59aafca7ca75aa57413f09644721fd7a99ec). Le verrou fixe la livraison, la projection historique, leurs deux arbres, les 123 chemins, modes Git, objets, tailles, SHA-256 et les empreintes des verrous CoreUtils et NovaFS. CUT reste un import facultatif de laboratoire. Aucun changement de licence.

Les 123 copies de la base restent intactes dans Git. L’export de NovaOS les exclut toutes avant matérialisation. Pour chaque chemin, l’assembleur vérifie les deux arbres du SDK et crée le fichier exclusivement depuis le blob verrouillé. Une copie résiduelle au même chemin ferait échouer la création. Même les témoins et documents projetés proviennent ainsi du SDK. Cela ne les inclut pas dans le noyau. Aucun suivi de branche, téléchargement, appel du constructeur autonome ou cycle de construction.

Le reçu `components/.novacoreutils.json` est écrit en dernier. Sa section `novaSDK` identifie aussi le verrou. Les compilations suivantes utilisent l’assemblage validé, sans exiger que le dépôt Git externe reste monté. Elles refusent un reçu absent ou divergent et recontrôlent les fichiers. Le verrou et les scripts de la révision approuvée doivent être fiables. Garder la destination privée et sans écrivain concurrent. Le reçu n’est pas signé.

## Frontières et retrait futur

- Le SDK fournit la bibliothèque, la porte utilisateur, les en-têtes, les définitions de trames et les générateurs. Le noyau et les services restent responsables du dispatch, des permissions, des capacités, de la validation et du cycle de vie. `novaOS/kernel/build.rs` reste identique.
- Le constructeur, les registres et leurs renvois vers le dispatch, les clients stockage, les services, les pilotes, le shell et les exemples consomment les mêmes chemins relatifs dans l’assemblage. Les 23 sources CoreUtils repérées passent par nova_cli. Le manifeste CLI dépend de nova-system. Aucun des motifs SDK recherchés dans le moteur NovaFS importé. Le protocole T3 et l’adaptateur restent distincts du moteur P9.
- Le [registre nominatif](consumers.json) répartit les 123 copies entre 26 entrées de bibliothèque, génération ou licence, 35 contrats ou entrées partagées, 23 témoins et 39 documents ou preuves datées. Examiner les deux groupes de code et les témoins fichier par fichier avant retrait. Garder disponibles les contrats partagés, les notices et chaque preuve originale. Réparer les renvois avant tout retrait documentaire.
- L’analyse de la base repère 129 sources ou recettes avec un chemin direct, 59 avec un chemin indirect et 95 par mots-clés seuls. Les distances incluent les renvois documentaires. Les candidats statiques peuvent comporter des faux positifs et manquer des chemins calculés. Les fichiers de dépendances Cargo confirment par cible 19 entrées SDK pour la bibliothèque et 16 pour le noyau, avec recoupements. Ils ne tracent pas toutes les lectures du constructeur.
- Les sept entrées Make consommatrices passent par le contrôle. Une commande Cargo brute, un script historique appelé directement depuis OS ou un lien de documentation peut encore lire les copies locales. Ces chemins ne constituent pas une construction raccordée. Pour un appel direct, se placer dans l’assemblage neuf, exécuter `python3 -B components/novacoreutils.py check` et conditionner la suite à son succès. Ne jamais substituer OS en cas d’échec. Ces usages et les renvois dynamiques restent à traiter avant retrait.

## Qualification différentielle

Le commit `0458fe51d44c8f79e27258734f15b7eaeacfa0a4` porte l’import et les premiers contrôles. Une seconde revue a identifié deux entrées rustc directes qui lisaient encore les copies de l’ABI. Le commit `69de8e7b06228b54399cc9ca245ff9d0a3ca9b75` protège aussi les modèles de montage et d’instances et la génération ABI. Le test permanent place des témoins à la frontière de compilation sous make -j8.

| Comparaison à chemin égal | x86_64 | AArch64 |
|---|---:|---:|
| Produits du kit identiques | 32/32 | 32/32 |
| Produits NovaOS identiques, catalogue compris | 42/42 | 42/42 |
| Bibliothèque Rust du workspace identique en supplément | 1/1 | 1/1 |
| Tailles et alignements C11/C++20 | 16/16 | 16/16 |
| Dispositions également contrôlées en Rust | 6/6 | 6/6 |

Deux constructions froides au même chemin isolent le changement de provenance et couvrent les clients Rust, C et C++, les scripts de liaison et le constructeur. Les 84 empreintes retrouvent aussi le témoin 02C. La seconde révision a fait l’objet d’un assemblage neuf. Seuls changent le reçu, le test et les prérequis Make hors des deux constructions noyau. Les commandes de ces constructions restent identiques. Les preuves binaires restent donc applicables.

Sur Darwin ARM64, neuf tests du registre, trois tests Rust hôte et neuf tests d’assemblage passent. Les 48 sélecteurs, 14 statuts, conventions, trames IPC et capacités sont conservés. Une première fixture incomplète omettait des chemins de dispatch puis traitait un nom généré comme un fichier source. Elle fournit maintenant les fichiers existants nécessaires au vrai générateur. Quatre tests ABI avaient aussi échoué faute d’historique dans l’export. Le rejeu complet passe avec les objets Git d’origine et un index temporaire. Aucun changement du contrat.

La contre-épreuve retire un objet requis du dépôt nu de test, en gardant la copie historique disponible. L’assemblage échoue sans reçu. Après restitution du seul blob, il réussit sans aucune branche SDK. Les autres refus couvrent paramètre, dépôt, révision, arbre, empreinte, mode, liens, contenu, ajout parasite dans le crate, reçu et destination occupée. La variante CUT est contrôlée sans reprendre son développement.

## Limites et retour arrière

Les 18 variations par rapport au chemin du lot 03 correspondent exactement aux produits déjà sensibles au chemin. Aucun écart inexpliqué entre les deux constructions à chemin égal. Le [rapport autonome](https://github.com/NovaOS-Foundation/NovaSDK/blob/df8e59aafca7ca75aa57413f09644721fd7a99ec/migration/README.md) conserve les réserves sur les deux anciens ELF 0.2.0 non reproduits. Aucune réédition. Pas de nouvelle garantie d’exécution pour T3, les profils réseau, OD ou CUT. Les preuves historiques restent limitées à leurs conditions. Aucun invité, essai physique, campagne de stockage ou comparaison de performances, car les produits et contrats concernés restent identiques. Gel de 33bfa7c6 maintenu. A8 fermé.

Avant intégration, continuer à utiliser la base avec sa recette à deux dépôts Foundation. Après une éventuelle intégration, créer une branche de revue depuis la pointe validée. Relever les commits du lot avec `git log --first-parent --oneline`. Appliquer `git revert <sha>` pour chacun du plus récent au plus ancien, documentation comprise. Résoudre explicitement tout conflit avec les travaux ultérieurs. Reconstruire dans un nouveau dossier avec la recette restaurée, comparer au témoin à chemin identique puis soumettre le retour à la MOE. Conserver les deux historiques.
