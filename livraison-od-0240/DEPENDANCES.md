# Provenance et licences

Le code OD et les tests ajoutés sont originaux, sous MIT comme components/.
Aucun source ou test GPL n’est incorporé. GNU coreutils 9.12 sert d’oracle et
de référence fonctionnelle. Son clone reste isolé dans build/od-reference,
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
