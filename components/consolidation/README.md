# Consolidation de l’intégrateur NovaOS

[English](README.en.md) · [Assemblage](../raccordement/README.md) · [Rejeu hors ligne](offline.md) · [Catalogue et registre](catalogue.md)

## Qui modifie quoi

NovaOS garde durablement la bibliothèque `nova-cli`, les douze modules ci-dessous sous `components/libraries/`, ainsi que `components/Cargo.toml` et `components/Cargo.lock`.

```text
command.rs          console.rs               directory.rs
documentation.rs    documentation_iana.rs    documentation_locale.rs
focused_input.rs    lib.rs                   options.rs
process.rs          terminal_decode.rs       terminal_key.rs
```

Le manifeste réunit quatorze commandes CoreUtils, nsh et vi. Des clients d’exécution et le constructeur système utilisent aussi cette arborescence. Un déplacement chez Shell ou CoreUtils imposerait à d’autres consommateurs une dépendance supplémentaire. Modifier les modules communs ici, puis vérifier les consommateurs touchés dans l’assemblage. Le module voisin `vi_wire.rs` appartient exclusivement au SDK. Le modifier chez NovaSDK et revoir son verrou. Conserver les chemins relatifs et les neuf verrous. Le laboratoire CUT est une variante distincte du raccordement CoreUtils.

Les sept projets réservés restent sans import propre. Les [deux propositions de profil](profile/README.md) ([anglais](profile/README.en.md)) sont des brouillons pour le futur dépôt public d’organisation. Leurs liens de langue visent leur destination après publication.

## Bascule proposée, soumise à revue

1. Identifier F par son SHA complet et son arbre. Vérifier la restauration indépendante, les références latérales, les neuf fournisseurs, les routes Git effectives et la désactivation de la synchronisation historique. Relire le diff publiable et la taille des objets. Publier, sur décision distincte, la seule branche de revue `codex/consolidation-finale` de NaviStorm/NovaOS, avec URL GitHub explicite et un seul refspec. Vérifier F sur cette branche. Ne pousser ni tags ni références auxiliaires.
2. Après acceptation, relire la base publique. En cas de divergence ou de règle incompatible avec le SHA exact, arrêter pour arbitrage. Respecter les protections de main et préparer exclusivement une avance rapide vers F. Relire SHA et arbre après chaque publication. Une protection de branche, une revue et la génération de Pages sont trois opérations distinctes. Conserver la publication Pages existante en l’état.
3. Sur autorisation distincte, préparer NovaOS-Foundation/NovaOS privé, vide, sans initialisation automatique. Avant le premier envoi, désactiver et vérifier Actions au niveau du dépôt. Le workflow de transition existe dans l’histoire importée. Vérifier les règles d’accès et de protection applicables, y compris au premier envoi. Arrêter si elles imposent une autre histoire. Publier uniquement F vers main. Récupérer indépendamment et vérifier l’égalité exacte des deux main, arbres et filiations. Vérifier ensuite protection, visibilité, absence d’exécution et branche par défaut.
4. Le nouvel intégrateur de développement devient alors le checkout Foundation `repos/NovaOS`. L’actuel `OS` reste en place comme historique logique OS-Legacy. Les chemins des chats, scripts, arbres suspendus, sauvegardes et remotes restent inchangés. Conserver les URL publiques, la source MPL de NovaFS, les références latérales, les tags, les preuves et la revue OD. Ne pas transférer les états personnels ou suspendus. Utiliser OS-build pour les sorties.
5. Le profil public éventuel ne contient que les deux pages sous `profile/`. Vérifier leurs liens à destination. Ne publier aucune politique héritée, aucun historique de l’intégrateur et aucun site Pages par cette opération.

Limiter l’administration à la création, à la visibilité, aux protections et à la désactivation des automatisations. Séparer ces droits de la lecture des fournisseurs et de l’écriture de contenu sur la seule destination approuvée. Vérifier séparément le droit requis pour introduire le workflow existant. Ne pas élargir les droits en cas de refus. [Paramètres Actions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository) · [Profil d’organisation](https://docs.github.com/en/organizations/collaborating-with-groups-in-organizations/customizing-your-organizations-profile)

En cas d’écart, suspendre la bascule et continuer depuis le dernier intégrateur vérifié. Conserver F, la base, les objets auxiliaires et les reçus. Toute correction publiée passe par une nouvelle revue sans réécriture d’historique. Une bascule de dépôt ne valide ni une installation native, ni l’auto-compilation, ni les profils expérimentaux.
