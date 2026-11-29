# NovaOS v0.25.0 — Phase 6F.1 — Clavier et stockage sur Q35

[English](report.en.md) · [Reproduction et console](reproduction.md) · [Observations QEMU](qualification-6f1.zip) · [Empreintes des binaires](artefacts.json)

**Le clavier USB HID natif et le volume NovaFS P9 fonctionnent simultanément sur Q35 x86_64 en secteurs de 512 et 4 096 octets.** Le parcours part d’un clavier xHCI émulé, traverse le pilote d’entrée et le shell en espace utilisateur, puis le service d’espace de noms, NovaFS et le pilote bloc. Le volume a été remonté dans une nouvelle VM dans les deux géométries. Le lecteur hôte NovaFS a retrouvé les mêmes octets binaires et UTF-8.

Base Git `34c0e63661c83bbdb5be5d5acb13910f095b7dc0`. Le nom du nouveau profil est `input-usb-nsh-6f1-us`, avec la fonctionnalité Cargo `nsh-novafs-6f1`. Le noyau conserve sa version officielle et ses 48 sélecteurs.

## Cause du refus Route

En 6F, `focus::admit` refuse le couple Q35 et clavier natif avant de sonder le disque. Le vérificateur 6D attend toute la racine VT-d pour le clavier, un seul contexte et `GSTS=0xc4000000`. Le pilote bloc autonome attend une unité disponible où installer sa racine et sa table de remappage des interruptions. Retirer seulement la garde laisserait deux propriétaires de la même unité. Le profil 6F historique, rejoué sur le noyau livré, refuse toujours l’admission dans les deux géométries, avant toute opération sur le volume de données. [Garde du volume](../../../kernel/src/hardware/block/focus.rs) · [Vérificateur du clavier](../../../kernel/src/sched/process/ipc/input/native/vtd.rs)

## Contrat des baux

Le banc QEMU possède la VM, ses fichiers ordinaires, le banc mémoire privé et ses boîtes de transfert. Il arme la traduction, la file d’invalidation et le remappage des interruptions avant le départ du vCPU. Après l’initialisation PIO du firmware 5J, il attribue au clavier sa route USB et ses dix pages. Le noyau vérifie le type de transfert du profil, l’époque, le demandeur et les tables avant de prendre la gestion commune. Le volume exige séparément un bail 6F valide, sa géométrie et son identité VirtIO `GET_ID`. Chaque périphérique conserve son détenteur et son périmètre. [Autorité VT-d](../../../kernel/src/hardware/block/shared.rs) · [Bail de volume 6F](../../contrat-volume-6f.md)

| Ressource observée | Clavier USB HID | Volume NovaFS |
|---|---|---|
| Demandeur et domaine | RID `0x10`, DID 6 | RID `0x30`, DID 1 |
| DMA accessible | 10 pages de 4 Kio dans le banc NVDIMM | 7 cadres distincts épinglés dans la RAM système |
| Droits du point de vue du périphérique, dans l’ordre des IOVA | R, R, R, W, RW, R, R, R, W, W | R, R, RW, R, W, W, R |
| Interruption | MSI-X 0, entrée IRTE 5, vecteur `0x54` | MSI-X 0, entrée IRTE 4, vecteur `0x51` |
| Source et destination | Vérification du SID exact, livraison fixe à CPU0 | Vérification du SID exact, livraison fixe à CPU0 |

La racine, la file QI et l’IRTA gardent leur adresse. Le superviseur sérialise les modifications, conserve les entrées des deux baux et vérifie les droits page par page. Le clavier exige une nouvelle IRQ et le TRB correspondant à la soumission avant de livrer un rapport. Le disque conserve son chemin de complétion IRQ. Les lectures bornées du matériel servent à constater les acquittements. Les acteurs utilisateur gardent les capacités IPC existantes. [Routage bloc](../../../kernel/src/hardware/block/vtd.rs) · [Entrée native](../../../kernel/src/sched/process/ipc/input/native.rs)

Au retrait, la source arrête ses soumissions et termine la transaction admise. Le banc clôt l’endpoint et le slot xHCI puis constate l’arrêt du contrôleur. Le noyau relit l’arrêt, masque la source, contrôle la PBA, retire l’IRTE ciblée, attend le `WAIT` matériel et contrôle l’IRR et l’ISR locales. Le stockage réutilise sa séquence de drainage, reset de la seule fonction bloc, masquage et purge. Le retrait des traductions cible le contexte du RID et l’IOTLB du DID avec drainage des lectures et écritures. Chaque lot porte une séquence de complétion croissante dans une page système inaccessible aux périphériques. Une preuve manquante maintient les ressources concernées en quarantaine. [Descripteurs VT-d Intel](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf) · [Modèle intel-iommu QEMU](https://qemu-project.gitlab.io/qemu/system/invocation.html)

Le pilote d’entrée dépose également les notifications de fin et de déconnexion dans la file privée de la session. Au premier essai de retrait du clavier pendant une copie, la fin pouvait expirer pendant que le shell attendait NovaFS. Une commande déjà acceptée peut désormais terminer après la fermeture de l’entrée. Le propriétaire conserve la possibilité de retirer séparément le volume.

## Résultats du 29 novembre 2026

| Essai | Observation indépendante |
|---|---|
| Parcours nominal, 512 et 4 096 octets | Commandes et codes de retour, navigation, copie, déplacement, suppression, pipeline, script, manuels FR/EN. Deux démarrages par géométrie. Vérification des deux ancres P9 et des empreintes des trois fichiers après remontage. |
| Retrait du disque en premier, deux géométries | Le clavier conserve ses dix pages et sa route. Une nouvelle commande `cat /marque` reçoit le statut 11. `echo SURVIVANT` réussit. Les compteurs du volume retiré restent identiques. À la sortie explicite, `nsh` renvoie 5 lors du dernier `CLOSE` du système de fichiers déjà révoqué. Les deux retraits matériels sont acquittés. |
| Retrait du clavier en premier, deux géométries | Une copie de 4 Mio en cours termine sur le même volume. Après le retrait, en secteurs de 4 096 octets, QMP compte encore 2 588 lectures, 4 161 écritures et 1 036 FLUSH. Le lecteur indépendant retrouve la source et la destination identiques. |
| Retrait pendant le traitement d’une véritable IRQ, 4 096 octets | Deux démarrages supplémentaires. Un point d’arrêt d’exécution TCG capture l’entrée exacte du gestionnaire. Au dépôt de la demande, le LAPIC montre `ISR=[84]` pour le clavier ou `ISR=[81]` pour le disque. Après chaque retrait, la source est masquée, sa PBA est vide, le vecteur a quitté IRR et ISR et l’autre bail progresse. |
| Refus d’identité | Époque obsolète, RID étranger, identité de volume discordante, type NOVALOGS, marque de profil absente et présentation du reçu NOVALOGS au clavier. Aucun accès aux secteurs du volume avant admission. |
| Perte de preuve | Le masquage inattendu de la source clavier arrête la session et épingle les sept cadres du disque. Si le banc retient la confirmation d’arrêt xHCI, le clavier conserve ses dix mappings en quarantaine et le disque peut être retiré séparément. |
| Console opérateur | Une session sur pseudo-terminal a réellement envoyé les touches par xHCI. `cat`, `cp`, `df` et la fermeture par fin de saisie ont réussi, avec statut hôte 0. La console opérateur conserve les saisies en mémoire. |

La contrelecture hors VM des dix démarrages positifs rapproche **40 416 interruptions**, **647 075 traductions** et **210 WAIT** des tables, du journal du remappeur et des compteurs invités. Ces nombres décrivent les exécutions archivées. À chaque démarrage, la file comporte 45 descripteurs dont 21 WAIT. Les seules écritures aux registres VT-d après la remise initiale concernent la queue QI. Les trois témoins Q35, disque SATA interne, second disque VirtIO portant NOVAOS/NOVALOGS et backend supplémentaire non attaché, conservent leurs SHA-256 et leurs compteurs à zéro pour lecture, écriture, FLUSH et UNMAP. [Contrelecture exécutable](../../../tests/nsh_6f1/verify.py)

**Non-régressions.** ArmVirt a exécuté le parcours natif et le remontage dans les deux géométries, avec sept invalidations de pages acquittées par retrait. Le chemin Q35 historique avec clavier série conserve son volume protégé et son autre support intact. Les témoins invités 6D et 6E ont réussi sur les deux architectures. Les profils 6B.1 et 6C ont atteint R00 avec quatre vCPU. Le profil 6C a refusé NOVALOGS sans bail. Ces deux profils historiques avaient déjà 12 lectures firmware avant l’intervalle observé, puis aucune E/S interne supplémentaire. Les suites hôtes ont exercé 29 tests Rust sur Darwin ARM64 et autant sous Rosetta, le registre ABI, six contrôles du contrat 6F et cinq groupes de tests du nouvel observateur. La relecture des preuves 6F couvre 38 cellules et 22 suites ou témoins archivés.

## Ressources et limites

Le banc réserve 2 Mio de NVDIMM. Les structures communes occupent 13 pages, soit 52 Kio, dont les tables des deux domaines, l’IRTA, la file QI et sa page de complétion. Les dix pages du clavier représentent 40 Kio dans cette réservation. Les sept cadres du disque ajoutent 28 Kio en RAM système. Le minimum mesuré sur les 17 cellules fonctionnelles surveillées dépasse 333 Gio libres. Aucun autre processus QEMU n’a été relevé dans ces cellules. Les compteurs d’activité servent au contrôle fonctionnel. La performance et la transactionnalité restent celles du périmètre 6F.

La qualification porte sur la topologie Q35 de laboratoire, un vCPU, un remappeur VT-d, xAPIC, des pages de 4 Kio et ATS désactivé. L’autorité QEMU fournit le transfert initial et le contrôle du cycle xHCI. Le troisième support NOVALOGS était protégé sans bail actif. La coexistence de trois baux actifs, la réadmission après quarantaine et le matériel physique restent hors qualification. A8 reste fermé. La trace VT-d observe les permissions dans les entrées de traduction. Les essais de révocation couvrent les deux ordres et les deux interruptions en service. Un blocage illimité d’une commande utilisateur nécessite le retrait explicite ou la supervision de son service.

Le média Q35 qualifié porte le SHA-256 `769974e285bc1d583d20c72689148605d59d9292fd4bade7243d8bbb9d2875a9`. L’archive durable réunit les noyaux, les acteurs, les médias et les résultats nécessaires. [Inventaire et empreinte de l’archive](artefacts.json)
