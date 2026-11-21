# Divergence conservée après erreur de lecture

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
