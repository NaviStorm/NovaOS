# OD — limite observée du bail de laboratoire

Le banc historique AArch64/P9-512 a été exercé avec douze opérandes `donnees.tsv` de 108 octets dans le producteur cat, suivis de `od -An -tx1 -j1295 -N2`.

La première campagne `od-qemu-pipes-aarch64-1796667510586753000` réussit ses quatre cas de 216/324 octets puis expire au délai hôte de 55 secondes. Le rejeu `od-qemu-pipes-aarch64-1796668029729646000`, borné à 180 secondes, termine après 76,751 secondes avec un **échec global 5**. Les deux traces restent conservées.

Le journal du rejeu montre les douze ouvertures attestées, cat et OD terminant tous deux à 0, et la sortie OD attendue ` ff`. Mais le contrôle final `NSHLIVE1` observe `decision=68028`, `echeance=67316`, `valide=0`, `retour=5`. nsh rend « accès refusé » ; les trames agrégées NXFLUX ne sont pas publiées. Cette commande n'est donc pas déclarée conforme à GNU, même si le calcul OD visible est correct.

Aucun bail, droit, sélecteur, service ou noyau n'est modifié pour faire passer ce test. Sa répétition sur les trois autres profils n'est pas revendiquée. Le délai hôte accru a servi à diagnostiquer la cause, pas à transformer l'échec en réussite.

Une première fixture avec un nouveau nom `donnees-longues.bin` a été refusée : la délégation du laboratoire vise l'objet de données inscrit dans NXScope, pas tout fichier ajouté au dossier. Le producteur rend 5 et OD, privé d'entrée, rend 1. Cette preuve (`od-qemu-pipes-single-aarch64-1796668323322660000`) reste conservée ; aucun droit n'est ajouté pour la faire passer.

Pour isoler la lecture du flux long, une nouvelle copie fictive place les mêmes 1 296 octets dans l'objet `donnees.tsv` déjà désigné par NXScope. Le provisionneur relit et compare chaque octet. Le producteur l'ouvre une seule fois ; identité de l'objet délégué, permissions et durée du bail restent identiques. Ce profil est sélectionné explicitement par `OD_QEMU_LONG_INPUT=single` ; le SHA de l'entrée réelle et celui du corpus oracle sont enregistrés séparément. Les quatre cas de 216/324 octets utilisent la fixture originale ; les trois cas longs utilisent la copie de 1 296 octets. Les nouvelles réussites éventuelles n'effacent pas la limite du scénario à douze ouvertures.

Le blocage du lancement sur main exact est indépendant de cette expiration du laboratoire. Voir [INTEGRATION.md](INTEGRATION.md).
