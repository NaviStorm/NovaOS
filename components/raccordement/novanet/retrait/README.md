# NovaNet 07C · retrait des copies de l’intégrateur

[English](README.en.md) · [Rejeu](replay.md) · [Index historique](index.md) · [Empreintes](SHA256SUMS)

## Décision et reprise des sources

Le [retrait isolé](https://github.com/NaviStorm/NovaOS/commit/c2cc2f1e405ae28c66d6d3871f984492f8e9bb9c) enlève exactement les 41 copies sous `novaOS/user/ethernet` et les 30 sous `novaOS/tests/ethernet_v1`. Les 71 décisions sont détaillées [par chemin](decisions.json), avec lecteurs possibles, dépendances mesurées antérieurement et voisins conservés. Aucun chemin bloqué. Les sept verrous, le constructeur et les contrôles de production restent identiques. La branche de revue part de [07B](https://github.com/NaviStorm/NovaOS/tree/cebbfd50aafe000a883280943764f1b243cb7ea3), sur la lignée issue de `18148241348f8cff5bb464efe467b39a5eb64349`. Aucune décision d’intégration dans main.

Le [verrou](../../../novanet.lock.json) restitue aux mêmes chemins les objets de [NovaNet privé](https://github.com/NovaOS-Foundation/NovaNet/tree/2ec802c3eac30bafda509eaa32a383b2714567de). Les deux répertoires assemblés contiennent 128 fichiers vérifiés en contenu, mode et provenance. NovaNet en fournit 71, NovaOS 45, le SDK 11 et Drivers un. La notice `novaOS/LICENSE` reste en place et concorde avec le SDK. L’ordre Kernel, Net, Shell puis Drivers permet de vérifier les voisins sans dupliquer leur autorité.

### Lecteurs et références

- Les [117 pistes](recipes.json), dont 37 indices Git, précisent la route à suivre. Une inclusion statique, une branche conditionnelle ou un nom dans un patch ne prouve aucune exécution. Les entrées courantes utilisent [l’assemblage contrôlé](../../README.md), notamment les profils Make, les bancs hôtes et le registre à index privé. Le raccordement 07B couvrait déjà les chemins absents. Aucune adaptation de production supplémentaire.
- Le SDK lit `config_app` depuis `tcp_app`. Le parseur reste Shell. Le client lit aussi `echo`. Le test conditionnel de retrait DMA reste chez NovaOS avec les mécanismes Kernel. Les imports Python différés et les pairs ont besoin de leurs voisins, notamment `pair_tcp` et `cycle_vie`. Les bancs mixtes, `pair_auto` et `config_console` restent intégrateur. Pour une archive Git, un patch ou une recette de campagne, reprendre la révision de la campagne et ses entrées. Un export brut de la pointe ne constitue pas un assemblage.
- Le [contrôle local](evidence/readers.json) couvre les chemins de travail identifiés. Sur 79 pistes complémentaires, 78 concernent des fichiers suivis chez les fournisseurs. Le script ignoré 5E résout `port_qemu.py` relativement au répertoire courant. Garder son propre arbre pour la reprise. Dans chacun des arbres 5E, 5J, 5M et 5N, deux des quinze chemins présents divergent, `client.rs` et `service.rs`. OD garde les 71 copies identiques. Les quatre autres arbres secondaires n’ont aucun de ces chemins. Aucun de ces neuf arbres n’est migré ou nettoyé ici. Les consommateurs privés hors des emplacements examinés restent inconnus.
- Les [23 versions](navigation.json) restent intactes. Aux 19 pièces déjà protégées s’ajoutent le contrat de codec phase 2, la décision de transport phase 2 et les deux comptes rendus IPv4/ICMP des neuf démarrages. Leur valeur historique justifie ce choix même sans empreinte de campagne identifiée. L’index distingue 18 versions NovaOS et cinq versions SDK. Les 154 destinations et les bornes de 92 ancres de lignes ont été contrôlées dans Git. Les liens Foundation exigent un accès privé. Pour vérifier les 33 sommes 07B, lire aussi les deux guides vivants à la révision 07B. Les anciens manifestes restent inchangés.

## Qualification différentielle

Les [résultats enregistrés](evidence/checks.json) concernent le commit de retrait. Le contrôle final se rejoue sur la pointe publiée avec son propre reçu. Son SHA, son arbre et la somme du manifeste sont transmis séparément pour éviter une référence circulaire.

| Portée | Résultat et limite |
|---|---|
| Assemblage neuf | Même préfixe de travail, hors ligne. Le [second export](evidence/origin.json) utilise la livraison restaurée et un magasin NovaOS sans les 71 blobs, sans dépôt distant ni magasin alternatif. Même contenu et même reçu pour une révision donnée. |
| Admission | [58 refus](evidence/admission.json) avant compilateur, quatre refus de recouvrement en unité, un export positif depuis les objets et douze témoins de passage vers l’outil, dont Make parallèle. Les témoins arrêtent volontairement la commande. Les diagnostics peuvent signaler le premier propriétaire qui détecte un voisin invalide. Neuf tests communs réussis. |
| Registre | Neuf contrôles ABI et cinq contrôles des fiches réussis. Index privé de 862 chemins dont 55 Net, 48 sélecteurs, 257 fonctions, 17 domaines et douze paires FR/EN. |
| Hôte | Corpus effectivement contrôlé sur les deux parcours. Quatorze commandes interceptées par ISA. Aucune nouvelle exécution des suites réseau. |
| Réemploi | [Comparaison](evidence/comparison.json) et [produits nominatifs 07B](../evidence/comparison.json). Sur les 8 201 entrées de référence hors reçu, seule sa somme varie au retrait. Le reçu change avec la révision intégratrice. La pointe ajoute les preuves et les modifications de navigation autorisées. Le vérificateur compare les modes, les empreintes, les sept verrous, les entrées transitives, les options enregistrées par profil, les outils et caches au préfixe qualifié. Aucun changement de compilation identifié. |

Les 271 comparaisons reprises couvrent 49 sorties ARM, 51 Q35, 49 PCI, 56 et 58 sorties ordinaires respectivement AArch64 et x86_64, et quatre sorties SDK/Shell par ISA. Des profils peuvent partager un produit. Les 24 paires Darwin antérieures (13 ARM et 11 x86), les deux témoins vi seulement compilés et les 328 passages hôtes 07A (82 par arbre et ISA, ARM natif et x86 sous Rosetta) gardent leur portée initiale. Aucun nouveau produit système compilé. Aucun essai invité, matériel, visuel ou de performance. L’identité des entrées justifie de ne pas répéter ces campagnes.

Les empreintes dépendent du chemin. Les appels bruts échappent aux contrôles. La somme du reçu est locale, sans signature, et suppose un espace privé à rédacteur unique. Restent ouverts E0061 de `documentation_catalogue` (compilation en échec, tests non exécutés), deux ELF SDK 0.2.0 non reproduits, rustfmt 5U, libc++ Homebrew et le SIGTRAP historique hors profil inexpliqué. Les sept sondes et `stream_display` restent hors profil ordinaire. Aucun élargissement des profils expérimentaux. A8 fermé, R2 et utilitaires suspendus, gel de `33bfa7c6` maintenu.

## Conservation et retour

La [restitution ciblée](evidence/restoration.json) a précédé le retrait. Support externe identifié, trois chiffrés relus, déchiffrement privé de la seule livraison et vérification du bundle dans un dépôt neuf indépendant. Git strict valide 25 commits et 347 objets. Les deux arbres, les 100 empreintes, la correspondance historique, les 71 fichiers et la notice concordent, modes compris. La restauration globale 07A de 1 141 commits et 27 892 objets reste applicable à son périmètre de 126 références et dix arbres. Elle ne couvre pas automatiquement les commits ultérieurs. Le dépôt Git conserve la lignée de revue.

Pour revenir à 07B, utiliser sa révision immuable dans un contexte isolé et reconstruire un assemblage neuf. Pour une annulation durable après décision, soumettre en revue les inverses des seuls commits 07C, du dernier au retrait isolé inclus. Vérifier les 71 copies rétablies contre le verrou, refaire l’assemblage et le registre. Le fournisseur reste verrouillé en 07B. Ne pas écraser les arbres personnels, déplacer leurs références ou réécrire l’histoire.

## État de travail

Un seul chantier actif pour ce mandat sur la branche de raccordement NovaNet. Les 71 branches locales, les 52 branches GitHub et les dix arbres sont conservés. Les autres références portent des historiques, des travaux suspendus ou des revues distinctes. Aucun arbitrage de suppression dans ce lot. Les mesures initiales figurent dans le relevé des lecteurs. La clôture donne la pointe vérifiée, le minimum disponible observé et la mesure après nettoyage des restitutions privées et exports de test.

Les recettes 50 et 102 contiennent des en-têtes de patch. La recette 113 lit un dépôt Linux distinct. Le contrôle Shell ancien de la piste 1 a été remplacé en 07B pour les deux lecteurs réseau. Les identifiants de piste désignent le registre 07B figé. Les traces d’inclusion décrivent un graphe possible et les fichiers de dépendances documentent uniquement les profils mesurés.
