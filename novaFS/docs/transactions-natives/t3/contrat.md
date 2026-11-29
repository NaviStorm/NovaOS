# Contrat expérimental T3 du service NovaFS

[English](contract.en.md) · [Rapport](README.md) · [Trame de référence](../../../../novaOS/abi/file_tx.rs) · [Fiche Rust](../../../../novaOS/docs/api-publiques/fiches/storage/transactions/fr.toml)

## Autorité et durée de vie

Une instance du service possède le bail bloc d'une seule lignée P9 inscriptible. La boucle de service possède son arbitre. L'identité du client provient de la paire de capacités admise au lancement. Le numéro de session recopié dans un message doit correspondre à cette paire. HELLO retourne les 32 octets d'identité d'instance fournis par le noyau. ID_NEW associe à cette instance et à ce titulaire un numéro croissant, une place de décision et la référence entière de la tête. Un appel ID_NEW répété avant BEGIN retrouve le même ticket. Le client garde le ticket avant sa première mutation.

Chaque réservation porte sur un handle résolu par le service, dans la vue montée du titulaire. Le service remonte des identités P9 jusqu'à la racine. Deux handles peuvent ainsi entrer en conflit même si leurs clés IPC sont différentes. Un répertoire réserve son sous-arbre entier, noms absents, métadonnées et prédicats d'énumération compris. Le service effectue des vérifications supplémentaires pour les suppressions avec handles épinglés et les opérations suivant une modification de parent dans le plan. Une modification ambiguë du parent impose une nouvelle admission. Une écriture exige son droit propre même si un ancêtre est réservé X. Le service refuse la négociation sur une vue déléguée restreinte, laquelle conserve ses opérations file-v2 autorisées.

En cas de suppression d’un objet épinglé, REPLAN libère tout le jeu de réservations. Le titulaire peut soumettre une nouvelle transaction après la fermeture du handle. Le plan portable admet 64 pages CoW, dont au plus 17 pages de données privées simultanées.

## Échanges

Chaque requête transporte 128 octets par l’IPC existant. Les entiers sont en petit-boutiste. Les octets 0 à 7 contiennent la version file-v2 (2), l’opération (29), la sous-opération, le statut (zéro en demande), la longueur sur deux octets, la version de l’extension (1) et un octet réservé nul. Suivent la session à 8, le ticket à 16, deux arguments de 64 bits à 24 et 32, l’incarnation à 40 et jusqu’à 56 octets de corps à 72. Le remplissage et les champs inutilisés d’une requête doivent être nuls. Une réponse réussie à une opération sur un ticket indique son état à 24. Après commit, la génération est à 32 et la référence P9 complète de 48 octets est dans le corps.

| Appel | Arguments et résultat |
|---|---|
| HELLO, ID_NEW, BEGIN | Négocier sur la session montée. HELLO utilise une incarnation nulle. ID_NEW remet le ticket. BEGIN ouvre la déclaration. |
| DECLARE | Premier argument = clé locale du handle. Second = bits X (1) et sous-arbre (2). Un fichier accepte S ou X, un répertoire exige le bit sous-arbre. |
| RESERVE, QUERY | Admission atomique. WAITING conserve le rang et zéro réservation. QUERY retourne l’état courant sans rejouer la mutation. |
| READ, WRITE | Arguments = séquence à partir de 1 et clé du fichier. Corps = offset u64 puis longueur u8 à lire (0–56), ou 1–48 octets à écrire. Une lecture voit les modifications antérieures du lot. |
| CREATE, MKDIR, REMOVE_FILE, REMOVE_DIR | Séquence et handle du parent. Corps = un nom UTF-8 dans les 56 octets de la trame. Refus de nom vide, point, double point, barre et caractères de contrôle. |
| RENAME_FREE | Séquence et handle du parent source. Corps = handle du parent destination (u64), longueur source (u8), puis les deux noms. La destination doit être libre. |
| PREPARE | Revalide droits, références épinglées et tête. Reconstruit le plan privé T2 et passe à READY. Un abandon reste possible. |
| COMMIT | Exige READY et refait la validation. Un seul écrivain publie dépendances, F1, ancre et F2. Un lot sans effet peut conserver la tête. Un doublon confirmé rend le reçu déjà connu. |
| ABORT, ACK | ABORT libère le plan privé avant engagement. ACK compare les 48 octets pour un commit confirmé et le corps vide pour un abandon ou conflit. Après collecte, QUERY renvoie HISTORY. |

Chaque demande privée numérotée se rejoue à l'identique tant que son résultat est retenu dans la vue active. Une substitution de contenu ou une rupture de séquence entraîne un refus. Une conversion S→X ou une extension après RESERVE impose abandon et nouvelle admission. STALE signifie que la référence entière a changé. Un autre fichier de la même lignée peut donc provoquer un conflit. Le service conserve son rôle d'écrivain entre F1 et F2 même si le client disparaît.

## Droits, quotas et issues

Le profil réserve au maximum 16 emplacements de décision, 8 par titulaire, une transaction vivante par titulaire, 32 déclarations et 64 actions par transaction. L'allocation des entrées croît à la demande. Avec 48 octets par WRITE, 64 écritures représentent au plus 3 072 octets utiles dans ce transport. Les contraintes de plan T2 s'appliquent aussi. Les limites du profil sont contrôlées avant publication. Le bail de réservation expire en tours de service (4 096 par défaut). QUERY renouvelle une attente en file. Un ancien transfert file-v2 sous pression dispose de 2 048 tours pour finir ou abandonner sur son handle. Après expiration le service retire le handle, et un SYNC tardif doit être refusé. Ces délais dépendent du progrès de la boucle et du périphérique.

| Statut | Interprétation et conduite du client |
|---|---|
| 3, 5, 6, 13 | Requête invalide, autorité insuffisante, limite du profil, mémoire insuffisante. Vérifier QUERY sur un ticket déjà ouvert. |
| 20, 23, 24, 25 | Objet absent, capacité disque insuffisante, occupé, extension indisponible. Un ancien transfert peut devoir terminer avant une nouvelle réservation. |
| 31 STALE, 32 REPLAN | Consulter l’issue, acquitter le conflit ou l’abandon, redéclarer le jeu complet sur un ticket neuf. |
| 22 UNCERTAIN, 33 HISTORY | Conserver le ticket. QUERY sur la même session peut retrouver un commit déjà publié. L’absence de reçu, l’ACK, la fermeture ou le changement d’incarnation empêchent toute conclusion d’abandon par défaut. |
| 21 CORRUPT, 26 IO | Le service peut geler les mutations de la lignée. Une ancre possiblement engagée exige une réconciliation indépendante. |

## SDK et portée de la négociation

Rust expose `Session::transactions` et des handles avec session et incarnation. C11 utilise une `nf_t3_session` empruntant exclusivement la paire IPC, un `nf_t3_id` à conserver et une sortie de 128 octets. Ne pas copier un curseur monté ni partager la paire entre appelants sans sérialisation. C++20 fournit une vue non copiable, sans publication implicite dans le destructeur. Les soumissions C asynchrones PREPARE et COMMIT s'observent avec QUERY. Une erreur d'envoi ou de réception ne démontre pas le sort d'un commit. Les clients sans négociation utilisent file-v2. Le registre expire avec l'instance. La restauration d'une ancienne image complète peut rester invisible. Une autorité de fraîcheur durable demanderait un arbitrage distinct.

[En-tête C11](../../../../novaOS/libs/nova-system/include/novafs_t3.h) · [Vue C++20](../../../../novaOS/libs/nova-system/include/novafs_t3.hpp) · [Exemple Rust compilé](../../../../novaOS/docs/api-publiques/fiches/storage/transactions/exemple.rs)

### Entrées des liaisons expérimentales

| Liaison | Opérations et propriété |
|---|---|
| Rust | `Session::transactions` emprunte la session montée. `Transactions` émet le ticket, déclare les handles, réserve, lit, écrit, prépare, confirme et consulte. `call` transporte les autres sous-opérations documentées. |
| C11 | `nf_t3_mount` négocie la paire. `nf_t3_open` et `nf_t3_close` manipulent les handles. `nf_t3_id_new` remet un ticket. `nf_t3_call` exécute l’opération identifiée et copie la réponse. `nf_t3_submit_prepare` et `nf_t3_submit_commit` soumettent sans attendre. Les pointeurs fournis doivent être valides, alignés et sans recouvrement conformément au type. |
| C++20 | `novafs::experimental::transaction` emprunte la session C. `issue()` obtient un ticket, `ticket()` l’expose à son titulaire et `call()` retourne le code de statut. Conserver le ticket pour réconcilier une soumission. |

Les exemples C et C++ sont compilés, liés et exécutés ensemble dans un second processus utilisateur. Le Rust du shell exerce également la publication et sa réconciliation. [Témoin C11](../../../../novaOS/tests/novafs_t3/reader.c) · [Témoin C++20](../../../../novaOS/tests/novafs_t3/reader.cpp)
