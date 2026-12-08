# Composants utilisateur

[NovaCoreUtils](https://github.com/NovaOS-Foundation/NovaCoreUtils) est la référence des utilitaires migrés. [Préparer l’assemblage hors dépôt](raccordement/README.md) avant toute recette ci-dessous. Le répertoire `coreutils/` existe dans cet assemblage. Le [raccordement NovaFS en revue](raccordement/novafs/README.md) fournit le moteur par SHA dans le même export. CUT reste une option de laboratoire séparée.

Les commandes, bibliothèques et futurs composants livrent ensemble contrats, aide, erreurs utilisateur, manuels, versions et exemples français/anglais. [Critères transversaux](../novaOS/docs/api-publiques/recette.md)

Le workspace Cargo construit un ELF Rust `no_std + alloc` par programme, pour x86_64 et AArch64. Le shell et les commandes utilisent la bibliothèque native de NovaOS.

| Répertoire | Contenu |
|---|---|
| `shell/` | Analyseur et exécuteur partagés par le terminal, les fichiers et `nsh -c`. Édition UTF-8, variables, conditions, boucles, globbing et délégation de capacités. Tab complète les commandes et les chemins. L’historique est privé à la session. [Commandes du terminal et portée de ps/top](../novaOS/docs/nsh-v0.16.3.md) |
| `vi/` | Éditeur modal UTF-8 dans son propre ELF. Le terminal garde l’entrée série et confirme chaque autre destination de sauvegarde. [Chemin de lecture et mesures](../novaOS/docs/vi-v0.16.4.md) · [Rendu et essais dans UTM](../novaOS/docs/vi-v0.16.2.md) · [Commandes et protections](../novaOS/docs/vi-v0.16.1.md) |
| `coreutils/` | Programmes isolés `pwd`, `ls`, `cat`, `head`, `mkdir`, `rm`, `rmdir`, `cp`, `mv`, `touch`, `more`, `wc` et `tail`. L’ELF `probe` sert à la qualification. |
| `libraries/` | Catalogue, protocole de lancement, attente, flux de texte et accès au client IPC commun. |

Depuis la racine, `make -C novaOS ARCH=x86_64 cli` ou `make -C novaOS ARCH=aarch64 cli` ouvre le terminal. Le manifeste produit l’exécutable `nsh`. Le paquet de construction fournit aussi le nom historique `shell.elf`. Un interpréteur de remplacement peut utiliser les mêmes interfaces natives. [Terminal USB 6E](../novaOS/docs/nsh-6e.md) · [USB terminal](../novaOS/docs/nsh-6e.en.md) · [Scripts et tests](../novaOS/docs/nsh-scripts-v0.16.0.md) · [Commandes natives](../novaOS/docs/cli-v0.15.1.md)

La licence MIT couvre le shell, les commandes et leur bibliothèque. Les dépendances conservent leurs avis de licence. [Licence](LICENSE)
