# NovaKeyStore 09B · Raccordement documentaire

[English](README.en.md) · [Assemblage](../README.md) · [Rejeu](replay.md) · [Manifeste](SHA256SUMS)

**Le raccordement est vérifié. La vérification intégrale du catalogue reste en échec historique.** Les deux contrats sont des propositions pré-stables. Aucune garde de clés, implémentation ou exécution invitée ne reçoit de qualification.

## Sources et accès

Lecture publique immuable · [FR](https://github.com/NaviStorm/NovaOS/blob/23a80e9e43ec57871b0205628e01f20d03eb3257/novaOS/docs/novakeystore/contrat.fr.md) · [EN](https://github.com/NaviStorm/NovaOS/blob/23a80e9e43ec57871b0205628e01f20d03eb3257/novaOS/docs/novakeystore/contrat.en.md) · [Registre](https://github.com/NaviStorm/NovaOS/blob/23a80e9e43ec57871b0205628e01f20d03eb3257/novaOS/docs/api-publiques/registre.csv) · [Contexte 08C](https://github.com/NaviStorm/NovaOS/blob/23a80e9e43ec57871b0205628e01f20d03eb3257/components/raccordement/README.md)

L’assemblage requiert l’accès au [dépôt privé NovaKeyStore](https://github.com/NovaOS-Foundation/NovaKeyStore/blob/435c7db3051354460eed9dd3ee752c371e109763/README.md). Le [verrou 09B](../../novakeystore.lock.json) fixe la livraison `435c7db3051354460eed9dd3ee752c371e109763` (arbre `5fe55ffd65ec60af9c00a02c9ca407acb63f53f1`) et la projection `8262966181de767859a74d637e6228d1f2bed515` (arbre `377ef584334a442370a94f81e1ba1215f0ac481a`).

Seuls `novaOS/docs/novakeystore/contrat.fr.md` et `contrat.en.md` sont importés, en mode 100644. Les 29 386 octets restent identiques. Les copies suivies sont exclues avant export. Les guides et le vérificateur 09A demeurent liés à leur livraison. NovaSDK reste seul fournisseur de la notice MIT. Les deux contrats transversaux, le registre et l’historique natif restent chez NovaOS. Le reçu contrôle leurs octets et modes jusqu’à l’arbre intégrateur. Sa somme locale suppose un espace de confiance et ne constitue pas une signature.

Le premier commit `73f96604bc3d48fdf009a7f29d1fabcfbffc5b60` ajoute le verrou et le lecteur NovaKeyStore. Il adapte l’assembleur, Make, le registre et le banc commun. NovaAuth et NovaKeyStore partagent désormais la vérification des arbres voisins dans projection_source.py. La logique métier et les huit anciens verrous restent identiques. Les appels directs à Python, Cargo ou rustc hors des entrées contrôlées ne garantissent pas la provenance.

## Qualification différentielle

La base est `23a80e9e43ec57871b0205628e01f20d03eb3257`. Les preuves versionnées portent sur `d52ab2c650c8574c712674fefdd30b61a50cb0d4` (arbre `69a3b9e617e463993e52ac82c81cb76c4c45322d`). Ce deuxième commit ajoute les guides communs et les trois outils de preuve. Le dernier commit se limite au dossier de revue. Les reçus dépendent du SHA NovaOS. Refaire les contrôles sur la pointe selon le rejeu, sans attendre la même somme de reçu entre deux commits.

| Contrôle | Résultat et portée |
|---|---|
| [Comparaison](evidence/comparison.json) | 8 248 fichiers identiques en mode et contenu à la révision mesurée, dont 1 181 sources, en-têtes et entrées de construction sélectionnés par extension. Les écarts sont énumérés. |
| [Admission](evidence/admission.json) | 64 refus, quatre interceptions positives et un assemblage complet. Le magasin témoin ne contient aucun des deux blobs historiques et ne dispose d’aucun magasin alternatif. Les reçus sont identiques à révision égale malgré un checkout fournisseur factice. |
| [Banc commun](evidence/qualification.json) | Neuf tests réussis au premier commit. Make parallèle et registre refusent avant l’outil surveillé. Une sentinelle atteinte atteste seulement le passage du contrôle. |
| [Registre](evidence/registry.txt) | Neuf contrôles ABI, 48 sélecteurs existants, cinq tests des fiches. L’index privé couvre 862 chemins de sources et vérifie aussi les deux contrats. |
| [Édition historique](evidence/anchor.txt) et [cycles](evidence/cycles.txt) | Référence cc4f8009 conservée, 22 509 observations, 9 387 identifiants, quinze tests réussis. |
| [Catalogue complet](evidence/catalogue.txt) | **Échec historique** sur les deux arbres. Pages générées non vérifiées. |

Dans reference_model.py, order cherche une édition absente de natif.REVISIONS. Les quatre éditions de laboratoire v0.25.0 concernent 35 lignes UDP, 51 TCP, 30 de configuration et 14 automatiques. Les traces intégrales concordent après seule normalisation du préfixe d’assemblage. Le rendu public abrège aussi les chemins communs de Python et de sa bibliothèque standard. La commande directe sort avec 1, le contrôle groupé avec 2. Aucune ligne exclue, attente modifiée ou page régénérée. Reporter cette réserve en 09C et à la consolidation. La correction exige une décision distincte.

[Empreintes des entrées principales](evidence/inputs.json). Le comparateur recalcule aussi l’empreinte des 3 602 entrées documentaires et de contrôle retenues. Sur Darwin ARM64 les essais nouveaux portent sur l’import et ses lecteurs. Aucun résultat binaire antérieur n’est réattribué. Aucun changement de source à compiler ne justifie de reconstruire les noyaux ou les produits x86_64 et AArch64. Aucune exécution Rosetta, invitée ou physique, mesure de performance ou suite cryptographique. Les réserves antérieures restent ouvertes.

## Décisions préparatoires pour 09C

[Inventaire nominatif et navigation immuable](evidence/readers.json). Conserver les deux copies en 09B. Avant retrait, vérifier de nouveau la restauration, les lecteurs locaux et suspendus, puis garantir une consultation publique indépendante de l’accès Foundation. Huit arbres secondaires n’ont pas ces chemins et un conserve deux versions différentes. Aucun n’a été adapté.

- **FR**. La validation des preuves du registre exige ce fichier pour quinze propositions et pour identity.crypto. Le test bilingue lit aussi son tableau.
- **EN**. Le test bilingue ouvre explicitement ce fichier même si les lignes du registre citent le français. Les liens entre langues doivent continuer à fonctionner ensemble.
- Les quinze propositions restent en conception, sans sélecteur ni qualification. keystore.audit identifie proposal:keystore.watch. identity.crypto reste dans le domaine identité.

À la base, 23 liens sans ancre dans 14 documents, 18 fichiers générés, deux CSV et quatre inventaires historiques mentionnent les chemins. Douze des 38 fichiers ont une mention explicite de leur empreinte. Préserver les pièces et leurs manifestes à leur SHA. Les 33 pistes de scripts sont statiques. Les anciens bancs restent liés à leur édition. Les deux liens de la version SDK et les trois liens NovaFS exigent la composition système. Vérifier leurs versions séparément. Préserver les données générées et les objets latéraux du catalogue, notamment `cc4f80099881c580d7c8d3632b55a0ee641fa7be`.

## Conservation et retour arrière

La restauration indépendante 09A est réutilisée après relecture des empreintes chiffrées et du graphe de livraison vérifié. Sa portée s’arrête à sa base. Elle ne couvre ni les commits 09B ni les secrets non exportables. Le dossier privé 09B conserve les traces, commandes et états nécessaires. Aucun retrait de source. Pour retrouver les anciennes recettes, utiliser la base publique dans un espace distinct. Pour annuler le raccordement, proposer en revue les inverses des trois commits du lot, du plus récent au plus ancien, sans réécriture. Refaire un assemblage à huit fournisseurs et vérifier le registre. Ne pas déplacer le main personnel.
