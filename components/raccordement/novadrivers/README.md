# NovaOS v0.25.0 · Raccordement NovaDrivers 05B

[English](README.en.md) · [Construction](../README.md) · [Reproduction](replay.md) · [Manifeste](SHA256SUMS)

**Candidat pour revue MOE.** Un assemblage neuf fonctionne sans aucun des 165 blobs historiques. Les deux noyaux sont identiques aux témoins. Les copies restent dans NovaOS. Le retrait et l’intégration exigent chacun une décision. Aucun matériel supplémentaire n’est qualifié.

| Référence / Reference | SHA Git |
|---|---|
| NovaOS 04C | `53b4f40a147224782073e83781da569dac354ca0` |
| 05B mesuré / tested | `e2935deb7b8628983da5f97514979d0285cec0e8` |
| [NovaDrivers 05A](https://github.com/NovaOS-Foundation/NovaDrivers/tree/e362d17a641f6885f64853c5bf73e39f9bcebe25/migration) | `e362d17a641f6885f64853c5bf73e39f9bcebe25` |
| Arbre / Tree | `ebb480e87735611de257ebf0da54a7d14d546c84` |
| Projection | `bc05043d405fddbaa903f1c9953d6d6a72fa7082` |
| Arbre projeté / Projected tree | `bb50ec15ba53067a05f7385baff3d85a7a775966` |
| NovaKernel | `f3efc891e01352b49225941d15b74cb28be73910` |
| NovaSDK | `df8e59aafca7ca75aa57413f09644721fd7a99ec` |
| NovaFS | `f38b6404a2b0a7b14dabf732706744b76b408ebc` |
| NovaCoreUtils | `543aeb997dc2edca011e4ed5123c615a3c9eeb27` |
| CUT, laboratoire / lab | `d6f459e64b48bb3dfc6ef068b39308d23c481cfc` |

## Fourniture des sources

Le [cinquième verrou](../../novadrivers.lock.json) fixe les chemins, rôles, tailles, modes, objets et SHA-256. Les quatre précédents restent identiques. [L’assembleur](../../novacoreutils.py) exclut les copies NovaOS avant l’export, puis lit les objets locaux de la livraison et de sa projection ancêtre. Il vérifie leurs arbres, l’identité du sous-arbre novaOS, l’inventaire et l’empreinte du manifeste. Aucun téléchargement, suivi de branche ou recours au checkout Foundation. Les outils de preuve 05A ne participent pas à la construction ordinaire.

[Kernel et Drivers partagent les contrôles d’objets](../../projection_source.py). [Drivers](../../novadrivers_source.py) impose le préfixe novaOS, disjoint de NovaFS et des utilitaires, et vérifie les conflits de chemins avec SDK et Kernel. La notice MIT fournie par le SDK est comparée en place. Aucun second fournisseur ne la remplace. Dans les répertoires propres, seules les entrées prévues et les trois rapports historiques nommés sont admis. Dans les répertoires mixtes, le reçu fixe aussi les noms et types des voisins immédiats rencontrés sur les chemins importés. Il ne leur attribue aucune autorité supplémentaire. Garder les sorties et caches hors de ces répertoires.

Le [reçu mesuré](receipt.json) et sa [somme locale](receipt.sha256) distinguent la révision de l’intégrateur des cinq fournisseurs. Le reçu paraît après installation complète et validation. Les contrôles détectent une substitution accidentelle, les champs invalides et doublons. La somme ne signe rien. Un écrivain hostile capable de changer reçus, outils et sources reste hors du modèle. Employer un arbre privé à écrivain unique, des outils approuvés et des sorties séparées. Make attend le contrôle même sous `-j8`. Pour les entrées directes, employer `run` dans cet arbre. Un appel brut à Cargo ou rustc n’effectue aucune vérification du reçu.

## Résultats du 8 décembre 2026

[Comparaison nominative](comparison.json) · [Entrées directes](direct.json) · [Contrôles et durées](checks.json) · [Registre](registry.txt)

| Produits | AArch64 | x86_64 |
|---|---:|---:|
| Ordinaires, noyaux compris, reconstruits des deux côtés | 55 | 57 |
| Témoins reconstruits des deux côtés | 3 | 12 |
| Acteurs 4D par défaut reconstruits des deux côtés | 2 | 2 |
| Bibliothèques et modèles reconstruits contre les empreintes 05A | 8 | 8 |
| Binaires hôtes couverts uniquement par 05A | 16 | 16 |

Les **131 paires** ont les mêmes octets à chemin et outils constants. Les **16** reconstructions directes retrouvent les empreintes 05A. Les **32** autres résultats sont repris. En plus des 179 chemins, le PE standard 5W et ses dépendances concordent. La construction seule du contenu ELF E2400 retrouve l’empreinte du paquet historique avec son préfixe. Aucun paquet livré ni signature historique n’a été modifié. Les acteurs 4D ont utilisé des témoins publics temporaires.

La comparaison retrouve les 8 094 entrées de référence et explique les dix différences de l’arbre technique de 8 098 entrées, somme du reçu comprise. Le constructeur, les configurations et les dépendances compilées sont identiques. Vérification des 200 empreintes 05A, des 70 archives Cargo concernées, de Rust et Cargo 1.99.1, des 112 entrées externes recensées et des dépendances de compilation. Cela justifie la reprise des résultats hôtes de 05A, dont 152 tests réussis par architecture et par arbre sous Darwin ARM64 et x86_64 via Rosetta, avec un test ignoré par série. Ces exécutions restent historiques.

Le registre à index privé examine 862 chemins, dont 55 SDK, 239 Kernel et 107 Drivers. Neuf contrôles ABI réussis, en-têtes C/C++ compris, 48 sélecteurs, 257 fonctions et cinq tests des fiches. Les neuf tests communs d’assemblage réussissent. [48 cas ciblés](gates.json) couvrent sept témoins positifs et 41 refus. Les sentinelles confirment l’arrêt avant outil des entrées négatives testées, y compris Make parallèle, registre, 5W, catalogue, gestionnaire, 4D, modèle et paquet. Les refus internes de conflit ou d’objet sont aussi vérifiés directement.

La [preuve sans copies](origin.json) utilise un magasin jetable où les 165 blobs manquent réellement. Git signale un objet absent à l’examen de ce magasin volontairement incomplet. Le script contrôle ce diagnostic, le succès de l’export, les 165 imports et 6 990 autres chemins. Inversement, l’absence ou l’altération de l’objet Foundation bloque même avec les copies NovaOS présentes.

**Écarts corrigés.** Dans `72bacf47`, le contrôle de casse attendait les répertoires de tête sans énumérer leurs parents. Deux essais positifs ont échoué avant publication du reçu. `e2935deb` visite les parents, sans figer les sorties voisines de la racine. Les cas permanents vérifient l’orthographe canonique et refusent un changement de casse. Le premier inventaire documentaire interrogeait Git depuis un sous-répertoire et manquait la licence. Le relevé final repart de la racine. Le commit de rapport ajoute seulement documentation et preuves. [Contrôler la pointe](verify_tip.py) sur un nouvel export avant compilation.

## Préparation de 05C

La [matrice](consumers.json) conserve chaque chemin avec mode, empreintes, référence de restauration, lecteurs directs, pistes transitives, observations de dépendances, mentions et liens. Les correspondances textuelles, les inclusions possibles et les traces de compilation sont distinguées. 124 entrées ont une observation 05A. Une absence de trace ne prouve aucune inutilité. Les 62 recettes relevées incluent 28 indices Git à examiner. La recherche statique ne résout pas tous les chemins construits dynamiquement.

- Les huit lectures Kernel de sept fichiers partagés restent accessibles aux mêmes chemins. La sélection des programmes par le constructeur, y compris le second nom NVMe, est décrite dans la matrice. Le mécanisme privilégié et `build.rs` restent Kernel. Les contrats ABI restent SDK.
- Le catalogue hors UEFI utilise l’identité de laboratoire et NovaFS. Le test du gestionnaire lit le document système du cycle. E2400 utilise ethernet_v1. Les modèles lisent aussi Kernel. Backend, canal, services réseau, stockage bloc, session et disposition restent chez leurs producteurs. L’intégrateur matérialise les sources ensemble avant compilation. Aucun dépôt fournisseur ne verrouille en retour la nouvelle révision NovaOS.
- Réexaminer 131 sources ou recettes individuellement, six documents avec renvois relatifs, 26 vecteurs ou pièces de paquet et deux fichiers d’attributs. Garder les pièces signées et preuves tant que provenance, restauration et lecteurs ne sont pas réglés. Les trois `qualification*.txt` des deux bibliothèques sont **hors projection**, toujours chez NovaOS, avec huit renvois recensés. La matrice résout 197 destinations relatives à la base, dont 128 entrantes et 69 sortantes. Ce décompte ne certifie ni les ancres ni tous les liens externes. Prévoir des permaliens ou un index historique avant retrait. Les recettes figées restent à leur révision.
- La restauration indépendante 05A reste applicable aux mêmes objets. Support et trois fichiers chiffrés revérifiés. La restauration antérieure couvrait 122 références, 1 122 commits dont 86 privés et 27 652 objets. Celle de la livraison sans alternates a vérifié 57 commits, 656 objets, le manifeste et `fsck --full --strict`. Aucune nouvelle restauration globale. Avant tout retrait, revalider aussi les états locaux, les lecteurs suspendus et les preuves à la date de décision.

## Limites et retour arrière

Les préfixes absolus influencent certaines empreintes. Subsistent le SIGTRAP initial de 05A hors profil, de cause interne inconnue, les deux anciens ELF SDK 0.2.0 non reproduits, les réserves libc++ Homebrew et rustfmt 5U et les limites des profils expérimentaux. Aucun rejeu des campagnes de performance, de récupération, 4F, QEMU ou physiques. Aucune modification ABI, capacité, P9, droit matériel ou politique de sécurité. A8 fermé, gel de `33bfa7c6` et portages suspendus maintenus.

Avant intégration, continuer à utiliser la base 04C avec ses quatre fournisseurs et un arbre neuf. Après une éventuelle intégration, soumettre sur branche de revue les inverses des commits 05B du plus récent au plus ancien, sans réécriture. Recréer l’assemblage, vérifier les quatre verrous et comparer à 04C. Conserver les preuves à leur SHA. Aucun retour arrière ne demande de supprimer NovaDrivers.

## État soumis à revue

Les [neuf tests communs](unit.txt) incluent des refus attendus. Les messages Git relatifs aux objets absents y sont volontaires. Les durées de [checks.json](checks.json) sont des secondes par commande, tentatives initiales comprises. Plusieurs commandes se recouvrent. Les reçus d’un nouvel export changent avec le SHA NovaOS. Utiliser les anciens manifestes, notamment [04C à sa révision](https://github.com/NaviStorm/NovaOS/tree/53b4f40a147224782073e83781da569dac354ca0/components/raccordement/novakernel/retrait), dans leur arbre original.

Une seule branche de travail ajoutée, `codex/raccordement-novadrivers`. Le dépôt passe de 68 à 69 branches locales et la publication prévoit 49 à 50 branches GitHub. Les dix arbres existants sont conservés. Le chantier actif de migration ne justifie aucun retrait des autres références historiques ou suspendues. Le relevé de clôture donne la pointe publiée et la mesure finale après retrait des temporaires. Départ avec 515,60 Gio libres et réserve de 30 Gio maintenue.
