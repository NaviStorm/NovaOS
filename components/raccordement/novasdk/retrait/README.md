# NovaSDK 03C — Retrait des copies du monorepo

[English](README.en.md) · [Construction](../../README.md) · [Rejeu et restauration](replay.md) · [SHA-256](SHA256SUMS)

**Candidat pour revue MOE.** Base intégrée `ee372d682aa18fe2322f0659c8d142e2ecc3adb9`. Les deux architectures donnent les mêmes octets après retrait. Le lot ne modifie ni main ni les dépôts Foundation. Une décision distincte reste nécessaire pour intégrer la branche.

## Périmètre et conservation

Le [registre nominatif](files.json) donne pour chacun des 123 chemins le mode, le blob, la taille, le SHA-256 initial, la décision, les accès et les indices de dépendance. Chaque chemin est identique dans la base, la projection et la livraison [NovaSDK verrouillée](https://github.com/NovaOS-Foundation/NovaSDK/tree/df8e59aafca7ca75aa57413f09644721fd7a99ec). Le [reçu de restauration](recovery.json) rattache chaque ligne à la même sauvegarde. Sur le SSD indépendant identifié, vérification des empreintes chiffrée et claire, restauration privée neuve, contrôle du bundle et fsck complet strict. La livraison restaurée couvre les 123 entrées. Le bundle conserve 79 commits et 827 objets. Aucun secret publié.

- **83 retraits** dans `5ba7961e35bc32ccdd5a7927404d06fedb825c4e`. Bibliothèque et en-têtes, ABI et génération, porte utilisateur, contrats partagés, clients, script de liaison et témoins. Leurs consommateurs retrouvent le chemin d’origine dans l’assemblage. Le contrôle préalable et le registre figurent dans `072e5e82e389e8905693148d46f8bf4c6e6e325e`.
- **40 conservations** pour la licence MIT, quatre éléments de distribution et 35 documents, fiches, exemples ou preuves. Parmi ces 40, 21 restent identiques et 19 documents ont uniquement des liens adaptés dans NovaOS. Les originaux complets restent accessibles dans les deux historiques. Le paquet 0.2.0 a été vérifié avec son assembleur de livraison, sans réédition.
- Les [changements nominatifs](checks.json) incluent les contrôles du commit `380e86b638edbd07afb22a839a0f09092de2e451` et la navigation de `169ee2d85f0e4df7e3b6c64842a6d4d4045e9cfd`, révision reconstruite. Les ajouts de rapport et de preuves sont isolés ensuite. [377 renvois dans 72 documents](links.json) visent les fichiers originaux de 03B. Vérification locale des cibles Git et des bornes de 82 renvois de lignes. Aucun contrôle HTTP de chaque page privée. Lire les anciens manifestes et recettes à leur révision.

## Consommateurs

L’assembleur 03B exclut déjà les 123 chemins de l’export puis crée chaque entrée depuis son objet Git vérifié. Cela s’applique aussi aux 40 chemins conservés. Par exemple, le registre Markdown généré retrouve ses liens relatifs d’origine dans l’assemblage. Le reçu final identifie les quatre révisions. Aucun repli sur OS, téléchargement implicite ou dépendance au contenu courant du checkout SDK. Utiliser un assemblage privé neuf sans autre écrivain. Les contrôles supposent fiables le verrou, les scripts et l’hôte. Le reçu n’est pas signé.

| Entrée | Chemin pris en charge |
|---|---|
| Make, Cargo, rustc | Après assemblage, les cinq entrées Cargo et deux modèles rustc du lot 03B dépendent de sources-check, y compris en parallèle. Le banc mémoire vi indépendant importe buffer, gap et history. Pour tout appel direct, travailler dans cet assemblage et conditionner la commande au succès de `python3 -B components/novacoreutils.py check`. Cargo ou rustc seuls ne vérifient pas le reçu. L’arbre OS brut ne fournit plus le workspace complet. |
| Noyau et services | Le constructeur inchangé lit les contrats, lie les services et construit les clients aux chemins relatifs habituels. Le dispatch, les contrôles de droits et les politiques restent dans NovaOS. Les fichiers Cargo confirment 19 entrées SDK de bibliothèque et 16 du noyau par cible, avec recoupements. Ils ne tracent pas tout le constructeur. |
| Shell, vi, utilitaires, stockage | nova-cli importe vi_wire et les clients partagés. Les 23 sources CoreUtils repérées utilisent nova_cli. Aucun motif SDK recherché dans le moteur NovaFS importé. Le client et les témoins T3 restent distincts du moteur. Les trois verrous restent identiques, CUT facultatif compris. |
| ABI, fiches et exemples | Utiliser [le contrôle groupé](../../../check_sdk_registry.py) dans l’assemblage avec le dépôt NovaOS complet. Un simple index courant aurait omis des sources retirées du balayage des sélecteurs. Un index privé charge la révision du reçu et superpose les 123 entrées du verrou. Le test voit 862 chemins Rust et assembleur dont 55 du SDK, avant ses exclusions habituelles. Il conserve le périmètre historique NovaOS et SDK. Les autres projections Foundation ne deviennent pas des sources suivies de cet index. |
| Recettes figées | Les exports Git, campagnes instrumentées et recettes qui supposent une copie suivie demandent leur commit original. Cela inclut les appels directs du registre des campagnes input_6d, Ethernet et T5. Ne pas exécuter ces anciennes commandes contre le checkout actuel. Pour une nouvelle mesure, partir de la recette courante et déclarer les écarts. |

L’[inventaire des consommateurs](consumers.json) complète [03B](../consumers.json). Sur la révision reconstruite, 132 chemins de code ou recettes ont une référence directe candidate, 58 une piste indirecte et 98 uniquement un motif. Les liens intermédiaires peuvent être documentaires. Les lignes Git signalent une revue, y compris de possibles commentaires. Les dépendances calculées dynamiquement ou les scripts privés externes ne sont pas prouvés par cette recherche. Les chemins relatifs restent fournis en totalité. Une recette dépendante de Git doit être examinée avant réemploi. Aucun ancien banc n’est requalifié sur cette seule base.

## Qualification différentielle

[Comparaison nominative et reçus](comparison.json) · [Contrôles, dispositions et durées](checks.json)

| À chemin et outils constants | x86_64 | AArch64 |
|---|---:|---:|
| Produits SDK identiques | 32/32 | 32/32 |
| Produits système identiques, noyau et catalogue compris | 42/42 | 42/42 |
| Bibliothèque du workspace supplémentaire | 1/1 | 1/1 |

Constructions hors ligne à froid de la base, du retrait puis de la révision documentée pour couvrir les changements de chemins, de génération et de contrôles. Les 150 paires ont été comparées octet par octet. Chaque empreinte correspond aussi à 03B. Les tables de dépendances observées restent identiques. Réutilisation des preuves antérieures uniquement dans leur périmètre. Aucun changement de build.rs, des 48 sélecteurs, des types, erreurs, capacités, IPC ou du format P9.

Neuf tests d’assemblage et essais externes réussis. Refus de dépôt, objet ou reçu manquant, révision, contenu ou mode incorrect, lien interdit et destination occupée. Contrôle avant compilation sous make -j8 avec témoins aux frontières. Import depuis un dépôt nu sans branche, export CUT séparé. Neuf tests ABI, cinq tests de fiches, matrice exacte, 257 fonctions recensées, 17 domaines et 12 paires bilingues. Trois tests Rust hôte et vérifications C11/C++, dispositions et exemples ELF des deux cibles réussis.

**Écarts expliqués.** Un conflit de nom du relevé de durée a interrompu sa sauvegarde après construction du témoin. Les produits et l’état initial étaient intacts. Le Python système trop ancien ne prend pas en charge le filtre tar. Utiliser Python 3.12+ pour Make. Clang++ Homebrew 23.1.7 échoue dans les en-têtes libc++ du test autonome C++11, y compris sur la base. Le profil de référence utilise Apple Clang 21 pour ce test. Les fiches lancées isolément ne retrouvaient pas une preuve Git NovaFS. Le contrôle groupé leur fournit désormais l’historique et passe. Aucun assouplissement des assertions.

**Limites.** Neuf produits SDK par cible sont sensibles au chemin dans la comparaison historique. Deux anciens ELF 0.2.0 restent non reproduits. Aucun essai invité ou physique, de performance, de panne ou de profil expérimental supplémentaire. L’identité des produits et des contrats ne justifiait pas ces campagnes. Aucune promotion de T3, OD, CUT ou des profils réseau. Gel de 33bfa7c6 maintenu. A8 fermé.

## État du dépôt

La base est main sur GitHub. La branche locale main était déjà en retard de 22 commits, sans divergence. Elle reste intacte. Le lot utilise une branche active de revue parmi 67 références locales et 48 distantes de branche, sans création ni retrait de worktree (10 au total). Les autres références et arbres conservent leurs historiques et travaux suspendus. Réserve observée supérieure à 30 Gio. Les chemins de construction temporaires sont propres au lot. Le bilan de clôture mesure leur retrait après conservation des preuves.

## Retour arrière

Avant intégration, rester sur la base. Pour annuler la série publiée, identifier sa pointe revue et contrôler `git log --first-parent --reverse ee372d682aa18fe2322f0659c8d142e2ecc3adb9..<pointe>`. Sur une branche de revue propre, inverser chaque commit du seul lot par `git revert <sha>`, du plus récent au plus ancien, rapport compris. Arrêter en cas de conflit. Vérifier la restitution des 123 chemins de la base, les verrous, le constructeur et un assemblage neuf. Soumettre le retour à la MOE sans réécriture d’historique.
