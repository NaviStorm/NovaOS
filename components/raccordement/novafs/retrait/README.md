# NovaFS v0.9.13 · Retrait contrôlé 02C

[English](README.en.md) · [Recette et restauration](replay.md) · [Assemblage](../../README.md) · [Résultats et SHA-256](evidence.json)

Le 8 décembre 2026, sur `codex/raccordement-novafs`, le [retrait](https://github.com/NaviStorm/NovaOS/commit/0e6d9732cee4949d39a4d89cb0662e715ead4147) supprime exclusivement les 544 fichiers suivis de l’ancien arbre. La fusion reste soumise à la MOE.

## Où trouver chaque fichier

- [Retirés](removed.json) donne les chemins, modes, tailles, blobs Git et SHA-256. Tous sont restaurables depuis le [dernier témoin public 02B](https://github.com/NaviStorm/NovaOS/tree/5216a8008ffb96a18d2df03f228acb9d10bd2bce/novaFS) et la [projection Foundation](https://github.com/NovaOS-Foundation/NovaFS/tree/f38b6404a2b0a7b14dabf732706744b76b408ebc). Les deux arbres GitHub vérifiés valent `0abbc21df1c355a1b0fc1c17198bd59eab0a7587`. Le [verrou](../../../novafs.lock.json) sélectionne la projection pure, antérieure aux rapports sur main de NovaFS.
- [Conservés](retained.json) détaille les 355 chemins du contrôle, dont les adaptateurs bloc et de fichiers, les interfaces, les recettes, les preuves et les verrous. Le diff du seul retrait passe de 7 999 à 7 455 fichiers suivis. La recette donne la liste exhaustive du complément. Aucun historique réécrit.
- [Consommateurs](consumers.json) localise les mentions par ligne et blob du témoin. Les 221 chemins de 02B ont tous été revus, ainsi que les dix ajouts du raccordement. Les liens relatifs cassés auraient touché 67 documents. Les 225 liens corrigés visent les objets publics immuables, y compris cinq ancres. Les dix corrections du registre concernent uniquement la colonne de preuve.

| Classe | Nombre | Procédure |
|---|---:|---|
| assembly, build, harness | 5 + 5 + 12 | Exporter les deux dépôts verrouillés depuis Git local. Lancer Cargo, Make, le laboratoire et les tests consommateurs dans l’assemblage contrôlé sous OS-build. Le constructeur noyau et les imports relatifs y retrouvent les mêmes chemins. |
| notice, registry | 1 + 1 | La notice MPL indique la source publique exacte et refuse un nouvel arbre sans révision de cette offre. Exécuter le contrôle du registre depuis le dépôt Git complet. |
| trace | 7 | Chaînes du protocole de diagnostic conservées. Aucun accès au chemin pour ces mentions. |
| revision, external, campaign | 21 + 10 + 22 | Rejouer à la révision consignée. Conserver les objets Git, outils témoins et paramètres du banc. Un export sans historique ne suffit pas aux scripts qui interrogent Git. |
| guide, document | 85 + 19 | Liens et consignes mis à jour ou texte historique conservé. |
| evidence, edition | 31 + 12 | Conserver les mesures, correctifs et éditions d’origine. Les neuf chemins de profil API ont été résolus dans leur révision cc4f800. |

Les deux recettes couvertes par des empreintes de `nsh-novafs-6f` et `v025-r05-msi` restent intactes. Pour leur rejeu, retrouver les révisions citées dans ces dossiers. Les chemins de l’audit cryptographique décrivent son instantané. Le moteur, les outils Darwin, la licence MPL et les preuves T1–T6 sont désormais matérialisés ensemble dans l’assemblage. Les dépendances Foundation privées, leurs objets verrouillés et le cache Cargo restent nécessaires. Le répertoire de travail doit rester à l’abri d’écritures concurrentes.

## Conservation locale

La restauration depuis le SSD indépendant couvre le périmètre sauvegardé avant extraction. Elle retrouve 175 références, 1 103 commits dont 86 privés, 27 144 objets, 18 états de fichiers et dix index. Le contrôle `git fsck --full --strict` réussit. La reconstruction des 48 commits projetés et la correspondance des historiques ont été vérifiées. Les commits ultérieurs du raccordement restent sur leur branche. Conserver la clé de restauration séparément. Aucun secret ni objet privé ajouté au rapport.

Sur 900 liens examinés dans OS, OS-worktrees, OS-build et les dépôts Foundation, 16 concernent cette racine. Trois pointent vers le binaire Darwin ignoré, conservé. Treize désignent le répertoire historique des anciens bancs vi-0164 et io-0165/0166. Aucun fichier ouvert détecté dans ces bancs ou dans la source locale. Les dix arbres Git et les deux dépôts Foundation ne contiennent aucun consommateur actif identifié imposant le chemin absolu examiné. Cette recherche locale ne couvre pas des scripts privés externes inconnus.

Les liens locaux restent inchangés. Les treize liens de répertoire ne fournissent plus les sources en place. Pour réutiliser un ancien banc, préparer sa copie isolée selon [la recette](replay.md). Le rétablissement des seize destinations a été vérifié sur une reconstitution des chemins, sans exécuter les anciens bancs. L’inventaire nominatif des liens et des fichiers ignorés reste privé.

Les 14 142 fichiers ignorés, dont le cache Cargo, restent en place. La règle racine maintient leur exclusion. Le retrait représente 52 320 612 octets logiques et 53 420 032 octets alloués aux fichiers suivis avant retrait. Les blocs partagés et les variations du volume empêchent d’attribuer ce nombre au gain physique. Aucun nettoyage historique ni changement de synchronisation. Les 66 branches locales, 47 branches GitHub et dix arbres du monorepo sont conservés pour les chantiers et historiques existants. Un seul chantier dans ce lot. NovaFS garde une branche locale, une distante et un arbre.

## Qualification différentielle

- Témoin 5216a800 et retrait 0e6d9732, deux assemblages neufs au même chemin, hors ligne. Les 88 produits du référentiel sont identiques octet par octet et retrouvent les SHA-256 de 02B. Le décompte exact est de 86 produits binaires et deux catalogues Rust générés. Chaque cible native fournit 23 fichiers bin, 17 ELF nommés, le noyau et un catalogue. Les quatre outils Darwin complètent la liste. Les compilations seules totalisent 49,131 s avant et 49,113 s après.
- Sept tests du raccordement réussis. Sous Make parallèle, cinq cibles et neuf cas chacune vérifient l’ordre avant Cargo par sentinelles. Trois refus réels supplémentaires couvrent dépôt absent, mauvais dépôt et destination occupée préservée. Aucun reçu de succès après refus.
- Contrôles des sources et de la génération ABI réussis. Le registre conserve 257 entrées, 17 domaines, 48 sélecteurs et 12 paires de fiches. Les arbres du noyau, de l’ABI, des services, bibliothèques et tests natifs restent identiques. Seule la première ligne des notices générées change sur les deux cibles. L’identité d’une image complète n’est donc pas revendiquée.
- Six essais des interfaces T3/T4 réussis en 28,905 s sur Darwin ARM64 natif et x86_64 sous Rosetta. L’exemple t5-replay compile sur les deux cibles. Deux contre-épreuves synthétiques du lecteur T4 passent. Les 39 empreintes historiques T1–T6 concordent.
- **Réserve documentaire antérieure**. La vérification globale du manuel généré échoue à l’identique avant et après. Dans `reference_model.order`, quatre éditions réseau absentes de `REVISIONS` empêchent le tri de 130 observations. Les éditions, manuels et données générées restent inchangés. Le contrôle ciblé du registre et de ses dix provenances réussit indépendamment.
- Aucun nouvel essai invité, physique, de performance, de coupure ou de transaction exhaustive. L’identité démontrée autorise la réutilisation des preuves dans leurs profils d’origine. Les limites de PC1, des ancres déchirées, de la perte réelle d’alimentation, des refus de remontage et du profil expérimental T1–T6 restent celles du [lot 02B](../README.md). Aucun changement de P9, de politique cryptographique, de capacité ou du gel de 33bfa7c6. A8 reste fermé. NovaSDK reste hors périmètre.
