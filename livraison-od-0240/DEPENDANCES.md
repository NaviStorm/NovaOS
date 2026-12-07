# Provenance et licences

Le code OD et les tests ajoutés sont originaux, sous MIT comme components/.
Aucun source ou test GPL n’est incorporé. GNU coreutils 9.12 sert d’oracle et
de référence fonctionnelle. Son clone restauré reste isolé dans OS-archives/od/reprise-20261207/build/od-reference,
hors des archives de code NovaOS.

macOS : Rust std/alloc/core (MIT ou Apache-2.0), libSystem Darwin pour les
fichiers, flux, signaux et locales. Aucun exécutable Linux ni subprocess GNU
n’est invoqué par le programme OD. GNU est invoqué seulement par les bancs.

NovaOS : core/alloc, nova-exec-client et nova-cli MIT. Le client utilise
l’ABI native et ses canaux existants. Les dépendances transitives verrouillées
sont inventoriées dans licences-dependances.json, à partir des Cargo.toml locaux
et des checksums Cargo.lock : cfg-if, dlmalloc, spin, unicode-width ; libc et
windows-sys/windows-link figurent dans la résolution conditionnelle de dlmalloc.
La présence dans Cargo.lock ne signifie pas leur liaison sur une cible nue.
Les ELF sont contrôlés pour l’absence de PT_INTERP/PT_DYNAMIC et de segment WX.

Le provisionneur fictif, outil hôte séparé d’OD, réutilise novaos-identity MIT
et NovaFS MPL-2.0 par leurs API publiques de laboratoire. Il ne modifie aucune
de ces bibliothèques. Ses dépendances cryptographiques et leur inventaire
transitif figurent dans licences-dependances.json (71 entrées avec les résolutions
conditionnelles des deux workspaces). Les notices sont dans notices/. Les
licences à choix multiples sont utilisées sous leur option MIT ou Apache-2.0 ;
la mention alternative LGPL de r-efi n’impose pas ce choix. Les notices Rust
hôte et natif correspondent aux deux toolchains de construction. Le signataire OpenSSL du
laboratoire est un outil de qualification ; aucune clé privée n’entre dans
les sources, le binaire OD ou les archives publiques.

La reconstruction des archives nécessite le monorepo à la base documentée,
avec les fichiers OD fournis. Elles ne prétendent pas être un SDK autonome.

Toolchains utilisées : hôte Rust/Cargo Homebrew 1.100.0 ; natif Rust/Cargo
stable 1.99.1. Les premiers .build.json natifs relevaient par erreur le Cargo
hôte pour leur champ informatif cargo ; la commande de compilation était bien
rustup run stable cargo. Cette métadonnée est corrigée dans le générateur ;
les anciennes preuves sont conservées, avec cette rectification explicite.
Les binaires et leurs empreintes ne sont pas affectés.


Contrôle de reprise du 7 décembre 2026 : les 71 résolutions externes des deux Cargo.lock correspondent à l'inventaire, checksums et notices relus. nova-system 0.2.0 est une dépendance locale MIT de la base commune actualisée, sans nouveau paquet externe. Le correctif Darwin utilise seulement fcntl, close et write de libSystem et un constructeur Mach-O ; aucune dépendance supplémentaire.

## Dépendance historique de signature

Le signataire fictif conserve son emplacement privé historique, utilisé en lecture seule par prepare-qemu.py. Aucune nouvelle donnée ni preuve n’y est accumulée. Sa clé publique est contrôlée contre les images archivées ; seules signatures, manifestes, paquets et empreintes publiques sont exportés. Le chantier OD signale cette dépendance à la coordination MOE. Son déplacement ou retrait relève d’un contrôle distinct des consommateurs des autres chantiers suspendus ; il n’est pas effectué par cette livraison.

Les constructions réutilisent les crates déjà présentes dans le cache Cargo compatible, en mode offline pour les cibles natives. Les nouvelles cibles, intermédiaires de liaison, bibliothèques d’injection et temporaires de campagne se trouvent dans OS-build/od. Aucun binaire n’est installé dans les répertoires système du Mac.

Fermetures différées : lib/close-stream.c et lib/closeout.c de gnulib ont été examinés à la révision 106e9b2384d08a1696fcbd40cbab52237943f208 référencée par coreutils 9.12. Provenance et SHA dans references-gnulib.json. Ces fichiers GPL restent uniquement dans OS-archives/od/reference-gnulib-106e9b23 ; aucun de leurs textes ou code n’est copié dans les composants MIT.

## Outils hôtes du banc QEMU

`dependances-banc-python.json` recense les distributions installées dans l’environnement Python 3.11 du banc, leurs versions, dépendances déclarées et licences de métadonnées. pyfatfs 1.1.0 et fs 2.4.16 (MIT) fabriquent les supports FAT jetables. virt-firmware 26.10 (GPLv2) lit les magasins UEFI ; il reste un outil hôte séparé, sans code copié dans OD ni paquet Python redistribué. Ses dépendances incluent cryptography 50.0.2 (Apache-2.0 ou BSD-3-Clause), pefile 2024.8.26 (MIT), PyYAML et requests, avec leurs transitives recensées. QEMU, xorriso, OpenSSL, mandoc et Limine sont des outils de qualification distincts ; les licences du chargeur restent incluses dans ses images jetables. Aucun binaire Linux n’est ajouté au produit.

La reprise complète aussi le contrôle des signaux par `sigaction`/`signal`, toujours fournis par libSystem Darwin. Les signatures sont vérifiées avec le SPKI public à chaque relecture de paquet. Les réglages du Mac et de Synology ne sont pas modifiés.
