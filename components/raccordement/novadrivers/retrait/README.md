# NovaOS v0.25.0 · Retrait des copies NovaDrivers 05C

[FR](README.md) · [EN](README.en.md) · [Index](index.md) · [05B](https://github.com/NaviStorm/NovaOS/tree/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers) · [Assemblage / Assembly](../../README.md)

Les chemins des pilotes désignent l’assemblage vérifié. Pour consulter une ancienne campagne et suivre ses liens relatifs, ouvrir sa pièce dans l’index. Les six documents déplacés y retrouvent les trois comptes rendus de qualification restés dans NovaOS.

### Accès courant aux sources citées par la feuille de route, l’audit cryptographique et le gestionnaire

[nvme_driver.rs](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/nvme_driver.rs) · [admission.rs](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/libs/catalogue-pilotes/src/admission.rs) · [devices.rs](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/devices.rs) · [device_inventory.rs](https://github.com/NovaOS-Foundation/NovaDrivers/blob/e362d17a641f6885f64853c5bf73e39f9bcebe25/novaOS/user/device_inventory.rs) · [Catalogue](https://github.com/NaviStorm/NovaOS/blob/9ac2510853d98149863b2eb6079dd919a4e34ca8/novaOS/libs/catalogue-pilotes/README.md)

## Décision proposée à la MOE

Le retrait porte exactement sur **165 copies**. Les cinq verrous et les dépôts fournisseurs restent inchangés. La branche de revue regroupe 05B et 05C. Aucune intégration dans main.

[Inventaire nominatif](files.json) · [Restauration et contrôles](checks.json) · [Comparaison](comparison.json) · [Rejeu et retour arrière](replay.md) · [SHA-256](SHA256SUMS)

| Référence | Commit |
| --- | --- |
| Base de la lignée | `53b4f40a147224782073e83781da569dac354ca0` |
| Dernier état avec copies, lot 05B | `9ac2510853d98149863b2eb6079dd919a4e34ca8` |
| Retrait testé | `a863a01b669991e73988872da5eaa3acf41ba210` |
| [NovaDrivers](https://github.com/NovaOS-Foundation/NovaDrivers/tree/e362d17a641f6885f64853c5bf73e39f9bcebe25) | `e362d17a641f6885f64853c5bf73e39f9bcebe25` |

L’arbre du retrait testé est `5da9aaae8370f93cf37bf9ff4963ca2c6562f1a4`. La clôture ajoute le dossier de preuve. [Le vérificateur de pointe](verify_tip.py) calcule son SHA, son arbre et l’empreinte du manifeste sans référence circulaire. Le [reçu technique](receipt.json) change de révision NovaOS et de somme locale à chaque nouvelle pointe.

## Conservation et lecteurs

- La restauration ciblée du SSD indépendant a vérifié trois fichiers chiffrés, le bundle dans un dépôt distinct sans alternates, 57 commits, 656 objets, `fsck --full --strict`, les 200 empreintes de livraison et les 14 fichiers de reprise comparés. Les 165 chemins et la notice sont identiques en octets, modes Git et objets entre 05B, projection, livraison et restauration. Les 145 pièces privées de 05A et 80 de 05B ont été relues. La restauration globale des autres lignées reste celle de 05A. Les modes locaux et attributs de provenance macOS sont consignés en privé. Git ne restitue pas ces attributs du système hôte.
- Retrait de 131 sources ou recettes, 26 vecteurs ou pièces de paquet, deux règles d’attributs et six documents. Aucun chemin bloqué. [Contrôle des vecteurs](vectors.json) sur les originaux, la restauration et l’assemblage. Les 11 signatures Ed25519 passent, leurs 11 contre-épreuves échouent comme prévu. Les clés sont celles des exemples verrouillés. Profils, dépendances, charges ELF, machines, deux vecteurs DATA et octets réservés ont été vérifiés. Aucune signature créée. [Les attributs](export.json) et les deux exports Git concordent, y compris les binaires E2400. Aucun droit d’exécution supplémentaire.
- Conservation de `novaOS/LICENSE` et de `qualification-4b1.txt`, `qualification.txt` du catalogue et `qualification.txt` du gestionnaire. Le SDK fournit la notice commune dans l’assemblage. Les huit renvois vers les comptes rendus sont aussi accessibles directement en fin d’index.
- Sur 197 renvois, 12 liens courants sont corrigés, 113 restent dans leurs pièces indexées, 69 sortent des six documents déplacés et trois visent la licence conservée. Les deux ancres de ligne ont été contrôlées. L’[index](index.md) donne les destinations utilisables, notamment pour les pages elles-mêmes couvertes par des empreintes. Dans les pièces figées, les chemins relatifs peuvent manquer dans le checkout courant. Les documents Drivers isolés ont besoin du contexte NovaOS pour leurs liens transversaux. Aucun ancien manifeste réédité. Pour vérifier 05B, y compris ses points d’entrée de construction et de test depuis actualisés, utiliser le commit 05B. Pas de certification générale des sites externes.
- L’inventaire reprend les lecteurs possibles, séparés des entrées observées, et classe les 62 recettes, dont 28 avec indices Git. Les numéros de liens renvoient à la [matrice 05B](https://github.com/NaviStorm/NovaOS/blob/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers/consumers.json), à partir de zéro. Les comparaisons de révisions, patches et anciennes campagnes restent attachés à leur contexte. Le lecteur d’identifiants Linux conserve son entrée Git distincte. Les générateurs de vecteurs restent historiques.
- Les commandes actuelles passent par Make ou `run` dans l’assemblage. Les lecteurs 5E, 5W, catalogue, gestionnaire, 4D, modèles, E2400 et les inclusions du constructeur gardent leurs chemins. Les bibliothèques liées au noyau, les clients SDK et les dépendances mixtes identité, réseau, stockage, session et tests restent servis dans le même ordre. Aucun cycle ajouté. Le registre superpose les trois projections concernées dans son index privé. Le test 05B lisait directement `device_inventory.rs` dans le checkout. Il lit maintenant l’objet témoin immuable. La fixture commune refuse de compléter un import manquant depuis le checkout.
- Les neuf arbres secondaires gardent leurs fichiers et états propres. L’examen local des liens, chemins de recettes, chemins construits et fichiers ouverts n’a identifié aucun lecteur suspendu dépendant des copies retirées. L’avertissement de montage SMB de Time Machine est étranger aux fichiers locaux examinés. L’examen porte sur les emplacements et consommateurs connus.

## Qualification différentielle

| Preuves binaires réutilisées | AArch64 | x86_64 |
| --- | ---: | ---: |
| Entrées de sources et dépendances comparées en 05C | 851 | 879 |
| Paires ordinaires 05B, noyau inclus | 55 | 57 |
| Témoins et acteurs 4D appariés en 05B | 3 + 2 | 12 + 2 |
| Reconstructions 05B comparées à 05A | 8 | 8 |
| Binaires hôtes de 05A | 16 | 16 |

Les deux assemblages neufs concordent sur 8 108 fichiers inchangés. Les écarts portent sur deux contrôles de test, la navigation, les preuves et la provenance du reçu. Le [comparateur](products.py) vérifie les entrées nommées, les répertoires, les modes, les 112 dépendances mixtes, les 70 archives Cargo et les versions Rust. Les 40 sorties intermédiaires citées par architecture sont rattachées aux empreintes 05B. Les [produits nominatifs](https://github.com/NaviStorm/NovaOS/blob/9ac2510853d98149863b2eb6079dd919a4e34ca8/components/raccordement/novadrivers/comparison.json) incluent les deux noyaux, le témoin PE 5W en supplément et la charge E2400. Les 179 résultats binaires proviennent des campagnes à chemin et profil constants. Aucun produit concerné ne requiert de reconstruction en 05C. Cette conclusion ne garantit pas des octets identiques après changement de préfixe.

Nouveaux contrôles hors ligne réussis, avec les cinq fournisseurs. Le [dépôt témoin](origin.json) est privé des 165 objets historiques et l’assemblage vérifie 7 021 autres chemins. Neuf tests communs, [48 cas ciblés](gates.json) identiques avant et après retrait, sept témoins positifs et 41 refus. Les sentinelles signalent leur lancement par une sortie volontairement non nulle. Les refus contrôlés précèdent l’outil, y compris sous Make parallèle. Un import en échec ne publie aucun reçu valide. Le [registre](registry.txt) couvre 862 chemins, neuf tests ABI dont les en-têtes C/C++, 48 sélecteurs, 257 fonctions, 17 domaines et cinq tests sur les 12 paires de fiches. Un conflit de nom dans l’enregistrement privé des durées a interrompu le premier enchaînement. Le relevé antérieur est intact et la vérification des signatures a réussi sous un nom distinct.

Le premier vérificateur de pointe (`37cef9af312d90c968e1712551bdb6a8a84af17b`) a refusé à tort les attributs. Il comparait les tuples Python aux listes relues depuis JSON. La correction compare les octets sérialisés au relevé original inchangé. Le [test permanent](test_record.py) accepte ce relevé et refuse une valeur modifiée. Les commits de clôture ne touchent que le dossier de preuve.

Les appels bruts à Cargo ou rustc, les changements d’arbre par un script et un écrivain hostile restent hors garantie. La somme du reçu détecte une substitution accidentelle. Elle ne signe rien. Exiger un arbre privé à écrivain unique. Les 152 tests hôtes réussis et un ignoré par architecture et arbre en 05A restent historiques. Réserves inchangées sur le SIGTRAP initial hors profil, libc++ Homebrew, rustfmt 5U, deux anciens ELF SDK 0.2.0 non reproduits et les profils expérimentaux. Aucun rejeu QEMU, physique, performance ou ancienne campagne. Aucune activation, modification d’ABI, de capacité, de P9 ou de `build.rs`. A8 fermé, gel `33bfa7c6` et portages suspendus maintenus.

Un seul chantier actif. Les 69 branches locales, 50 branches GitHub et dix arbres sont conservés pour préserver les lignées et travaux suspendus. Espace initial de 515,01 Gio, réserve de 30 Gio maintenue. Les mesures intermédiaires figurent dans les contrôles. La mesure après retrait des temporaires et l’identité distante finale sont communiquées à la clôture.
