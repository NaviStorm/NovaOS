# R05 sur MSI pendant l’inventaire passif

[English](README.en.md) · [Qualification](qualification.md) · [Reproduction](reproduire.md) · [Six essais proposés](operateur.md) · [Empreintes](SHA256SUMS)

**Candidat passif en attente de décision MOE.** Sur Q35 à 16 Gio, le premier noyau qui prolonge l’inventaire derrière le pont PEG reproduit exactement les jalons, les quatre identifiants APIC et les masques d'IMG_5721. La série attribue cet arrêt au chien de garde du processeur d’amorçage. La correction laisse le travail progresser tant que des retraits MMIO vérifiés se succèdent dans le délai initial. Les quatre CPU atteignent l’ordonnanceur. L’origine de l’arrêt physique reste à confirmer sur MSI.

Image commune aux trois entrées du menu sur les deux PC, sous `OS-archives/v025-r05-msi/novaos-passif.img`, à côté du dépôt. Taille de 4 005 560 320 octets, SHA-256 intégral `e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5`. Les deux constructions et l’archive concordent octet par octet. [Sources et outils](construction.json)

## Relevés physiques antérieurs

| Machine et image | STANDARD | Planche compressée | Planche brute |
|---|---|---|---|
| MSI GE62 6QC, `99d5bb00` | IMG_5711, succès, 16/16 fonctions, 996 retraits sûrs, 0/2 DRHD | IMG_5712, 2 codes | IMG_5713, 19 codes |
| MSI, `66832332` | IMG_5721, R05 après « Ordonnanceur actif » | Même refus signalé par la MOA | Même refus signalé par la MOA |
| Dynabook TECRA A50-J, `66832332` | IMG_5718, succès, 21/21 fonctions, 8 857 retraits vérifiés, aucun incertain, zéro pilote | IMG_5719, 3 codes | IMG_5720, 25 codes |

Les 49 codes des quatre planches ont été relus depuis les HEIC, avec redressement de la case d'indice 23 du Dynabook. Pour chaque PC, les deux suites d'octets reconstruites sont identiques et complètes. Le lecteur contrôle les empreintes et le budget de capture. Les 32 mots du pont et les 27 du GPU relevés sur MSI concordent avec la fixture du laboratoire. Les originaux et les contenus bruts restent privés. La correspondance image/machine vient de la MOA. Relecture du support et retour Windows non communiqués. [Tailles et SHA des rapports](releves.txt)

## Localisation de la régression

Le dernier candidat fonctionnel sur MSI est `99d5bb00` (sources `11c871f0`, dossier `ccd78628`). Le **premier changement embarqué qui expose la panne de délai** est [5ed7763d](https://github.com/NaviStorm/NovaOS/commit/5ed7763da0ae53bf3a82e5e6f6cda0a43cb09c06). Il introduit le parcours isolé du pont graphique. Les commits `6b421598`, `ed80beb3` et `98073889` changent ensuite les outils ou le dossier. Le dernier identifie la livraison `66832332`. Les deux images archivées ont été relues intégralement. Le noyau défaillant se reconstruit à l'identique. Pour l'ancienne reconstruction, la section de code est identique et toutes les différences sont circonscrites à 14 exécutables imbriqués. Les 35 occurrences ELF examinées sont identiques entre les deux **originaux**. [Comparaison](comparaison-elf.json)

Le jalon « Ordonnanceur actif » précède `Stage::Bsp`, l'identité du démarrage et la capture A8. Le lancement des AP, le rendez-vous et le calibrage LAPIC viennent ensuite. Les masques 1/1/0/0 correspondent au BSP seul pendant cette capture. Le matériel a bien annoncé les identifiants 0, 2, 4, 6. Le refus précède leur mise en route. Les trois modes partagent le parcours. L'affichage historique de R05 regroupe expiration, panique et autres arrêts après le jalon. [Ordre d'exécution](../../../kernel/src/main.rs) · [Arrêt](../../../kernel/src/smp.rs)

Avec le veto global, le MSI s'arrêtait à l'observation de la VSEC. La séparation de la lecture CPU permet de poursuivre lorsque la fenêtre du pont, les routes, les exclusions et les relectures concordent. Chaque nouvelle observation paie la recherche d'alias dans les tables CPU, le mapping RO/NX/UC puis son retrait vérifié. Le coût dépend de la forme des tables et du nombre de visites. Le chien de garde antérieur, introduit dans la lignée `e4634817`, mesurait toute l'étape depuis un seul point. La capture est placée avant les AP depuis `75cc2aff`. Une interruption du BSP pouvait donc prononcer « delai SMP » pendant une progression régulière. Le défaut de surveillance précède son déclencheur. Les anciens essais exerçaient séparément le PEG en RAM et les IRQ sur le parcours court de Q35. Ils ne cumulaient pas le coût des retraits réels et le parcours long.

### Mesure et limite de l'explication

IMG_5711 donne, en microsecondes inclusives, PCI 3 394 721, alias 3 392 417, exclusions 170, pose 889 et retrait 831. Les durées se recouvrent. Les alias représentent 99,93 % du temps PCI sur cet essai. À fréquence TSC historique de 2 304 004 928 Hz, 2³⁵ cycles représentent 14,913 s. Projeter le seul coût moyen des alias sur 4 999 retraits donne 17,027 s. C'est une hypothèse calculée. Le nombre de visites, le contenu de +900, les valeurs des DRHD, les tables, les interruptions et la fréquence du démarrage défaillant restent inconnus.

La MOA situe R05 environ **1 à 2 secondes** après le jalon. Si ce temps et la fréquence sont confirmés, l'expiration ordinaire de 2³⁵ cycles ne suffit pas à expliquer IMG_5721. La photo ne contient ni cycles ni motif interne. Le Dynabook réussit avec davantage de retraits. Leur seul nombre ne prédit donc pas l'expiration. Une faute, une panique ou une anomalie de compteur sur le MSI restent à départager. Une réussite sans témoin temporel ne clôt pas cette question.

### Correction et contre-épreuves

Dans [le suivi du BSP](../../../kernel/src/suivi_inventaire.rs), seuls une lecture réussie et un retrait distinct vérifié font avancer la référence, après libération du verrou du tas. Sous garde IRQ, le contrôle de l'échéance précède le crédit. Le seuil initial, l'échéance après calibrage, le lancement SMP et les vérifications d'attribution sont conservés. Le parcours fini borne les visites. Une attente, une répétition, une erreur ou un retrait douteux ne rachètent aucun retard. Si le CPU se fige avec ses interruptions masquées, le diagnostic logiciel peut lui-même s'arrêter.

Le témoin enregistre le premier dépassement du seuil historique constaté sur interruption BSP pendant la tâche principale. En STANDARD, relever la ligne, les cycles et le retrait. En cas d'arrêt précoce, le chemin terminal tente d'afficher motif, cycles, retrait et, selon le cas, PC ou emplacement de panique, sans allocation. Un dépassement sur le nouveau parcours prouvera la décision qu'aurait prise l'ancien calcul à cet instant. L'attribution rétrospective à IMG_5721 reste conditionnée à la concordance du parcours et des temps.

Le temporisateur, le lancement des AP et la sélection des piles n'ont pas changé dans le premier commit déclencheur. STANDARD et QR brut utilisent 64 Kio pour la tâche principale, QR compressé 192 Kio. Les trois échouent. Sur les ELF reconstruits, le comptage des prologues de `main_thread` puis `capturer` par `llvm-objdump -dC` donne respectivement 5 648 + 6 016, 6 080 + 6 240 et 5 808 + 6 240 octets, adresse de retour comprise. Ces deux cadres seuls ne bornent ni les appels imbriqués ni les interruptions. La vérification de pile et le [détecteur d'accès au tas](../../../boot/preparation-a8/garde_tas.rs) couvrent les chemins exercés. Aucun indice d'épuisement ou d'allocation réentrante sur ces chemins. Les mesures physiques de pile et de tas du refus manquent.

Le [test permanent](../../../boot/preparation-a8/suivi_inventaire_tests.rs) traite progression, doublons, retour en arrière, expiration exacte, absence d'IRQ entre deux retraits, bouclage du compteur et sortie de l'étape. Son parcours minimal comporte 4 998 crédits. Le [rejeu des trois révisions](horloge.py) exécute le lecteur PCI et le chien de garde avec 996 puis 4 999 retraits sur bus simulé. Une interruption synthétique après chaque retrait coûte soit un cycle, soit 7 847 535 cycles dérivés de la photo. Le trajet court conserve son veto. Au coût élevé, le premier changement échoue au retrait 4 379 avec « delai SMP ». Le correctif termine les deux lectures simulées en maintenant le veto matériel. Les douze observations concordent sur Darwin ARM64 et x86_64 sous Rosetta. [Mesures](horloge-finale.txt)

## Décision physique

Le [différentiel Q35](qualification.md) reproduit le défaut du temporisateur et vérifie le correctif. Demande à la MOE pour les trois modes sur chacun des deux PC, dont le relevé du témoin IRQ en STANDARD sur MSI. Vérifier le maintien des quatre lectures Dynabook. La fusion reste bloquée jusqu'à validation physique, examen de la causalité et décision MOE. A8 fermé. [Procédure](operateur.md)
