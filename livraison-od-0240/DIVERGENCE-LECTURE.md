# Divergence conservée après erreur de lecture

[English](DIVERGENCE-LECTURE.en.md).

La campagne `build/od-io-1795287716612945000` échoue sur le cas 8 :
`od -j1 REPERTOIRE FICHIER`, avec un fichier fictif de 32 768 octets.
Les deux programmes rendent 1 et le même diagnostic « Is a directory ».
Nova poursuit les fichiers suivants. GNU 9.12 imprime la première ligne du
fichier, une ligne de zéros supplémentaire, puis une adresse finale de 33,
et s’arrête. La comparaison reste en échec ; aucune sortie n’est normalisée.

Dans `src/od.c` du commit c0f8514d989184921d9b12a4d103a7b23abc5af8,
`read_block` remplit un bloc depuis le fichier suivant tout en retournant false
pour l’erreur précédente. `dump` écrit ce bloc complet, bascule l’indice, quitte
sa boucle sur l’erreur, puis son traitement final utilise l’autre bloc avec
le compteur de lecture encore non nul. Lors du premier bloc, cette autre zone
n’a pas reçu de données d’entrée. Cette analyse ne justifie pas de produire
artificiellement une ligne de zéros dans Nova.

La fonction gnulib `xinmalloc` délègue à `xireallocarray(NULL, ...)` ; elle ne
demande pas une initialisation par zéro. Source examinée : lib/xmalloc.c,
commit gnulib 106e9b2384d08a1696fcbd40cbab52237943f208, SHA-256
`a0574d6ac9739d504bce3a2286b32f5e9345d1f070f0515f064c4b1036476359`.
Ce source GPL demeure dans build/od-reference, hors archive Nova.

Le premier témoin `build/od-gnu-read-error-1795288819263981000` reproduit la
ligne de zéros. MallocPreScribble seul ne change pas sa sortie sur ce Mac ;
il ne constitue donc pas une preuve expérimentale de variation de l’allocation.
Le script original `gnu-read-error.py` complète le témoin par une interposition
locale aux processus d’essai, qui remplit les nouvelles allocations de 32 octets.
Son résultat doit être consigné séparément ; aucun résultat n’est présumé.

Cette divergence empêche de déclarer la compatibilité exacte complète.
Les autres développements, mesures et archives continuent indépendamment.

## Confirmation expérimentale

`build/od-gnu-read-error-1795293914999020000` contient les trois exécutions et
la trace d’interposition active. Le remplissage A5 des nouvelles allocations
change la seconde ligne GNU : ses huit mots deviennent `122645` (A5A5), alors
que cette valeur n’existe pas dans l’entrée. Le statut reste 1 et la première
ligne reste celle du fichier. La variation de sortie est donc observée, pas
seulement inférée du source. Aucune donnée non initialisée n’est lue dans Nova
pour reproduire ce comportement ; la divergence reste comptée comme échec.

## Chaînes de longueur zéro avec une limite finie

Un autre cas a été découvert pendant la préparation des témoins invités :
`-An -S0 -N1` sur le corpus fictif de 108 octets. GNU émet la chaîne initiale
puis des lignes vides sans progresser. L’oracle du premier essai a été arrêté
explicitement ; aucun invité n’avait encore été lancé dans ce répertoire.
Le banc `gnu-strings-limit.py` conserve un rejeu borné à deux secondes, sortie
vers /dev/null, et la comparaison de terminaison avec Nova.

Dans `src/od.c`, `dump_strings`, lorsque string_min vaut zéro et address atteint
end_offset, la condition d’arrêt externe reste fausse, la boucle de lecture
n’avance plus et la ligne vide est répétée. Nova termine à la limite demandée.
Cette divergence reste déclarée ; reproduire cette boucle illimitée n’est pas
présenté comme un correctif. La matrice invitée utilise séparément `-S1 -N2`
et `--strings=1 --read-bytes=2`, avec un délai maximal des témoins GNU.

## Régression sûre indépendante de GNU

`regressions-od.py` vérifie séparément que tous les octets du fichier fictif suivant sont rendus après l'erreur de répertoire, avec statut 1, et que `-An -S0 -N1` termine sur la chaîne d'un octet. Les résultats sont calculés depuis l'entrée initialisée, sans utiliser la sortie GNU fautive. Le différentiel strict E/S conserve son échec et son code de retour ; cette recette n'en assouplit aucune assertion.

Le même défaut GNU apparaît quand stdin est initialement fermé puis suivi d'un fichier valide (`od - FICHIER`). La sortie s'arrête après le premier bloc et le bloc non initialisé. Les variantes avec stderr ouvert ou fermé restent deux divergences strictes dans regressions-od.py. Nova restitue indépendamment tous les octets attendus ; cette assertion de sûreté est distincte du résultat différentiel. En terminant normalement le fichier, Nova peut aussi détecter EBADF à la fermeture finale de stdin, alors que le chemin interrompu GNU a encore le fichier suivant ouvert sur le descripteur réutilisé. Ces diagnostics ne sont pas normalisés.
