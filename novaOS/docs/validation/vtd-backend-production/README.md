# Admission Ethernet par le noyau VT-d

**Le 82574L émulé peut transmettre, recevoir et restituer ses pages sous l’autorité du noyau NovaOS. A8 réseau physique reste fermé sur le MSI et le Dynabook.** Les treize essais du 1er décembre 2026 utilisent le même ELF x86_64. Quatre exercent le retrait nominal et neuf un refus ou une panne. Le support USB physique passif antérieur reste la référence. [English](README.en.md) · [Preuves QMP, PCAP, tests et contrôles UEFI](preuves.zip) · [Empreinte](SHA256SUMS) · [Reproduction](reproduire.md)

## Qui détient le domaine

`physical_domain(groupe, titulaire)` consulte désormais le registre exclusif du noyau x86_64. La fonction délivre un bail si une autorité de plateforme a remis au noyau une unité froide, si le groupe et le titulaire concordent et si les ressources sont disponibles. Chaque ouverture porte l’époque, l’incarnation et l’identité de démarrage. Un titulaire étranger, une faute, une racine héritée ou un ancien bail ferme l’accès. Le jeton applicatif est distinct du témoin de démarrage échangé sur le fil. [Registre et opérations VT-d](../../../kernel/src/hardware/physical_dma/natif.rs) · [Point d’entrée](../../../kernel/src/hardware/physical_dma.rs)

Le seul appelant qui établit aujourd’hui cette remise est le profil Q35 TCG isolé, à un vCPU. Il énumère PCI, résout DMAR, vérifie les BAR et leurs voisins, l’état des périphériques, l’unité, le PHY et la source IRQ. Le noyau sérialise la publication et le retrait. Il conserve la racine, la table de contextes, l’IRTA, la file d’invalidation et le mot de complétion. Le registre admet une source isolée et un DID par unité détenue. L’installation physique sur une unité déjà partagée requiert un transfert de propriété encore absent. [Remise de plateforme](../../../kernel/src/hardware/physical_dma/banc_q35.rs)

Le résolveur indexe les fonctions par segment et RID, dimensionne ses ensembles de RMRR selon l’inventaire et vérifie le budget avant allocation. L’essai couvre 130 fonctions et le dépassement du budget. Le budget de travail par défaut vaut 1 Mio. La lecture ECAM contrôle longueur, version et progression des capacités. Un pont sans preuve de confinement, une portée inconnue, un alias non résolu, un RMRR sur l’unité, un chemin pair-à-pair non maîtrisé ou la présence d’ATS/PRI/PASID empêchent la remise froide. L’enveloppe conserve les bornes du décodeur DMAR et du diagnostic EFI historique. [Résolveur](../../../boot/diagnostic-5u/lib.rs) · [Capacités PCIe](../../../boot/diagnostic-5u/pcie.rs)

Le décodeur de démarrage refuse aujourd’hui une DMAR de plus de 16 Kio, plus de 32 enregistrements DRHD/RMRR ou plus de 128 portées. Ces bornes de traitement protègent la phase de découverte. Leur remplacement par un budget unique devra être qualifié sur des descriptions plus grandes. Le format de traduction pratiqué ici est le mode historique VT-d à quatre niveaux et pages de 4 Kio. Les quotas de 13 cadres et d’un seul vecteur décrivent le bail du banc.

## Ce qui a circulé

Le chargeur lance le noyau NovaOS. Le noyau crée les tables et démarre un processus e1000e en Ring 3, avec son propre espace mémoire et un droit privé. L’acteur sélectionne le profil PCI, examine le PHY, négocie le lien, prépare les descripteurs et valide la réponse. Le courtier noyau garde les MMIO, l’IRQ et les pages DMA. Son interface de laboratoire ne livre aucune adresse physique au processus. Le banc observe les registres et la RAM par QMP/GDB. Un pair séparé répond sur une socket locale fermée au réseau de l’hôte. [Acteur](../../../user/ethernet-pci/natif.rs) · [Courtier du 82574L](../../../kernel/src/hardware/physical_dma/port_82574.rs) · [Observateur](../../../tests/vtd_natif/observateur.py)

| Mode du 82574L | Trames TX/RX de 60 octets | IRQ reçues par NovaOS | Cadres effectivement réalloués |
|---|---:|---:|---:|
| xAPIC, MSI | 1/1 | 2 | 8 |
| xAPIC, MSI-X | 1/1 | 2 | 8 |
| x2APIC, MSI | 1/1 | 3 | 8 |
| x2APIC, MSI-X | 1/1 | 2 | 8 |

Le pair et la capture concordent octet par octet. La marche des tables retrouve la source `00:07.0`, SID `0x38`, DID 1 et une seule IRTE au vecteur `0x56`. Les anneaux TX/RX sont accessibles en lecture et écriture au contrôleur. La page de données TX est en lecture seule pour lui et la page RX en écriture seule. Au retrait, la mesure recoupe les descripteurs terminés, les têtes et queues, les moteurs fermés, le bit PCIe Transactions Pending, le masquage, les états locaux d’IRQ et les invalidations IEC, contexte et IOTLB. Huit lots terminés par WAIT sont observés sur le cycle complet, y compris le premier bail fermé. La racine reste identique. Le contexte et l’IRTE sont absents au réemploi.

L’allocateur CPU réattribue les **quatre anciennes pages Ethernet et les quatre anciennes pages de traduction**. Le témoin externe retrouve huit marques distinctes aux huit adresses physiques observées avant l’arrêt, avec le reste de chaque page à zéro. Le maximum nominal est de **13 cadres épinglés de 4 Kio, soit 52 Kio**. Cinq cadres de service (20 Kio) restent détenus pendant la vie du fournisseur. Le miroir privé des PTE ajoute 16 Kio en activité. Ces chiffres excluent les piles, l’allocateur et les objets de gestion. [Relecture exécutable](../../../tests/vtd_natif/qualifier.py)

| Refus ou panne | Observation indépendante et décision |
|---|---|
| VT-d absent, SATA hérité actif, xHCI présent, NVMe présent | Quatre démarrages, zéro trame. Les unités présentes restent sans racine publiée. Pour xHCI et NVMe, les registres de contrôle, pointeurs de files et commande PCI relus restent identiques. |
| Budget d’initialisation insuffisant | Refus avant publication du contexte du pilote. Seuls cinq cadres de service restent épinglés. |
| DMA vers la garde non mappée | FRCD et trace QEMU concordent sur SID `0x38`, IOVA `0x5000`, cause 6. Aucun paquet. Le groupe est mis en quarantaine avec 11 cadres, service compris. |
| Pilote disparu après soumission, réponse absente, interruption de lien hors session | Trois essais. La route est retirée et l’IEC achevée. Les 13 cadres demeurent épinglés. Une livraison antérieure ou l’expiration du délai ne permet aucune restitution. |

Chaque ouverture nominale exerce également un descripteur non autorisé, un titulaire étranger et une deuxième utilisation d’un ancien droit. Les treize essais ont un écart nul de lectures, écritures, octets et FLUSH sur le support protégé **entre `nova_start` et le verdict**. Son empreinte intégrale reste identique. Les lectures du firmware antérieures à l’entrée noyau sortent de cette mesure. La continuité de nouvelles E/S sur un domaine voisin en activité reste à qualifier.

## Contrôles et reproductibilité

- **Deux hôtes Darwin.** Par architecture, 29 tests du résolveur, 12 tests des pilotes et 74 tests matériels dans dix suites. Les contrôles du courtier relisent également les huit instantanés IRTE et les trois contextes historiques. Les suites qui recouvrent les mêmes mécanismes sont rapportées séparément.
- **Non-régression.** Compilation du noyau passif x86_64 et du noyau AArch64 GICv2. Relecture de six démarrages passifs Q35 historiques couvrant 1/2/4/6/8 CPU, SMT, APIC discontinus et IRQ0 masquée, avec 3 691 264 pixels concordants, huit cas IRQ et deux PCAP. Les résultats ArmVirt GICv2 1/2/4/8 CPU proviennent de l’archive antérieure. La nouvelle campagne active porte sur Q35 mono-vCPU. Le registre conserve 48 sélecteurs ABI. [Qualification historique Q35](../ethernet-vtd-physique/README.md) · [Qualification historique ArmVirt](../correction-regression-dynabook/README.md)
- **Binaire.** Deux constructions en cibles Cargo distinctes donnent le même ELF de 5 781 112 octets, SHA-256 `962335cba50556ca726f227a8bbc9347c510e9d88bd448e7a9969b5468b1fd3b`. La première comparaison, avec les symboles non chargés, divergeait dans `.symtab` et `.strtab`. Le support final les omet. Le débogueur conserve l’exécutable symbolisé à part. Un essai avec les options Live 6A accidentellement combinées a donné le refus R03 avant Ethernet. Le banc contrôle désormais les symboles de profil avant de créer le média.
- **UEFI.** Une seule copie du magasin 5M inactif. Les **72 ouvertures contrôlées**, mise au point comprise, forment une chaîne continue du premier au dernier SHA. Les contrôles comparent identité, métadonnées et contenu de PK, KEK, db et dbx aux originaux avant et après chaque ouverture. Les initialisations observées sont `certdb=04000000` et `VendorKeysNv=01`. Le magasin original a été relu, la copie supprimée et le verrou libéré. L’archive contient les mesures et les treize PCAP.

## Décision pour le MSI et le Dynabook

| Cible | Résultat actuel | Preuve manquante pour l’activation |
|---|---|---|
| MSI GE62 6QC, Killer E2400 `1969:e0a1` | 2 DRHD, 16 fonctions PCI. Le chemin passif distingue HPET et PCI. La voie stricte renvoie `Ambigu` au croisement de leurs identités. | Attribution exclusive des sources DMA/IRQ et des alias derrière les ponts, maintien des voisins SATA/USB, identité/propriété PHY, reset et drainage ALX applicables à cette révision. |
| Dynabook TECRA A50-J, I219-V13 `8086:15fc` | DMAR révision 2, 4 DRHD, 21 fonctions PCI. Lecture topologique réussie. La voie stricte renvoie `Alias`. | Preuve de propriété des demandeurs, ressources PCH/PHY partagées, arbitrage firmware, errata de la révision, limites du reset et preuve d’arrêt du moteur. |

Les refus sont reproduits sur les deux hôtes à partir des collectes et des fixtures publiables. Les deux familles disposent de tests de validation des réponses MDIO. Seul le 82574L émulé a exercé un envoi et une réception avec le courtier natif. L’ouverture aux PC requiert une remise de plateforme vérifiable et une preuve de préservation des domaines voisins déjà actifs. La DMAR, le nom du pilote et un lien PHY établi ne suffisent pas à les établir. [Références matérielles](../../../tests/fixtures/hardware/README.md) · [Spécifications et pilotes consultés](../../ethernet-physique/sources.md)

**Recommandation MOE.** Conserver l’image passive antérieure de 4 005 560 320 octets, dont le SHA-256 intégral a été revérifié (`383985d21fec6655d14150b8a35c18551153ccc4fcb7f2b036ac74202de29926`). Une nouvelle image physique n’apporterait actuellement aucun droit vérifiable aux deux contrôleurs. Le prochain essai actif devra disposer d’une preuve d’admission, d’un chemin de retrait testé et d’une décision A8 distincte. Le profil de liaison directe décrit les conditions de mise en service de `nsh` et `netctl`. [Profil RJ45 proposé](rj45.md)
