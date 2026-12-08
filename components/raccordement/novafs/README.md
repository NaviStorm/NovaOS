# NovaFS v0.9.13 · Lot 02B · Raccordement proposé

> Rapport historique 02B. Le [lot 02C](retrait/README.md) documente le retrait et la procédure actuelle.

[English](README.en.md) · [Construction](../README.md) · [Preuves détaillées](evidence.json) · [Reproduction](reproduce.md) · [Verrou](../../novafs.lock.json)

## Décision soumise à la MOE

Valider l’extraction et le raccordement sur les preuves ci-dessous. Le retrait des sources et la fusion restent deux décisions explicites. Le monorepo conserve ses 544 fichiers historiques. L’assemblage de cette branche les exclut et récupère exclusivement les objets NovaFS verrouillés. Aucun changement de format, de moteur, de noyau ou d’ABI.

| Objet | Référence immuable |
|---|---|
| Intégrateur témoin | [main publié](https://github.com/NaviStorm/NovaOS/tree/84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76) · `84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76` |
| Raccordement qualifié | [Commit](https://github.com/NaviStorm/NovaOS/commit/b317cc3fadf768331465f84b6ed5a88c68d6fd43) · `b317cc3fadf768331465f84b6ed5a88c68d6fd43` |
| Moteur importé | [Projection pure](https://github.com/NovaOS-Foundation/NovaFS/tree/f38b6404a2b0a7b14dabf732706744b76b408ebc) · `f38b6404a2b0a7b14dabf732706744b76b408ebc` |
| Dossier d’extraction | [Qualification FR/EN](https://github.com/NovaOS-Foundation/NovaFS/tree/cf61fb9505aaade42fa63c2dd4849d6f968e25bb/migration) · `cf61fb9505aaade42fa63c2dd4849d6f968e25bb` |
| Arbre commun | `0abbc21df1c355a1b0fc1c17198bd59eab0a7587` |

Les deux commits Foundation postérieurs à la projection ajoutent les preuves et les outils de migration. Le verrou sélectionne directement l’arbre pur pour éviter de les embarquer. Les liens Foundation exigent un accès au dépôt privé.

## Conservation démontrée

Nouvelle restauration depuis le SSD indépendant, à partir des trois archives chiffrées vérifiées, dans un répertoire privé neuf. La clé reste séparée sur le Mac. Contrôle strict Git, aucun emprunt au magasin d’objets original. Les 175 entrées du registre donnent exactement les 1 103 commits et 27 144 objets attendus, dont 86 commits hors références GitHub auditées. Les index des dix arbres et 18 états de fichiers locaux ont été contrôlés dans les archives. Les caches ignorés restent hors sauvegarde des sources. Le périmètre est celui du relevé antérieur à l’extraction. Le registre privé contient les références originales, les empreintes des sauvegardes et la procédure de reprise.

La reconstruction depuis cette restauration reproduit exactement les 48 objets commit projetés et la [table des 615 correspondances](https://github.com/NovaOS-Foundation/NovaFS/blob/cf61fb9505aaade42fa63c2dd4849d6f968e25bb/migration/history.json). Comparaison des auteurs, commiteurs, dates, décalages et messages. La table distingue les 13 états sans contenu, les 554 états inchangés et les 48 révisions matérialisées. L’original conserve aussi les historiques non projetés. Aucune publication de leurs branches privées.

L’[inventaire par chemin](https://github.com/NovaOS-Foundation/NovaFS/blob/cf61fb9505aaade42fa63c2dd4849d6f968e25bb/migration/inventory.json) vérifie mode, blob, taille et SHA-256. Les 39 empreintes des justificatifs T1–T6 ont été contrôlées de nouveau. La restauration et la reconstruction ont demandé 28,441 s. La garde de la clé demeure indispensable.

## Mécanisme

- L’assembleur lit uniquement les objets Git locaux des révisions verrouillées, y compris depuis un dépôt nu. Les remplacements Git et les transports sont désactivés. Aucune récupération implicite. Les modifications personnelles des copies de travail ne sont jamais incorporées. Le verrou, les scripts et le commit NovaOS de départ doivent correspondre.
- Le contrôle NovaFS lie le dépôt attendu, le commit, l’arbre, le nombre de fichiers et le SHA-256 du JSON compact des triplets triés chemin, mode Git, empreinte du contenu. Cela couvre les fichiers cachés, les exécutables et Cargo.lock. Un lien, une substitution, une omission ou une addition invalide la source. Seul le répertoire réel de sortie `novaFS/target/` est exclu après assemblage. Le garder privé et neuf. Ne pas partager les cibles entre profils.
- Le reçu local `components/.novacoreutils.json` est écrit en dernier. Il trace les deux dépendances et la révision OS. Le poste de construction et les scripts approuvés font partie de la confiance. Le reçu ne signe rien et une modification concurrente après contrôle reste possible. Isoler l’assemblage, ses outils et son cache.
- Les chemins relatifs restent valables pour le constructeur, le service de fichiers, le relais bloc, les bancs et le manifeste d’identité. Le Makefile externe impose le mode Cargo hors ligne. Les chemins `cli-image` et `threads-test` pouvaient auparavant atteindre la chaîne sans vérifier les sources. Ils dépendent désormais du même contrôle que les trois autres entrées. Pour un script direct ou Cargo seul, exécuter `make -C novaOS sources-check` avant tout appel. Ne jamais construire depuis la copie historique du checkout pendant cette revue.

## Qualification différentielle

| Contrôle | Résultat observé |
|---|---|
| Assembleur et Make | Sept tests réussis. Cinq entrées × neuf situations sous Make parallèle, soit 45 passages avec témoins de chaîne. Les refus précèdent Cargo. Absence, contenu, mode, liens, révisions, arbre, empreinte, reçu et sorties contrôlés. Le vrai assemblage refuse une destination existante, un dépôt absent et un dépôt incorrect même avec la copie historique disponible. |
| Comparaison avant/après | Deux assemblages neufs successifs au même chemin. 42 produits par ISA native identiques octet par octet, dont noyau, catalogue, ELF et charges. Les quatre programmes Darwin sont également identiques. Total de 88 comparaisons. |
| Réemploi du lot 01B | Au nouveau chemin, 10 empreintes AArch64 et 13 x86_64 diffèrent de l’ancien lot, déjà sur le témoin. Une construction au chemin d’origine, avec les sources CUT optionnelles, retrouve les 84 empreintes historiques. Les conclusions d’exécution antérieures restent limitées aux produits et conditions comparables. |
| Interfaces | Sur Darwin ARM64 natif et x86_64 sous Rosetta, trois tests par ISA exercent droits révoqués, quarantaine après publication incertaine et rejeu d’une preuve conservée. Six réussites. L’exemple t5-replay compile sur les deux ISA. Aucun nouveau résultat d’exécution de cet exemple. |
| Contrats | Générateur ABI en mode contrôle réussi. Les 48 sélecteurs, les arbres ABI, noyau, services et le constructeur sont identiques au témoin. Aucun changement de capacité, de politique cryptographique ou de délégation. |

**Écart détecté par le comparateur.** Exécuter les tests avec `experimental-transactions` dans la cible Darwin ordinaire remplace la CLI courante. Les empreintes et les métadonnées Cargo identifient le profil expérimental sur les deux ISA. La reconstruction par défaut rétablit les deux binaires attendus. La [recette permanente](interfaces.py) isole désormais les cibles des tests et du rejeu et contrôle les quatre exécutables ordinaires avant et après. Les essais ciblés répétés pour ce contrôle ont réussi.

La [qualification de l’extraction](https://github.com/NovaOS-Foundation/NovaFS/blob/cf61fb9505aaade42fa63c2dd4849d6f968e25bb/migration/README.md) apporte les 14 essais, quatre échanges P9-512/P9-4096 et comparaisons de bibliothèques et services. Les profils historiques restent la référence pour les coupures, les transactions et les invités. Aucun QEMU, démarrage physique, test d’alimentation, benchmark ou qualification exhaustive supplémentaire. Les avertissements de code inutilisé persistent.

Les transactions T1–T6 restent expérimentales. Les refus de remontage, l’incertitude de fraîcheur après ancre déchirée, les limites de saturation, le protocole distinct PC1 et la perte d’alimentation réelle restent documentés. Aucune promotion de la VFS proposée, de CUT ou d’OD. Le gel du lot partagé demeure. A8 physique fermé.

## Durées et lecture des preuves

Les étapes chronométrées de l’assemblage et des quatre constructions totalisent 52,688 s avant et 51,423 s après. Le contrôle complémentaire au chemin historique prend 36,863 s. La recette isolée des interfaces prend 26,999 s. Ces durées dépendent des caches et ne mesurent aucune performance du système invité.

Dans [evidence.json](evidence.json), `comparison.targets` fournit les SHA par produit et les écarts au lot 01B. `profile_collision` conserve le contre-exemple et le retour au profil ordinaire. `recovery` identifie les empreintes des deux inventaires reconstruits ou contrôlés. Les scripts de comparaison et les rapports ajoutés après le commit qualifié ne font partie d’aucune cible compilée.

## Retrait conditionnel et retour arrière

1. Conserver intégralement `novaFS/` pendant la revue. L’[index des références](references.json) recense les mentions textuelles de la base hors sous-arbre. Il inclut des documents historiques et ne détecte pas les chemins calculés. Examiner aussi les scripts externes et consommateurs privés avant retrait.
2. Après décision MOE, vérifier de nouveau les pointes, l’arbre et les fichiers locaux, y compris les ignorés. Revoir les liens documentaires, anciennes recettes, verrous, construction de service, consommateur d’identité et préparation NovaCoreUtils. Conserver les liens immuables vers les preuves. Une divergence ou une preuve unique suspend le retrait concerné.
3. Isoler tout retrait autorisé dans un commit ultérieur. Refaire l’assemblage sans la copie historique, vérifier les refus, les interfaces et les 88 produits. Soumettre séparément la fusion. Tout changement du constructeur noyau exigerait un nouvel accord.
4. Retour immédiat par la recette du commit témoin avec son verrou NovaCoreUtils. Si le raccordement est intégré ultérieurement, annuler les commits concernés en ordre inverse sur une branche de revue, vérifier le retour de l’arbre commun et des produits, puis soumettre. Aucun historique à réécrire.
