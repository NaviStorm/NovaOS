# Droit de prise en charge Ethernet · v0.25.0

[English](rights.md) · [Six lectures et SHA-256](unites.json) · [Qualification physique précédente](../v025-r05-msi/physique.md)

## Décision par contrôleur

Les deux relevés STANDARD de l’image `e4b568fc` sont historiques. La [projection](projection.py) vérifie leurs empreintes et recoupe identité, révision et rattachement DMAR. Les nombres de fonctions indiquent une portée déclarée. Ils ne définissent pas un groupe isolé. Tous les registres du tableau sont hexadécimaux.

| Cible | Unité | Fonctions | VER | CAP | ECAP | GSTS | Décision |
|---|---|---:|---|---|---|---|---|
| MSI graphique intégré | FED90000 | 1 | 10 | 1C0000C40660462 | 7E3FF0505E | 0 | Hors chemin Ethernet |
| MSI ALX B0 | FED91000 | 15 | 10 | D2008C40660462 | F050DA | 0 | Garde du groupe absente |
| Dynabook graphique intégré | FED90000 | 1 | 40 | 1C0000C40660462 | 29A00F0505E | 40000000 | Hors profil actif legacy |
| Dynabook ports 07.0 et 07.1 | FED84000 et FED85000 | 1 chacun | 10 | D2008C40660462 | F050DA | 40000000 | Hors chemin Ethernet |
| Dynabook TGP | FED91000 | 18 | 10 | D2008C40660462 | F050DA | 40000000 | Racine héritée |

FSTS vaut zéro dans les six échantillons. Sur les deux unités Ethernet, MGAW autorise 39 bits et SAGAW permet la marche à quatre niveaux. Les files d’invalidation, les deux drainages et le remappage IRQ avec identifiants étendus sont annoncés. Ces bits indiquent ce qui est programmable. Ils ne témoignent d’aucune purge effectuée.

* **MSI** `03:00.0 1969:e0a1 rev 10`, COMMAND 0007. Les décodages E/S et mémoire ainsi que BME sont hérités. Le profil de prise exige une fonction déjà remise avec E/S et BME fermés. Même avec GSTS nul, les chemins des ponts (ACS CAP 000F, CTL 0000), les alias, les réservations RMRR, le GPU discret GM107 et les voisins stockage/USB restent à couvrir. Le veto VSEC demeure. Il faut une preuve indépendante d’exclusion des chemins de contournement ou la maîtrise du groupe inséparable entier.
* **Dynabook** `00:1f.6 8086:15fc rev 20`, COMMAND 0006. RTPS vaut un sur les quatre unités, TES vaut zéro. Ne pas parcourir, écraser ni désactiver une racine héritée. Obtenir du propriétaire la cessation des soumissions, le drainage des transactions et la remise des sources de FED91000, y compris les consommateurs des réservations firmware et des routes IRQ. Prouver aussi l’exclusion de l’agent de gestion et la propriété du PHY. SWFLAG seul ne transfère aucune de ces autorités.

## Mécanismes exécutés

1. [Autorité VT-d](../../../kernel/src/hardware/physical_dma/natif.rs). L’installation à froid exige toujours la garde externe de la plateforme, les ponts et alias prouvés et les sources drainées. Le noyau conserve le [périmètre](../../../boot/diagnostic-5u/garde.rs) trié des fonctions, titulaires, classes et sources d’interruption. Il refuse une nouvelle racine en présence d’un pont ou d’une réservation concernés. Un second domaine utilise la même racine uniquement sur concordance. Les DID restent locaux. Une demande irrecevable ne crée aucun droit. Ce chemin ne sait pas reprendre à chaud une unité OEM occupée.
2. Le noyau lie les vues de configuration épinglées aux identités et révisions. Il vérifie le profil VER/CAP/ECAP avant la première écriture de racine et autour des vérifications de tables. Un écart commun détecté par ces contrôles rend l’unité indisponible. Le retour spontané à la valeur initiale ne la rouvre pas. L’exclusion du hotplug et des changements concurrents reste une obligation du fournisseur. Les relectures seules ne couvrent pas un aller-retour invisible entre deux observations.
3. Sur le chemin TX normal du 82574L émulé, sous le verrou des unités, le noyau revérifie le jeton, le RID, les pages empruntées, les tables, le DID et la route IRTE juste avant BME. Deux lectures de COMMAND doivent concorder. Seul BME change à cette étape. Le noyau relit ensuite l’état. Les injections négatives dédiées du banc restent réservées à Q35. Au retrait, contrôle BME fermé après drainage, retrait des contextes, invalidations et attente matérielle avant restitution. Un doute retient les cadres. Un veto logiciel ne constitue pas une preuve d’arrêt électrique.
4. [Pilotes et courtier](../../../user/ethernet-pci/prise.rs). Deux exécutables Ring 3 sélectionnent la famille et la révision. Le gestionnaire doit vérifier indépendamment l’identité, la garde, le domaine, le masquage, la purge, le PHY et le repos MAC. Sous exclusion il compare, commute puis relit uniquement INTX_DISABLE sur ALX ou SWFLAG sur TGP. Le canal privé ne transporte aucune adresse physique libre. Le chemin INTx doit déjà être neutralisé. Un ancien constat ALX 0002 → 0002 pouvait passer côté pilote malgré l’absence de transition. Il est désormais rejeté des deux côtés. Après les deux observations IPC, la garde est vérifiée de nouveau avant la première base.
5. Les RX étaient réarmés en continu. Le simple comptage des prêts conduisait à une quarantaine même après un arrêt normal. Le message privé 19 version 1 transporte deux compteurs absolus LE64 après arrêt et double observation. Le pilote consomme son port et peut opposer un veto. Le gestionnaire compare sa propre plage FIFO, vérifie le solde hors RX, la révocation, les invalidations, l’incarnation et la séquence avant de restaurer le seul bit sous garde. Une égalité des indices modulo 256 ne suffit pas. Une rupture de canal ou une réponse inconnue impose la rétention. La corroboration autorise le gestionnaire à examiner la restitution. Elle ne libère aucune page. L’ancien retrait conservateur et le protocole 82574L subsistent. Les deux côtés ALX/TGP du canal privé doivent être mis à jour ensemble.

## Portée des droits

| Périmètre | Accordé | Refusé ou manquant |
|---|---|---|
| Deux PC, candidat passif | Diagnostic CPU temporaire RO/NX/UC selon attribution | Aucun pilote actif, aucun nouveau BME, DMA, IRQ, reset, écriture de support ni remise OEM |
| Deux ELF ALX/TGP en VM | IPC de test, descripteurs et copies CPU sur modèle distinct | Aucune preuve de bus, lien PHY, MSI ou drainage physique. Le fournisseur de garde est simulé |
| Q35 actif 82574L | Courtier noyau instrumenté, pages et IRQ du bail virtuel, pair isolé | Aucun accès brut Ring 3. Aucune transposition automatique aux deux autres MAC |
| ArmVirt/GICv2 | Non-régression de démarrage | Aucune qualification VT-d ou Ethernet PCI physique |

Le fournisseur matériel OEM des preuves de garde et le raccordement effectif du courtier aux registres ALX/TGP restent absents. Le chemin matériel du portail réseau est spécialisé 82574L. Le modèle Ring 3 n’est jamais accepté comme fournisseur de production. A8 reste fermé.

## Références

Linux local 7.4.0-rc2, GPL-2.0, `drivers/net/ethernet/intel/e1000e/ich8lan.c` (acquire/release SWFLAG, lignes 1877–1960) et `drivers/pci/quirks.c` (famille des exceptions MSI/INTx, lignes 3186–3217). Ces mécanismes éclairent la transition locale. Le contrôle de propriété reste propre à NovaOS. Aucun code GPL repris. Voir aussi les [limites des groupes VFIO](https://docs.kernel.org/driver-api/vfio.html) et les [références matérielles du projet](../v025-r05-msi/references.md).
