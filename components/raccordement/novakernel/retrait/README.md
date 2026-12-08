# NovaKernel 04C · Retrait des copies historiques

[English](README.en.md) · [5I / 5U / 5W](commands.md) · [Index](historique.md) · [SHA-256](SHA256SUMS)

Le noyau, 5U et le fichier de topologie partagé proviennent de NovaKernel. Les neuf notices et attributs restent disponibles. Les pièces historiques sont accessibles à leur révision.

## Décision proposée

Soumettre ensemble 04B et 04C à la MOE. La branche de travail est `codex/raccordement-novakernel`. Le main GitHub reste à `f1b0373a5811287064add8238c3b1483e42e60bd`. Aucun droit matériel ajouté. A8 fermé, gel de `33bfa7c6` et portages suspendus maintenus.

| Étape | Commit |
|---|---|
| Témoin 04B accepté | `05f1e7351da45de46abeb91574fc68f985ae815c` |
| Contrôles de provenance | `88c2a00facecb3545f449d084472f276852a15f3` |
| Retrait seul | `9e5b79dfb6d4f3fbad6b3f7771faf085f607b753` |
| Navigation et candidat compilé | `6d8cd83f5317b04e6680f3cddabcf989c78ad764` |

La livraison [NovaKernel](https://github.com/NovaOS-Foundation/NovaKernel/tree/f3efc891e01352b49225941d15b74cb28be73910) reste verrouillée. Le dernier commit apporte le rapport et les outils de preuve. Le [rejeu](replay.md) distingue la paire compilée de la vérification finale du contenu assemblé.

## Retrait et restitution

La [matrice nominative](files.json) couvre les 236 fichiers de `novaOS/kernel/`, les 15 de `novaOS/boot/diagnostic-5u/` et `novaOS/boot/diagnostic-5e/topologie5i.rs`. Tous les 252 sont retirés de la branche. Pour chaque chemin, contrôle du mode, du blob, de la taille et de SHA-256 dans 04B, la projection, la livraison, la restauration et l’assemblage. Le constructeur mixte `kernel/build.rs` retrouve exactement ses octets. Les neuf notices et attributs restent en place, dont la licence MIT fournie dans l’assemblage par NovaSDK. Aucun des quatre verrous ne change.

Avant retrait, identification du SSD indépendant et relecture des trois empreintes chiffrées. [Restauration ciblée](recovery.json) du seul bundle de livraison dans un emplacement neuf, vérification du bundle, fsck complet strict, 215 commits et 286 empreintes. Aucun écrasement ni nouvelle sauvegarde globale.

Les neuf arbres secondaires ont leurs propres chemins de noyau. Aucun lien entrant trouvé parmi 900 liens examinés. Les 769 correspondances locales restantes portent sur 765 catalogues générés et quatre scripts de construction historiques. Aucun consommateur actif dépendant du chemin retiré identifié. Cette recherche couvre les racines locales du projet et les formats examinés. Elle ne prouve rien sur un script extérieur inconnu. Aucun fichier ouvert observé sur les chemins retirés. L’avertissement de lsof concernait un montage SMB distinct.

## Consommateurs et preuve historique

- Les [commandes contrôlées](commands.md) restituent le workspace, les contrats et la topologie au même chemin. Make attend les quatre contrôles avant compilation parallèle. Les deux scripts 5E contrôlent leur racine avant rustup. Le lecteur 5I et la bibliothèque 5U passent par `run`. Le constructeur 5W vérifie aussi son assemblage. Les 389 indices sont classés dans la matrice. Les dépendances de compilation attestent 132 chemins distincts dans six groupes. Les liens statiques et les profils conditionnels ne valent pas exécution.
- Les recettes qui lisent un ancien Git ou instrumentent les sources restent à leur révision, notamment la comparaison VT-d à deux époques. Aucune reprise des profils suspendus. Voir les [dépendances et commandes](replay.md).
- [Navigation](links.json) vérifiée sur objets Git. Les 284 liens de 73 documents courants visent la livraison Kernel ou la recette 5U historique. Les 78 pièces de validation et 45 autres documents couverts par des empreintes restent intacts. Leurs 433 liens relatifs se consultent via l’[index à la révision 04B](historique.md). Les 92 ancres de lignes sont bornées. Les 717 renvois recensés ont une destination vérifiée. Aucun contrôle HTTP individuel. Vérifier les manifestes anciens à leur révision, sans les recalculer.

## Qualification et limites

Le champ NovaOS apparaît dans le reçu dès `b317cc3f`. La vérification comparait les composants et ignorait ce champ. Sur 04B, absence, valeur mal formée, clé dupliquée ou champ inattendu passaient le contrôle. Le nouveau contrôle vérifie la structure et une somme détachée avant les compilations documentées. Le reçu est publié en dernier. Recréer les anciens assemblages. La somme détecte aussi une substitution accidentelle par un autre SHA valide. Elle suppose un répertoire privé, un seul écrivain, des outils et verrous fiables. Elle ne fournit aucune signature contre une réécriture conjointe. Cargo ou rustc bruts peuvent ignorer le contrôle.

| Contrôle | Résultat |
|---|---|
| [Produits à chemin constant](comparison.json) | 118/118 chemins identiques entre témoins et aux empreintes 04B, alias possibles |
| AArch64 et x86_64 | 55 et 57 produits ordinaires, noyaux compris, trois bibliothèques 5U, un PE 5W, deux lecteurs Darwin 5I |
| [Registre](registry.txt) | 862 entrées identiques par chemin, mode et objet, dont 239 Kernel et 55 SDK. Index personnel inchangé pendant les contrôles. Neuf tests ABI, 48 sélecteurs, cinq tests des fiches et [16 dispositions par ISA](../layouts.json) conformes |
| [Assemblage](unit.txt) | Neuf tests réussis, y compris reçus invalides sous make -j8. Les erreurs Git injectées sont attendues |
| [Frontières](../gates.json) | 31 scénarios rejoués, dont 26 refus attendus. Résultat identique à 04B |
| [Entrées partagées](shared.json) | 24 refus avant outil et six arrêts volontaires sur sentinelle après validation |

Les [mesures](checks.json) justifient le rejeu ciblé par la disparition effective des fichiers, le contrôle du reçu et les lecteurs communs. Lors de la préparation, le nouveau vérificateur a refusé le témoin ancien dépourvu de somme. La matrice préalable a donc utilisé un assemblage neuf avant retrait. Le témoin binaire 04B garde son propre vérificateur. La simulation 04B d’objets volontairement absents reste historique. Aucun nouveau démarrage, essai de charge ou élargissement des droits.

Les empreintes dépendent du chemin. Garder la chaîne stable équipée et Apple Clang pour le registre. L’écart libc++ Homebrew, l’échec rustfmt historique de la recette intégrale 5U, les deux anciens ELF SDK 0.2.0 non reproduits et les limites expérimentales subsistent. Les preuves autonomes du SDK gardent leur portée initiale.

## État et retour arrière

68 branches locales, 49 sur GitHub, dix arbres de travail NovaOS. Un seul raccordement actif. Historiques et suspensions préservés. NovaKernel garde sa seule branche main. Espace initial de 517,07 Gio, réserve respectée. Les mesures après nettoyage et le SHA final figurent dans la notification de clôture.

Pour revenir à 04B, assembler son SHA dans un emplacement neuf avec ses outils. Pour annuler durablement 04C après décision, inverser sur une branche de revue les seuls commits 04C du plus récent au plus ancien, rapport compris. Vérifier les 252 chemins rétablis contre la matrice, les verrous, les notices puis reconstruire le témoin. Pour revenir avant le raccordement, examiner séparément les deux commits 04B. Ne jamais réécrire main ni appliquer un index archivé au travail personnel.
