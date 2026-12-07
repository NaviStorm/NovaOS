# OD — profil natif et limites d’intégration

[English](PROFIL-NATIF.en.md). Le bilan de qualification distingue les vrais ELF exécutés, le noyau exact de main et le lot partagé proposé. Aucun nouveau rôle OD, changement NovaFS ou contournement de signature n’est introduit.

## Exécutables et types

Deux ELF statiques utilisent `nova-exec-client`, les cibles `aarch64-unknown-none-softfloat` et `x86_64-unknown-none`, et le linker `novaOS/user/novafs/service.ld`. Ils n’ont aucun segment PT_INTERP/PT_DYNAMIC ni segment simultanément inscriptible et exécutable. Le parseur, le moteur et la conversion flottante sont communs au Mach-O et aux ELF ; aucun exécutable Linux ni snprintf n’est nécessaire.

Le profil numérique est explicitement celui de GNU 9.12 macOS ARM64 sur les deux ISA : C/S/I/L entiers de 1/2/4/8 octets ; fH et fB de 2, fF de 4, fD/fL de 8. Le long double étendu GNU x86_64 n’est pas annoncé ni approximé. Les formats indisponibles sont refusés. La classification native des octets est ASCII. Voir [MATRICE.md](MATRICE.md).

## Interfaces effectivement employées

Le bloc NXEXEC01 porte les arguments et les droits délégués. Les fichiers passent par `Launch::with_input`, les sorties par `write_stdout` et `write_stderr`. Les ELF ne font aucun appel à `IPC_PIPE_READ=0x1003c` ni aux nouvelles façades partielles. Les signatures sont propres à OD et vérifiées avec la clé publique du laboratoire ; aucune signature CUT n’est réutilisée.

Le transport historique admet 32 arguments UTF-8 et 2 560 octets encodés. Il ne transmet pas les drapeaux LANG/POSIXLY_CORRECT que le client sait décoder : `exec_snapshot_lab.rs` initialise l’en-tête à zéro. Les consultations documentaires publiques ne dépendent pas de ce chemin métier.

## stdin, limites et fermeture

Le client historique reçoit des messages entiers, jusqu’à 128 octets. OD demande donc au minimum 128 octets pour stdin puis applique -j/-N. Les sorties peuvent être exactes tout en consommant le suffixe inutilisé du dernier message. Un tampon local ne peut remettre ce suffixe dans le canal après la sortie du processus. Le pipe n’admet actuellement qu’un lecteur : la proposition partielle ne fournit pas, à elle seule, un descripteur partagé ou un transfert de lecteur.

Les tests complémentaires dépassent une trame (216, 324 et 1 296 octets), franchissent les frontières de lecture et vérifient les limites et EOF. Leur résultat effectif est celui du bilan, et non déduit du code du banc.

Une fermeture ou révocation native produit un code runtime, traduit par OD en échec 1. NovaOS n’implémente pas le signal POSIX SIGPIPE par cet appel. Les trois scénarios SIGPIPE réussis sur Darwin ne sont donc pas attribués à l’invité.

## Niveaux de qualification

Le banc historique exécute les ELF OD signés depuis nsh dans des images P9 jetables. Son raccord générique signé est propre au laboratoire et distinct de nsh ordinaire. Le témoin NXFLUX donne un compte total et jusqu’à 64 octets par sortie : les cas sélectionnés tiennent intégralement dans cette borne et vérifient aussi stderr du producteur. Aucun préfixe n’est présenté comme la comparaison d’une sortie plus longue.

Le noyau exact de main est examiné séparément, sans le lot `33bfa7c6` et sans correctif d’export. Son fournisseur d’admission et la résolution ordinaire des programmes ne sont pas assimilés au banc historique. Le rapport indique explicitement si une exécution OD y a réellement eu lieu.

## Documentation ARC-026

Le lot partagé ajoute OD au catalogue commun et route --help, --version et man avant toute capacité métier. Ses 36 consultations (FR, EN et repli anglais pour une étiquette invalide, sur quatre profils) ont réussi avec zéro écriture P9 mesurée. La validité de ces preuves est conservée tant que ces sources et ces noyaux restent identiques. Leur intégration dans main attend la MOE.

L’ELF traite l’aide et la version avant d’ouvrir les fichiers métier. Cela ne prouve pas l’absence d’écriture TMP du lanceur historique ; cette propriété est démontrée par la route documentaire publique distincte. Les manuels MIT Markdown et roff FR/EN sont fournis, avec l’identité NovaOS réelle.

## Dépendances obligatoires et améliorations facultatives

La lecture partielle est une proposition facultative pour les ELF actuels. Un fournisseur autorisé du lancement générique signé et son raccord nsh sont en revanche nécessaires à une livraison ordinaire hors catalogue statique. La restitution d’un suffixe à un autre lecteur exige un contrat supplémentaire. Ces arbitrages ne sont pas résolus par une réussite du moteur ni par les mesures macOS. Voir [INTEGRATION.md](INTEGRATION.md) et [LOT-PARTAGE.md](LOT-PARTAGE.md).

[Limite du bail sur douze ouvertures sous TCG](LIMITE-BAIL-LAB.md) : échec global 5 conservé, malgré la sortie OD correcte ; le profil à un fichier long est distinct.
