# NOVALOGS v2 sur Q35 · qualification du 2 décembre 2026

**Le noyau a enregistré automatiquement BOOT0001 après ExitBootServices, vérifié les cinq fichiers et atteint son arrêt terminal.** L’image x86_64 de laboratoire est identique à celle du mandat précédent. Le nouveau travail porte sur l’autorité du banc et la mesure indépendante. Le diagnostic matériel a rendu son propre refus, car cette configuration Q35 ne présente aucun pilote Ethernet compatible. Le résultat de persistance est positif. [English](qualification-v2.en.md) · [Preuves synthétiques](preuves-natives-v2.zip) · [Reproduction](reproduire.md)

## Un démarrage, trois observations

1. **Avant la remise**, le banc identifie le chargement USB depuis l’ESP, vérifie le PE et l’ELF, la VM, le support exclusivement ouvert et sa continuité au port 1, route directe, LUN 0. Les 2 393 transactions héritées sont achevées, le xHCI est arrêté et les tables VT-d concordent. Après le retour réussi d’EBS, le débogueur surveille les 43 adresses de fonctions Boot Services du firmware Q35 jusqu’au point terminal. Aucun de ces points n’a été atteint.
2. **À la demande du noyau**, le banc confronte son défi au bail courant, vérifie que BOOT0001 est entièrement vierge, puis signe dans le domaine Ed25519 `NovaOS/QEMU/NOVALOGS/post-EBS/v2`. La signature lie le défi, l’époque, la VM, l’incarnation du fichier, les empreintes des composants, les prêts et tables DMA, les anneaux et la génération. Les trois LBA signés et les cinq tailles immuables de cette version déterminent toutes les étendues. Le gardien les confronte aux deux GPT et aux deux FAT. Les services de journalisation ne détiennent ni clé ni adresse bloc librement sélectionnable.
3. **Après consommation**, le noyau vérifie les CSW, les tags et la relecture octet par octet. Le gardien NBD réalise un fsync et contrôle le condensat de chaque tranche relue avant l’écriture suivante. Il vérifie les quatre SHA-256 avant d’accepter le marqueur final. Le décodeur SCSI de QEMU donne l’opcode et le LBA, la trace USB donne la soumission et l’acquittement, QMP fournit les compteurs. La contrelecture réapplique les secteurs capturés sur une copie mémoire du support initial et vérifie l’empreinte de toute l’image.

| Mesure du démarrage nominal | Résultat |
|---|---|
| Fichiers utiles | RAPPORT.JSON 4 095 octets, JOURNAL.TXT 1 719, COLLECTE.BIN 5 254, MANIFEST.JSON 164, SHA256SUMS 316. Total **11 548 octets**. |
| Transport BOT | **8 WRITE(10), 8 SYNCHRONIZE CACHE(10), 8 READ(10)**. 14 336 octets écrits et autant relus. Les 24 commandes ont été acquittées. |
| Secteurs de 512 octets effectivement différents | **70706–70713, 70770–70773, 70898–70908, 72947–72951**, bornes incluses. Le marqueur occupe le dernier LBA 72951. Tous les autres secteurs sont identiques, GPT et NOVAOS comprises. |
| SHA-256 du support de 71 303 168 octets | Avant `a4fac80fe582fa03aca297258e08340f3ee31c232d87878dca4802ca73686964`. Après `198e59ffa1b04e8c548338faf50181620df590f2aaca10cdf524d1b4d14942aa`. |
| Durées sur l’hôte | **95,7 ms** du premier WRITE à la dernière relecture au gardien. **142,8 ms** de la remise au point terminal, débogueur compris. Une observation. |
| Drainage | Chaque anneau bulk a avancé de 32 TRB. Le curseur d’événements est passé de 366 à 430, soit 64 événements. Aucun transfert en vol. Prochains TRB non publiés, contrôleur arrêté, racine et tables DMA identiques. |
| Interruptions et stockage | Autorisation générale d’interruption xHCI désactivée. Le registre local IMAN conserve la valeur héritée 3. Zéro lecture, écriture, FLUSH ou UNMAP sur les témoins SATA et NVMe, dont chaque octet est également contrôlé. |

## Refus et intégrité

| Cas de laboratoire | Observation attendue et vérifiée |
|---|---|
| Reçu du démarrage nominal présenté à nouveau | Défi différent, aucune écriture, QR. Une seconde consommation par l’autorité au sein de la session nominale a également été refusée. |
| Reçu expiré ou signature altérée | Deux démarrages distincts, aucune écriture, QR. |
| Incarnation contradictoire à la remise | L’observateur de portée refuse de transmettre le reçu. Le noyau constate l’absence de bail, aucun secteur modifié. |
| Remplacement après signature | Retrait du support initial et branchement d’un clone au même port avant consommation. Révocation, QR, zéro E/S sur le clone. Les deux supports gardent leur empreinte. |
| BOOT0001 déjà validé | Le banc redémarre avec la copie complète du support nominal après export. Il refuse de signer pour l’emplacement occupé. L’ancien rapport reste intact. |
| Échec du premier FLUSH | Le gardien renvoie une erreur avant fsync. Quatre secteurs de la première tranche sont restés visibles. L’emplacement est interrompu, le secteur du marqueur reste vierge et le noyau affiche le QR. |

La campagne finale utilise une copie temporaire du magasin OVMF 5M inactif pour huit démarrages successifs. Les quatre bases de confiance sont vérifiées avant et après chacun. Le banc contrôle l’original à la suppression de la copie. Le noyau, le port et la clé publique sont ceux du profil de laboratoire. Les 17 tests hôtes du gardien ont réussi sous Darwin ARM64 et x86_64 Rosetta. Les deux tests des limites 6C et la vérification des 28 démarrages archivés du domaine historique ont réussi.

**Écart de banc corrigé.** Lors de l’essai préparatoire de remplacement, le vérificateur cherchait encore le backend USB initial dans les compteurs finaux de QMP. QEMU retire ce backend lors de device_del. La mesure utilise désormais les derniers compteurs avant retrait, la comparaison intégrale du fichier toujours détenu par le gardien, et les compteurs et l’empreinte du clone après retrait. Le refus et le QR avaient déjà été observés dans l’invité.

**Limites.** La mesure couvre une VM Q35, une incarnation admise et un seul emplacement. Le banc conserve les pages épinglées après l’arrêt. Leur invalidation en vue d’une réattribution à un autre titulaire reste hors qualification. La durabilité mesurée s’arrête au fsync du fichier hôte, et l’observation des Boot Services aux entrées publiées par cet OVMF. Aucun support physique n’a été préparé. A8 réseau physique reste fermé.
