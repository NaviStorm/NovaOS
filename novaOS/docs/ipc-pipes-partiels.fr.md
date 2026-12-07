# Lecture partielle des pipes — lot OD, hors main

[English](ipc-pipes-partiels.en.md). Autorisation explicite de Thierry : lecture partielle conservant le suffixe, documentation OD FR/EN sans capacité métier ni écriture P9, contrats existants préservés, commit partagé distinct. La qualification spécifique du noyau reste une condition d’intégration MOE. Aucun changement de NovaFS, de droits, de rôle statique OD, du démarrage physique, d’Ethernet ou de NovaAuth R2.

## Contrat additionnel

`IPC_PIPE_READ = 0x1003c` utilise la porte native v1 et les trois mots `canal, adresse, 184`, sur les deux ISA. Il requiert RECEIVE sur un canal créé comme pipe. Un endpoint IPC ordinaire est refusé avec DENIED. Les sélecteurs réservés 0x1002a, 0x1002b et 0x1002e..0x1003a restent réservés ; les structures, valeurs de retour et règles des anciens appels restent inchangées.

La structure est ReceiveV1 (184 octets, alignement 8), entièrement inscriptible. Version=1, size=184, reserved=0. **Pour ce nouvel appel seulement**, options est la capacité demandée de 1 à 128 octets, sans bits de drapeau. timeout est compris entre 0 et 15 000 comme pour IPC_RECEIVE. Une autre capacité, une taille, version, plage, échéance ou réservation incorrecte conserve les diagnostics natifs correspondants. Une erreur de destination ne consomme aucun octet.

Données : retour `(OK,1)`, kind=1, len entre 1 et la capacité, tag/handle/aux=0, payload inutilisé mis à zéro. Le suffixe reste en tête du canal sous son rang initial. EOF : `(OK,2)`, kind=2, len/tag/handle=0, aux=1, payload nul, uniquement après drainage et fermeture du producteur. Une lecture sur un canal ouvert vide attend ou rend WOULD_BLOCK selon timeout. La révocation, l’annulation, la fermeture et l’expiration restent des erreurs distinctes, jamais transformées en EOF. Un message brut de longueur nulle ou tag non nul est refusé sans consommation ; les clients pipe normaux n’en émettent pas.

Le dépôt partiel reste dans son slot existant. Une offre synchrone partiellement reçue est intégralement admise : le préfixe est livré et le suffixe passe dans un slot dédié du canal. Le producteur reçoit la longueur initiale entière ; aucune réussite fictive de transfert court. L’annulation ultérieure ne retire pas ces octets admis. Une réception historique IPC_RECEIVE peut lire le suffixe avant les messages suivants. Révocation et fermeture du lecteur maintiennent leurs effets sur les capacités ; la destruction du canal restitue ses ressources.

## Bornes et compatibilité

La taille de trame 128 découle du contrat binaire v1. Le suffixe est au plus 127 octets. Les huit slots de dépôts et les quotas de capacités/attentes existants sont conservés. Le slot de suffixe ajoute une réserve bornée par pipe, utilisée seulement par la nouvelle opération : au plus huit dépôts et un suffixe issu d’une offre synchrone. Il tient dans la page Endpoint déjà provisionnée, sans nouvelle allocation par lecture. Les contrôles de rang traitent ce suffixe comme une tête occupée, y compris au débordement du compteur. Toute évolution de ces limites d’implémentation exige une qualification du quota et de l’épuisement ; aucune croissance silencieuse.

`process::pipe_read` et `Launch::read_stdin` gardent leur contrat historique. `process::pipe_read_partial`, `Launch::read_stdin_partial` et `Launch::with_input_partial` sont des points d’entrée additionnels. Sur un ancien noyau, UNKNOWN_CALL remonte au client : aucun repli qui consommerait discrètement toute la trame. Les accès fichier de with_input_partial suivent exactement la même délégation et le même chemin que with_input.

Exemple de bibliothèque, compilé par l’adaptateur OD :

```rust
fn prefixe(launch: &nova_exec_client::Launch<'_>) -> nova_cli::runtime::Result<usize> {
    let mut octets = [0; 3];
    launch.read_stdin_partial(&mut octets)
}
```

Aucun appel existant n’est déprécié ni retiré ; aucun identifiant recyclé. Il n’y a donc aucune réduction de la fenêtre publique de 24 mois. L’extension demeure sur la branche OD avant décision d’intégration, sans promesse de présence sur les noyaux antérieurs.

## Documentation sans métier

Le catalogue partagé expose OD sans ajouter de variante à Program. `nsh` résout ses consultations avant toute sélection de capacité ou ouverture P9 ; `man od` utilise le lecteur et le catalogue existants. Le parseur OD commun fixe les priorités de --help, --version, -- et des erreurs précédant une consultation. L’aide et la version conservent l’identité réelle OD/NovaOS 0.24.0/MIT ; le manuel est le document original du portage. La langue vient du validateur BCP47 commun : langue principale fr valide, français ; sinon anglais. Le terminal natif exige UTF-8 : un diagnostic d’option contenant un octet UTF-8 isolé est rendu avec remplacement explicite, sans prétendre reproduire un flux POSIX arbitraire.

## Recette et preuves

`livraison-od-0240/tests-shared.sh` teste la façade réelle, les sentinelles, 256 capacités de tampon, les refus et l’absence de repli, le catalogue complet, les deux langues, les priorités, le registre ABI historique et le décodeur NXEXEC01. Les sondes noyau `ipc/probes/pipe.rs` exercent réellement EL0/CPL3 : dépôts, offres bloquées, suffixes, ordre, ancien receveur, EOF, mauvaise capacité, mauvaise plage, page retirée pendant l’attente, révocation, refus d’un endpoint ordinaire et restitution mémoire. La suite IPC complète conserve les autres familles et clients.

`qualification-shared.py` utilise OS-build et le verrou commun, une copie de magasin inactif par ISA, les vérifications PK/KEK/db/dbx avant/après chaque boot et les chargeurs de laboratoire déjà audités sans écriture de variable Limine. Les ISO temporaires et copies de magasins sont retirées après arrêt de leurs processus, même sur échec. Aucun firmware physique n’est utilisé. Les résultats acquis et les échecs de banc sont consignés séparément ; une compilation ou un témoin hôte ne vaut pas exécution native.
