# Utiliser NovaFS depuis nsh sous QEMU

[English](nsh-novafs-6f.en.md) · [Contrat du bail](contrat-volume-6f.md) · [Résultats](validation/nsh-novafs-6f/rapport.md) · [Reproduction](validation/nsh-novafs-6f/reproduction.md)

Dans le profil ArmVirt, les touches du clavier USB arrivent sur le canal privé du shell. Le service de fichiers monte le volume P9 de la session. L’invite apparaît après le montage. Les commandes accèdent au répertoire courant et aux objets délégués au moyen du protocole fichier natif. Sur Q35, la combinaison clavier xHCI et stockage rencontre le refus décrit dans le contrat.

| Opération | À l’invite `nsh> ` |
|---|---|
| Navigation et métadonnées | `pwd`, `cd documents`, `ls -l`, `cd /` |
| Espace disponible | `df` affiche le nombre d’octets par bloc, la capacité en blocs et les blocs disponibles après réservations en cours. |
| Lecture | `cat /documents/exemple.txt`, `head -n1 /lignes`, `tail -n1 /lignes` |
| Création et copie | `mkdir essai`, `touch essai/vide`, `cp /controle essai/copie` |
| Renommage et suppression | `mv essai/copie essai/donnees`, `rm essai/donnees`, `rm essai/vide`, `rmdir essai` |
| Composition | `cat /documents/exemple.txt \| wc -l`, `nsh examen.nsh` |
| Assistance | `export LANG=fr`, `ls --help`, `ls --version`, `man ls`, `man df` |
| Résultat | `echo $?` donne le statut de la commande précédente. `exit` demande la fermeture de la session. |

Après la construction décrite dans la procédure de reproduction, ouvrir un terminal au premier plan et lancer `python3 -B novaOS/tests/nsh_6f/native.py aarch64 console 4096`. Le banc crée un volume jetable. Les frappes du terminal sont envoyées au clavier USB émulé. `exit` ferme la session et Ctrl+] retire le clavier. Le volume de cette commande est détruit à sa fermeture. L’essai automatisé de persistance remonte le même fichier disque dans une nouvelle VM.

La touche Tab complète un chemin à partir des entrées accessibles. Le terminal affiche les pages de manuel sous forme de texte sur le canal de sortie du titulaire. Cette forme convient au clavier focalisé, dont le pilote conserve le seul accès aux événements physiques. La session utilise les contrôles et les règles de publication du service P9 existant. Par exemple, la copie témoin choisit un nom libre et la relecture binaire utilise un lecteur indépendant du terminal.

Le profil livré ne fournit pas d’exécutable invité `find` ou `grep`. La branche `codex/grep-natif-0240` documente séparément un exécutable Darwin et un moteur de sélection compilé pour NovaOS. Le profil prend en charge les pipelines existants entre commandes compatibles. La redirection générale `>` et la comptabilité multi-volume restent hors des capacités livrées. Les manuels embarqués détaillent les options et les statuts de chaque commande.
