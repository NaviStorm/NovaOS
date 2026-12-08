# NovaKernel 04B · Raccordement proposé · 8 décembre 2026

[English](README.en.md) · [Construction courante](../README.md) · [Reproduction](replay.md) · [Manifeste](SHA256SUMS)

**Pour revue MOE.** Le raccordement fournit les 252 entrées du noyau à partir de NovaKernel. Les 118 chemins de produits comparés donnent les mêmes octets. Les 252 copies historiques sont conservées intactes. Aucune intégration dans main.

| Référence | SHA Git |
|---|---|
| Témoin NovaOS | `f1b0373a5811287064add8238c3b1483e42e60bd` |
| Assemblage technique mesuré | `fb3a24181d16a8d42cc44886c50edc3f7f4e930b` |
| [Livraison NovaKernel](https://github.com/NovaOS-Foundation/NovaKernel/tree/f3efc891e01352b49225941d15b74cb28be73910) | `f3efc891e01352b49225941d15b74cb28be73910` |
| Arbre livré | `db26e1aa7e8ecabe41cf119a62c73ea2fc7b73da` |
| Projection | `67872ae0c6697a20c015f500b5dd838fb9d63550` |
| Arbre projeté | `ecf99cd50335dad6584640056541587f05f895fa` |

Le commit de rapport ajoute preuves, outils de comparaison et documentation. Le reçu désigne toujours la révision effectivement assemblée. Le [quatrième verrou](../../novakernel.lock.json) ne fixe aucune version de l’intégrateur. Les trois verrous existants, CUT compris, restent inchangés. La construction de production ne charge aucun outil de preuve 04A et ne requiert aucun checkout Foundation propre. Elle requiert les objets et l’ascendance verrouillés.

## Origine et contrôle

L’assembleur exclut les 252 chemins avant extraction du tar NovaOS. Le [lecteur Kernel](../../novakernel_source.py) vérifie objets commit et arbres, ascendance, manifeste, inventaire, chemins, modes et contenus. Il crée chaque fichier exclusivement. Les neuf entrées de notices et attributs sont comparées en place. NovaSDK fournit la licence MIT commune et NovaOS les huit autres entrées. Le reçu commun apparaît après vérification des quatre composants. Une destination incomplète doit être abandonnée. Aucun téléchargement implicite.

**Contre-épreuve dans les deux sens.** Un objet Kernel absent bloque même avec toutes les copies NovaOS présentes. Inversement, [un magasin jetable](origin.json) sans aucun des 252 blobs historiques restitue les 252 entrées et préserve les 7 116 autres fichiers de la révision technique, vérifiés par objet et mode hors projection SDK. Dans cette seule simulation, Git signale l’objet volontairement absent de topologie5i.rs pendant l’archive, sort avec zéro et omet le chemin exclu. Le diagnostic exact est conservé. Le contrôle complémentaire de tous les fichiers restitués écarte une omission silencieuse. Aucun objet du dépôt réel n’a été retiré.

La frontière suppose une révision revue, des outils locaux fiables et un espace privé sans modification concurrente. Le reçu permet de contrôler les entrées importées. Il ne signe pas le poste ni les sorties. Les contrôles ne couvrent pas les appels bruts effectués volontairement en dehors des points d’entrée documentés.

## Consommateurs et préparation du retrait

La [matrice](consumers.json) relie chaque fichier aux objets identiques de la base, du candidat, de la projection et de la livraison. Elle distingue les dépendances observées, les chemins littéraux et les indices à examiner. Les six groupes de fichiers de dépendances couvrent 132 chemins Kernel distincts. L’absence d’un chemin dans ces listes ne prouve pas son inutilité. Les 389 références ou points d’entrée examinés dans les formats sélectionnés incluent documentation, profils conditionnels et recettes historiques. Les chemins construits dynamiquement exigent une revue de la recette.

| Consommateur | Accès et décision |
|---|---|
| Make, Cargo système, scripts de construction | Le graphe Make attend le contrôle des quatre composants avant compilation parallèle. Les cibles vi mémoire et modèles matériels étaient dépourvues de ce préalable. Elles le partagent désormais avec les autres entrées. |
| Constructeur mixte et services | Les 236 chemins kernel restent en place dans l’assemblage. build.rs, linker, ABI, clients, programmes Ring 3, services et profils sont inchangés. Les produits utilisateur alimentent le noyau. Aucun cycle ajouté. |
| Registre | Index Git temporaire alimenté depuis les verrous SDK et Kernel. Contrôle des deux verrous contre la révision déclarée et de la couverture de 862 chemins, dont 55 SDK et 239 Kernel. Aucun changement de l’index personnel. |
| 5U, 5W et VT-d | Les 15 fichiers 5U gardent leur workspace, leur verrou et leurs tests. Le noyau x86_64 et le diagnostic 5W lient cette bibliothèque. Le script de construction 5W vérifie aussi sa racine avant rustup. Employer la commande contrôlée `run` pour 5U et les outils directs. Garder les sorties hors des répertoires importés. |
| topologie5i.rs partagé | Conserver une restitution unique pour 5E (entrée, phase, tests passifs), 5I (lecteur), 5U, 5W (entrée, Ethernet et tests PCI) et le banc vtd_collectes. Les lecteurs conditionnels de préparation A8 et les essais de profils doivent rejoindre l’assemblage ou rester figés. |
| Recettes Git, preuves, archives | Les comparaisons A8, le rejeu vtd_collectes et horloge R05 lisent des révisions historiques. Rejouer chaque preuve à sa révision, avec son historique. Même règle pour les anciennes recettes SDK à trois dépôts. Ne pas substituer un export sans historique. |

**Retrait ultérieur uniquement.** Les 252 copies sont des candidats par identité de contenu. Aucun retrait n’est décidé. Avant décision individuelle, résoudre les lecteurs directs encore utilisés, les recettes de profil, les renvois et les preuves, vérifier une restauration applicable et construire sans les copies. Les neuf notices restent nécessaires. Le [relevé de conservation](qualification.json) réutilise la restauration 04A du même commit depuis le SSD, contrôlée par fsck strict et 286 empreintes. Les empreintes des trois archives chiffrées ont été relues en 04B. Aucune nouvelle restauration globale. Pour restituer un fichier, exporter son chemin depuis la base ou la livraison dans un emplacement neuf et vérifier mode, blob et SHA-256 de la matrice.

## Résultats

| Contrôle | AArch64 | x86_64 |
|---|---:|---:|
| Produits ordinaires dont noyau | 55/55 | 57/57 |
| Parmi eux, témoins 03C + bibliothèque | 42 + 1 | 42 + 1 |
| Structures publiques comparées | 16 | 16 |
| Lecteur 5I Darwin compilé | identique | identique |
| Bibliothèques 5U | cible nue identique | cibles nue et UEFI identiques |

Le PE standard 5W est également identique. Aucun amorçage. La [comparaison](comparison.json) inclut les empreintes, les entrées et les différences de construction. Les comptes désignent des chemins, parfois alias d’un même produit. Les témoins 04A sont applicables au profil ordinaire après égalité des listes de dépendances, déclarations de fonctionnalités, verrous, outils pertinents et empreintes. Les nouvelles paires au même chemin isolent l’origine des sources, les contrôles Make et l’entrée 5W. Les bibliothèques et le lecteur direct exercent le chemin partagé. Les 64 produits SDK autonomes restent couverts uniquement dans leur périmètre antérieur, sans nouvelle revendication.

Les [neuf tests d’assemblage](unit.txt) réussissent. Les [31 scénarios](gates.json) comprennent 26 refus attendus et cinq contrôles positifs, dont deux sentinelles qui sortent volontairement en erreur après preuve d’appel. Les erreurs Git injectées sont attendues. Le [registre](registry.txt) valide neuf essais ABI, les conventions et les 48 sélecteurs, puis cinq contrôles des fiches. Un historique étranger est refusé. Les [dispositions](layouts.json) concordent avec NovaSDK.

Le premier témoin 5U a échoué avec E0463. Le rustc Homebrew résolu par PATH ne contient pas core pour x86_64-unknown-none. Sélection explicite du compilateur stable déjà équipé pour les deux côtés, sans installation. Le registre conserve Apple Clang 21 pour l’écart libc++ Homebrew connu. Les [mesures](qualification.json) précisent les durées disponibles. Les deux anciens ELF SDK 0.2.0 restent non reproduits. Les empreintes restent sensibles aux chemins. La réserve rustfmt historique de 5U demeure, sans reformatage ni déclaration de réussite du script intégral.

Aucun rejeu QEMU, physique, de performances ou des combinaisons expérimentales. Les produits ordinaires identiques et l’absence de changement fonctionnel ne le justifient pas. Aucune extension des droits, aucun changement P9, aucun retrait, gel de 33bfa7c6 et fermeture A8 maintenus.

## État de travail

Une branche de raccordement active dans le dépôt existant. NovaOS passe de 67 à 68 branches locales et, après publication prévue, de 48 à 49 branches GitHub. Les dix arbres de travail restent en place, y compris les travaux suspendus. Aucun nettoyage historique. NovaKernel reste sur sa seule branche main. Le volume disposait de 517,50 Gio au départ. Les deux répertoires de comparaison occupaient ensemble 1,98 Gio avant le dernier contrôle documentaire. Le bilan de clôture donne la mesure après retrait des temporaires.

## Retour arrière

Avant intégration, reprendre la base et sa recette à trois dépôts dans un espace isolé. Après une éventuelle intégration, proposer sur branche de revue les commits inverses en ordre inverse, rapport puis raccordement. Vérifier les trois anciens verrous, reconstruire le témoin et contrôler les produits. Conserver les preuves, la branche et les dépôts Foundation. Aucune réécriture de main.
