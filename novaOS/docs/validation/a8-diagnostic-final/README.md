# Diagnostic passif sur Q35 et décision pour les deux PC

**30 novembre 2026. A8 passif et A8 réseau actif restent fermés.** Le diagnostic a démarré depuis l’image Kingston exacte sous OVMF, avec Secure Boot actif par autorisation de son empreinte. Il a identifié un pilote en Ring 3, refusé l’activation et atteint le HLT local. Le premier EFI n’a encore aucune signature de distribution reconnue sur les deux PC. [English](README.en.md) · [Procédure opérateur MSI et Dynabook](../../ethernet-physique/admission-passive.md) · [Confiance OEM](../../ethernet-physique/confiance-a8.md)

## Candidat et décision

| Objet | Référence |
|---|---|
| Révision de l’image, déjà intégrée dans main | `5879dc09b7844eecaacf4886bc1d34745e4e9045` |
| Fichier conservé dans l’archive locale sœur | `OS-archives/preparation-a8/novaos-a8-labo-4005560320.img` |
| Taille et SHA-256 intégral | 4 005 560 320 octets · `134bcb6504d9fdb4bf31c9aead3d47928b5583258017d4e30d61fb6fa215c0e2` |
| Premier PE · SHA-256 | `61856c13511ddbe3e2d687274714daa44ccaa887436f962cc3855da0ed560f90` |
| PE · Authenticode SHA-256 admis dans la seule copie OVMF | `5205b7ad84ca2abee2ffe007fc68c80e8fc95fa588530a3b03ba2069e1d2380c` |
| Noyau ELF · SHA-256 | `cde0e615965e6c8945a0c63698bd0466dc66b47daeaa2fc72cf288b88328daf0` |

L’image conserve les deux GPT, les FAT32 NOVAOS et NOVALOGS et 24 emplacements de journal vides. Les changements portent sur l’outillage hôte et les tests. La reproduction antérieure a comparé deux constructions. Le présent démarrage a relu l’image, ses partitions et son PE. Aucun support physique n’a servi. [Construction comparée](../preparation-a8/construction.json) · [Contrôle de géométrie](../preparation-a8/capacite.json)

## Deux écritures PCI pendant ExitBootServices

Sur le Q35 mesuré, la première instruction du PE se trouve à `0x11a41000`, l’entrée d’ExitBootServices à `0x13eec96e` et le retour réussi au chargeur à `0x11a1ca3a`. Le banc a examiné 104 entrées de la table de débogage EFI et comparé les instructions en RAM aux modules extraits du firmware exact. OVMF a enregistré le rappel xHCI dans le groupe EFI de sortie des services de démarrage. Il arrête la scrutation du pilote et le contrôleur, puis demande de rétablir les attributs mémorisés avec EFI PCI I/O Attributes(Set). Le masque d’origine est `0x4700`. L’exécution a atteint les RVA `0x2e30` et `0x2eac` de XhciDxe. Les sources EDK II expliquent cette séquence. L’identification du binaire repose sur les empreintes et les lectures du code exécuté. [Modules mesurés](modules.json) · [Rappel EDK II](https://github.com/tianocore/edk2/blob/edk2-stable202408/MdeModulePkg/Bus/Pci/XhciDxe/Xhci.c) · [Attributs PCI EDK II](https://github.com/tianocore/edk2/blob/edk2-stable202408/MdeModulePkg/Bus/Pci/PciBusDxe/PciIo.c)

| Appel dans PciBusDxe | Observation indépendante |
|---|---|
| Enable, RVA `0x7313`, masque `0x4700` | Un cycle PCI de 16 bits vers COMMAND, BDF `0000:00:02.0`, offset 4. Avant, écrit, relu = `7 / 7 / 7`. |
| Disable, RVA `0x733a`, masque `0xa000` | Deuxième cycle vers la même adresse ECAM `0xe0010004`, même largeur et mêmes valeurs. |

Pour chaque appel, des arrêts GDB encadrent l’instruction de Pci.Write de RVA `0x3f1` jusqu’à son retour `0x3f6`. Le journal du modèle PCI contient exactement un événement dans chaque intervalle. Les bits I/O, Memory Space et Bus Master restent à 1. La restitution des attributs fait partie du comportement du pilote firmware. L’omission des deux cycles redondants demanderait une modification du firmware mesuré. Aucune interruption ni notification n’a été masquée. Les deux écritures précèdent le retour au chargeur et l’entrée du noyau. Aucun nouvel événement des classes tracées ne s’ajoute jusqu’au HLT. D’autres registres et effets internes du contrôleur restent hors de cette trace. **Le critère de zéro écriture PCI n’est pas satisfait.** Tout contrat qui accepterait ces deux cycles devra spécifier l’émetteur, l’intervalle, le registre, la largeur, la valeur et l’observation indépendante pour le firmware concerné. Décision MOE en attente. [Attribution et compteurs](nominal.json) · [Trace QEMU](nominal-transactions.log.gz)

## Magasin et contre-épreuves

Le lanceur Ethernet Q35 historique pouvait appeler un constructeur qui enrôlait des clés de test lors d’une campagne réseau distincte. La vérification contrôle désormais les constructeurs directs et leurs deux points d’entrée réseau Q35. L’accord local à usage unique lie profil, entrées, destination, bases et échéance. L’absence d’accord, une autre entrée ou le rejeu provoque un refus avant création. Cette protection de procédure suppose un compte hôte et des outils de confiance. [Incident préservé](../preparation-a8/ecart-banc-udp.json) · [Tests de la garde](../../../boot/preparation-a8/test_politique_ovmf.py)

L’original 5O a été ouvert en lecture. À la construction en mémoire, une empreinte Authenticode a été ajoutée à db. Le diff du magasin de 540 672 octets comprend 189 octets différents. Le banc a vérifié le contenu intégral, le namespace, les attributs et les métadonnées des bases PK, KEK, db, dbx. Il a également contrôlé SecureBootEnable et CustomMode. Les données ordinaires peuvent évoluer pendant un démarrage. Les deux descripteurs du processus QEMU ciblent le même inode privé. [Diff d’admission](admission.json) · [Fin de conservation](nettoyage-magasin.json)

| Essai | Résultat et portée |
|---|---|
| Flash intégralement en lecture seule | Entrée EFI non atteinte en 35 s. Un échantillon de diagnostic séparé a trouvé SMM actif à 8 s. Série vide et zéro lecture SATA au point observé. Le résultat ne permet pas de conclure à un rejet du PE. [Contre-exemples](contre-exemples.json) |
| Premier essai de descripteur inscriptible | QEMU exigeait aussi un descripteur en lecture. Refus avant démarrage du vCPU. Empreinte du fichier identique de part et d’autre. [Contrôles](refus-descripteur.json) |
| Candidat exact avec variables ordinaires autorisées | Bases identiques avant/après. Six lectures SATA, 4 608 octets déjà à l’entrée EFI. Compteurs identiques au HLT. Zéro écriture SATA et deux captures Ethernet sans trame. Pixels identiques à la capture décodée antérieure. [Mesure](nominal.json) |
| PE altéré d’un bit sur la géométrie compacte | Authenticode différent. OVMF affiche Access Denied avant l’entrée EFI puis cherche une autre option. Le SATA totalise **58 lectures, 46 592 octets et zéro écriture**. Même magasin, quatre bases identiques avant/après. Les 58 lectures appartiennent au scénario de repli. [Mesure](refus-pe.json) |

Le PE intact refusé par le magasin 5O original, la configuration altérée et le pilote altéré ont été revérifiés dans les preuves du même candidat. Le lancement nominal courant retrouve le gestionnaire et le pilote Ring 3 dans la série. La preuve indépendante CPL3 avec comparaison des 146 852 et 21 877 octets de code provient du précédent démarrage du même binaire. [CPL3](../preparation-a8/admis.json) · [Original](../preparation-a8/original.json) · [Configuration](../preparation-a8/configuration.json) · [Pilote](../preparation-a8/pilote-altere.json)

## Confinement et non-régression

| Observation | Conclusion admissible |
|---|---|
| Q35 passif | Un DRHD déclaré, unité candidate partagée avec le stockage, droits effectifs inconnus. L’échantillon historique du même profil donnait GSTS et RTADDR nuls. Zéro pilote activé. Le diagnostic ne démontre ni protection préchargement ni drainage matériel physique. |
| Courtier, Darwin ARM64 et x86_64 sous Rosetta | Relecture de 3 contextes, 4 feuilles et 14 pages de tables. Dix contre-épreuves refusées dont RID dupliqué, DID partagé, demandeur attendu absent et cadre commun à deux domaines. Huit captures IRTE et deux ordres de retrait. Les tests de cycle de vie retiennent les cadres sans confirmation distincte du drainage DMA, des invalidations et de la purge IRQ. [ARM64](courtier-arm64.txt) · [x86_64](courtier-x86_64.txt) |
| ArmVirt, nouvelle exécution isolée | 20 trames de l’invité et 32 du pair. Capture ARP, NDP, IPv4 et IPv6 relue indépendamment, volume témoin identique, aucun domaine résiduel. [Mesures](armvirt.json) · [Capture](armvirt.pcap.gz) |
| Réseau Q35 actif, preuves existantes | Relecture des captures 82574L et UDP et des scénarios de pilotes. Le profil actif historique aurait exigé un autre magasin. Le nouveau démarrage Q35 mesure le profil passif uniquement. [Relecture PCI](../../../tests/ethernet_pci/preuves.py) · [UDP](../preparation-a8/udp-q35.json) |
| Codes et interfaces | 10 tests hôtes de garde ou de banque, dont 24 mutations de bases, et 9 tests du registre ABI. Les 48 sélecteurs sont préservés. Le durcissement final des contrôles de descripteurs a été testé sur des fichiers factices après destruction de la banque. |

**Recommandation MOE.** Conserver le candidat pour le laboratoire. Avant une candidature passive par PC, obtenir une chaîne OEM effectivement admise et révocable, l’accord sur les effets du firmware et le repli, une méthode d’observation adéquate si zéro écriture physique est exigé, ainsi qu’un retour Windows et une récupération BitLocker préparés. Le réseau actif exige en plus la propriété de tous les groupes et alias, la séparation du stockage, la protection des pages et des IRQ, le drainage, les invalidations confirmées et la quarantaine en cas d’incertitude. [Dossier opérateur](../../ethernet-physique/admission-passive.md) · [Critères réseau](../../ethernet-physique/admission-reseau.md) · [Reproduction](reproduction.md)

Le nettoyage ciblé a retiré 26,36 Mio alloués dans OS-build. Sur le volume APFS, l’espace libre est passé de 517.74 à 517.77 Gio. Le verrou QEMU est libre. [Mesure](cloture.json)
