# Bail du volume de données 6F

[English](contrat-volume-6f.en.md) · [Contrat clavier 6D](clavier-6d.md) · [Qualification](validation/nsh-novafs-6f/rapport.md)

## Autorité et admission

Le superviseur QEMU crée une image P9 neuve dans un répertoire privé de la campagne. Il garde un descripteur ouvert, vérifie le type fichier ordinaire, le couple périphérique/inode, le nombre de liens, la taille, l’identifiant QEMU et l’unicité du branchement au backend raw. Le support interne est un autre fichier. La possession exclusive repose sur l’isolation du processus et du répertoire du banc. Un administrateur de l’hôte fait partie de la base de confiance.

Le noyau ouvre une boîte privée de 4 Kio à usage unique pour ce démarrage. Il publie son époque de 128 bits. VM arrêtée, le superviseur compare cette époque et dépose le type `N6FDATA1`, le RID, le nombre de secteurs, la taille logique et les 20 octets du numéro de série de l’unité VirtIO. Le mot de disponibilité est publié en dernier. Le noyau compare l’époque, le type, le RID et la géométrie avec contrôle de débordement. Il vérifie ensuite la capacité matérielle, le mode accessible en écriture et le résultat de GET_ID avec sa complétion avant la première commande de secteur. Les identifiants FS et LV sont vérifiés par le lecteur P9 après arrêt de la VM. La boîte demande une autorité externe QEMU. Elle ne constitue pas une signature de distribution.

## Acteurs et opérations

Le lanceur crée le relais bloc, le service de fichiers NovaFS, le pilote bloc et nsh. Il relie le canal privé de réception HID au shell indépendamment des canaux de fichiers. Le pilote HID conserve l’envoi sur ce seul canal. Le shell peut afficher et lancer les exécutables autorisés pour ses opérations fichiers. Le courtier valide le PID propriétaire, la génération interne et les droits de chaque appel bloc. INFO/READ, WRITE, FLUSH et CLOSE sont distincts. Les opérations sont liées à un seul transport et vérifient les bornes de secteur et la taille des transferts. L’utilisateur de nsh reçoit uniquement la session de fichiers et ses opérations déléguées. Le droit d’administration du volume et la mémoire DMA restent privés.

L’admission ArmVirt sépare la racine PCIe du clavier, protégée par SMMUv3, de celle du stockage derrière VirtIO-IOMMU. Le profil fixe les branchements synthétiques du banc. Le domaine de stockage utilise sept pages de 4 Kio avec permissions appareil R, R, RW, R, W, W, R dans l’ordre des mappings. Le banc compare les adresses, permissions, rattachements et invalidations à la trace de QEMU. Les baux NOVALOGS et HID conservent leurs périmètres respectifs. Une demande portant le type d’un autre profil est refusée. Trois baux actifs ensemble demandent une qualification distincte.

## Retrait et incertitude

Les états de boîte sont 1 demande, 2 offre, 3 actif, 4 retrait demandé, 7 refus ou quarantaine et 8 retrait confirmé. Le noyau possède ses propres bits irréversibles de fermeture et de perte d’isolation. Un retrait ou une perte bloque les nouvelles soumissions, y compris à la dernière validation avant la notification matérielle. Le superviseur ferme les canaux et joint les acteurs avant de terminer le retrait. Le chemin historique vérifie l’arrêt et les invalidations du domaine concerné. Un retour 8 exige son succès. Une perte d’isolation laisse les ressources épinglées et rend la réutilisation impossible dans ce démarrage. La destruction ultérieure de la VM libère la mémoire de l’hôte.

Sur Q35, la preuve 6D porte sur toute la racine VT-d active et le chemin historique du bloc requiert sa propre route MSI-X remappée. Leur combinaison est refusée avant ouverture du transport. Un contrôle commun devrait établir et vérifier la composition des contextes et des routes, les permissions directionnelles et le retrait indépendant. Les essais de stockage Q35 avec rapports HID injectés sur UART qualifient uniquement ce parcours de transport. A8 reste fermé.
