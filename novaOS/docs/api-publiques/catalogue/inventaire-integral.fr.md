# Catalogue des API · extraction étendue

[Recherche hors ligne](../reference/catalogue.fr.html) · [Couverture par module](../reference/couverture.fr.html) · [Manuel natif](../reference/manuel.fr.md) · [English](inventaire-integral.en.md)

Ouvrir `reference/index.html` dans un navigateur prenant en charge les scripts locaux et `DecompressionStream("gzip")`. La recherche porte sur les API natives, les fiches historiques et les observations des SDK. Choisir un fournisseur, un module, une édition, un profil ou une lettre puis lancer la recherche. Une fiche présente les observations disponibles pour son identifiant. Un lien conservé vers une ancienne fiche ouvre toujours sa référence détaillée.

## Interpréter une observation

Un identifiant désigne un objet dans une source et une projection déterminées. Un appel système Linux, son enveloppe libc, le nom normatif POSIX et la fonction importée en Swift peuvent décrire des aspects différents d’une même opération. Leur rapprochement demande une comparaison de contrats. Une méthode et une macro homonymes restent consultables séparément. Une observation dans un SDK atteste sa présence dans cette édition. Les dates, architectures disponibles en production, comportements, erreurs et remplacements exigent des preuves distinctes.

Le profil `metadata` de Microsoft désigne la lecture d’un assemblage ECMA-335. Les attributs de cibles et les minima Windows apparaissent lorsqu’ils sont déclarés sur un membre. Les versions d’assemblage, de paquet, de namespace GIR et d’OS suivent des axes différents. Les éditions de glibc indiquent également le répertoire ABI de la distribution source. Un export ELF peut être destiné à l’implémentation. La présence d’une déclaration dans un en-tête système ou une projection du compilateur ne suffit pas à établir qu’un éditeur documente ou stabilise ce contrat.

La colonne de rapprochement de la couverture compte les unités du périmètre décrit dans le manifeste. Elle comprend les variantes conservées sous un identifiant commun. Les en-têtes refusés, les modules inaccessibles et les exclusions de visibilité sont consignés avec leur motif. Les domaines sans revue restent sans classement. Les correspondances natives examinées renvoient à la fiche historique et au contrat NovaOS concerné.

## Sources et reproductibilité

Le catalogue historique conserve ses scripts, ses schémas et les preuves des 9 257 identifiants de départ. Le répertoire `integral/` ajoute un manifeste par collecteur et édition ainsi que des objets JSON Lines compressés. Chaque ligne contient l’identifiant, le nom qualifié, la nature, la déclaration disponible et un objet de faits. L’empreinte porte sur les octets JSON Lines non compressés, triés par identifiant. Les deux langues lisent les mêmes données. [Entrées distantes verrouillées](integral/inputs.lock.json) · [Conditions des fournisseurs](licences/README.md)

- **Apple.** Le collecteur Swift interroge chaque framework de premier niveau et Darwin, sur chaque cible et édition. Les modules préfixés par un soulignement dont le contrat public reste incertain sont consignés. Les projections C et Objective-C parcourent aussi les frameworks imbriqués du SDK courant. Les outils Apple et les anciens SDK proviennent d’une installation locale autorisée. Les textes DocC, les SDK et les sources des éditeurs restent sur les systèmes d’origine.
- **Windows.** Le lecteur examine les assemblages Win32 et Direct3D du paquet verrouillé ainsi que WinRT dans windows-rs. Il conserve les types, membres publics, surcharges, constantes, signatures CLI décodables, propriétés et événements associés à un accesseur public. Les déclarations spécifiques d’architecture partagent une identité lorsque leur contrat nominal coïncide. Les variantes et les attributs disponibles restent consultables.
- **Linux et POSIX.** L’inventaire source parcourt toutes les tables de numéros d’appel `.tbl` concernées et les en-têtes UAPI de la livraison Linux. Il conserve le contexte conditionnel des macros et les types nommés reconnus. L’extraction Clang des en-têtes exportés par Debian complète cette vue sur les deux ABI. Les listes de symboles versionnés de glibc, ses en-têtes, les en-têtes musl et les index bibliographiques POSIX ont chacun leur propre périmètre. La liste des pages POSIX comprend les alias. Le lecteur facultatif de l’Issue 8 accepte un arbre HTML local autorisé. Une édition absente ou une acquisition interdite reste un écart déclaré.
- **Bibliothèques et standards.** Les registres Khronos fournissent types, membres nommés, commandes, valeurs, alias et conditions des fonctionnalités principales et extensions. Les méta-objets Qt complètent les projections C++ par les propriétés, signaux et slots des classes reliées à un en-tête public. Le lecteur QML rapproche les exports nommés des déclarations qmldir et qmltypes, avec leurs propriétés, méthodes, énumérations et signaux. Les GIR fournissent interfaces, propriétés, signaux, signatures et versions déclarées. Les métadonnées d’introspection installées peuvent aussi contenir des entrées marquées indisponibles pour les liaisons automatiques.

## Régénération et évolution

Les commandes partent de la racine du dépôt avec Python 3.12 ou ultérieur. Définir `NOVAOS_TMPDIR` sur un répertoire de campagne privé disposant de la réserve prévue. La construction du site à partir des objets Git fonctionne hors ligne. Les données du SDK local ne sont requises que pour rejouer leur extraction.

```sh
scripts=novaOS/scripts/inventaire_externe
python3 -B "$scripts/reference_api.py" build
python3 -B "$scripts/reference_api.py" verify
python3 -B "$scripts/integral/audit.py" website
python3 -B "$scripts/integral/history.py" diff Khronos Vulkan registry --against 1.3.296 --edition 1.4.363
```

Pour reproduire les collectes, exécuter le [protocole commun](reproduire-integral.md). Pour ajouter une édition, verrouiller ses entrées, produire un nouveau manifeste, relire les écarts, conserver les anciennes observations et régénérer les index et les deux manuels. Un nouveau SHA d’entrée doit donner lieu à une revue de provenance. Un écart d’observation entre deux éditions exige une source supplémentaire avant de conclure à une suppression. Les adaptateurs et l’implémentation de NovaOS suivent leur propre qualification.
