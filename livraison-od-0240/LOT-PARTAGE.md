# Lot partagé OD — proposition conservée, intégration MOE en attente

[English](LOT-PARTAGE.en.md). Mandat 73971. État de départ : 4b648031698f6855ee6caa88458ef1f2d27b9ed5.
Le fichier noyau-gele.json fixe les cinq fichiers du noyau à l'état examiné le 7 décembre 2026. Aucune nouvelle modification de ces fichiers n'est autorisée avant décision MOE. Ce lot doit rester dans un commit distinct du portage.

## Nécessité conditionnelle, pas nécessité intrinsèque

OD calcule et affiche entièrement en espace utilisateur. La version macOS, les formats, les fichiers natifs et les documents n'exigent pas de changement noyau. La consommation native de stdin utilise actuellement IPC_RECEIVE, réception d'un message entier de 128 octets maximum. process::pipe_read impose un tampon d'au moins 128 octets. L'adaptateur OD actuel demande wanted.max(128), puis applique -j/-N : la sortie peut respecter la limite tout en consommant le suffixe du message.

Un tampon OD ou nova-system peut servir des préfixes à plusieurs appels du même processus ; les octets ont néanmoins quitté le canal. Le lecteur n'a que RECEIVE, ni SEND pour réinjecter, ni primitive unread/seek. Un courtier Ring 3 persistant pourrait conserver les octets entre clients, mais exige une route, un protocole, une délégation et un cycle de vie qui ne sont pas fournis par les interfaces existantes. Cette solution est possible en principe : la nécessité absolue de modifier le noyau n'est PAS démontrée. La solution proposée place le suffixe chez le propriétaire actuel de la file, pour limiter les changements d'architecture.

Le pipe actuel n'installe qu'un seul lecteur. Conserver un suffixe dans le noyau ne crée ni descripteur POSIX partagé, ni transmission de l'entrée après la fin du lecteur. L'adaptateur OD n'appelle pas encore la nouvelle interface. Ce lot ne suffit donc pas à établir l'équivalence GNU de toute consommation partagée de stdin.

## Interfaces proposées et préservées

Nouvel appel système : IPC_PIPE_READ=0x1003c, ABI v1, arguments canal/adresse/184, ReceiveV1 de 184 octets aligné sur 8. Pour cet appel seulement, options porte la capacité 1..128. Droit RECEIVE et pipe dédié obligatoires. Aucun droit nouveau, aucun rôle OD. Les anciens sélecteurs, codes d'erreur, dispositions binaires et options de IPC_RECEIVE restent inchangés. Un ancien noyau rend UNKNOWN_CALL ; aucun repli consommant une trame entière.

Façades additionnelles : nova_cli::process::pipe_read_partial, Launch::read_stdin_partial, Launch::with_input_partial. Les anciennes méthodes restent disponibles. nova-system n'a pas de modification source propre. Le registre généré annonce actuellement active/0.24.0 : cette mention de brouillon n'est pas une preuve de livraison ; le registre transversal marque la qualification in-progress. La disponibilité publique et sa version restent à décider.

Le suffixe d'un dépôt reste dans le même slot. Pour une offre synchrone, l'offre entière est admise : préfixe livré et suffixe conservé ; le producteur reçoit la longueur initiale entière. Un slot supplémentaire borné à 127 octets de données plus métadonnées est ajouté au pipe, dans sa page d'endpoint existante. Huit dépôts et ce suffixe peuvent coexister. Ordre, fermeture, annulation, révocation, plages mémoire et débordement des rangs sont testés ; la qualification générale reste distincte.

Les lecteurs existants head, wc et Launch::with_input (dont cat et CUT) partagent cette granularité. Cela ne démontre pas une erreur de sortie pour les commandes drainant le flux. Leurs sources métier ne sont pas modifiées.

La route documentaire OD réutilise le catalogue et le parseur, avant ouverture métier, sans écriture P9 ni variante Program::OD. Aucun changement NovaFS, Ethernet ou NovaAuth R2. Les correctifs de chargeur existants sont seulement réutilisés pour des images QEMU jetables, sans essai physique.

## Risques et limites

L'extension ajoute du code aux chemins IPC communs, une réserve de suffixe et une copie sur les lectures partielles. Aucun benchmark IPC avant/après ne permet d'affirmer un coût nul. Les dix charges OD macOS ne qualifient pas ce coût. Le compteur de pic de dépôts e.len ne comptabilise pas le suffixe distinct. Aucun changement du démarrage physique, mais aucune qualification physique du noyau résultant non plus. L'intégration de ce lot dans main attend la MOE.

## Contrôle mémoire à 4 Gio

Le banc historique impose 2048 pages retenues, pagination comprise. Le témoin AArch64 à 4 Gio possède déjà 2063 pages de tables à init, puis 2069 au repos ; retenu=3788. Les trois états repos/reprise/détruits sont identiques. À 384 Mio, tables passe de 204 à 210. Le dépassement global seul ne caractérise donc pas une fuite IPC.

Le correcteur hôte ne modifie aucun noyau. Il conserve l'égalité de TOUS les compteurs entre repos, reprise et destruction, le quota IPC de 128 pages et le plafond historique à 384 Mio et en dessous. Il borne exactement les acquisitions du profil ipc-test à un vCPU : six pages de tables, 32 de pile noyau, trois de heap et une de buddy ; toutes les ressources utilisateur/IPC/DMA temporaires doivent être nulles. Il vérifie les identités comptables resident/retenu et l'immutabilité image/vidéo. Seule la pagination présente à init est soustraite du budget 2048 des grands profils ; une nouvelle page de table reste comptée et refusée. Ce sont des valeurs de qualification du banc, pas des plafonds architecturaux ni ABI. Toute évolution légitime devra produire de nouvelles preuves, pas relever le seuil silencieusement.

ipc_memory_test.py vérifie les profils admis, les compteurs manquants, les erreurs de comptabilité et des fuites fictives stables ou apparues après restitution. L'échec historique reste conservé ; sa relecture avec le correcteur n'est pas présentée comme une nouvelle exécution invitée.

## Inventaire

Voir fichiers-lot-partage.json pour la liste exhaustive du lot, les fonctions principales et la justification. Les sources de portage déjà présentes dans HEAD ne sont pas imputées à cette modification partagée. Les preuves doivent identifier le commit et les modifications locales ; un HEAD seul ne décrit pas une campagne sur un arbre modifié.

## Justification du numéro 0x1003c et décision attendue

Le sélecteur historique `IPC_RECEIVE=0x10025` traite `ReceiveV1.options` comme un drapeau limité à 0 ou 1. Réinterpréter ce même champ comme une longueur aurait changé un contrat existant : l'ancien `options=1` aurait pu devenir « lire un octet ». Le lot choisit donc un appel distinct, `IPC_PIPE_READ=0x1003c`, dans l'espace v1, sans réaffecter les réservations `0x1002a`, `0x1002b` et `0x1002e..0x1003a`. Le sélecteur `0x1003b` est déjà occupé par `IPC_FEATURES` depuis 0.16.6 ; `0x1003c` est le numéro libre suivant dans ce registre. Ce choix numérique évite une collision mais ne constitue pas une décision de stabilisation. Le test ajouté dans `probes/contract.rs` conserve explicitement le refus de `0x1002b`.

Cela constitue bien **une extension ABI et un nouvel appel système**, même si la structure ReceiveV1, les anciens numéros, les droits et les conventions de retour sont préservés. Le numéro et les mentions de version présents dans ce commit sont une proposition gelée, pas une homologation de disponibilité. Le présent mandat ne les valide pas définitivement.

Cette extension est **facultative pour les ELF OD livrés**, qui appellent `Launch::with_input` puis la réception historique. Elle vise une conservation du suffixe dans le canal, et non le calcul des formats ou l'affichage. Aucun appel de `with_input_partial` ou de `read_stdin_partial` n'est ajouté à OD. Le diff exact de cinq fichiers est fourni dans [diff-noyau-partage.patch](diff-noyau-partage.patch), extrait sans réécriture du commit `33bfa7c67cc805b56ccb81619774ee54005b2fcb` ; [INVENTAIRE-PARTAGE.md](INVENTAIRE-PARTAGE.md) détaille les 40 fichiers, noyau et hors noyau, et leurs fonctions.

Une réserve indépendante subsiste pour le noyau **exact de main** : le raccord de lancement générique signé utilisé par le laboratoire est absent du chemin ordinaire. Le `Permit` de `ipc/exec.rs` y est produit par une fixture privée de qualification, pas par un fournisseur public d'admission utilisable par OD. Changer seulement OD ou nova-system ne peut créer ce droit. Ajouter un rôle statique OD est exclu. La disponibilité du fournisseur d'admission et du raccord nsh doit donc être arbitrée séparément ; le nouvel appel de lecture partielle ne résout pas ce blocage.
