# NovaOS v0.25.0 · Géométrie ECAM et qualification VT-d

4 décembre 2026 · [English](README.en.md) · [Sources et provenance](sources.md) · [Reproduire](reproduire.md) · [Empreintes](SHA256SUMS)

**Décision proposée.** Soumettre l’image aux deux essais passifs STANDARD et QR sur chaque PC lorsque la MOE les autorisera. Attendre ces quatre résultats et la validation MOE avant intégration. **A8 réseau physique fermé.** Le refus dû à la longueur MCFG est reproduit puis corrigé sur modèle. Le premier obstacle suivant sur chaque machine reste à mesurer.

## Image commune x86_64

| Élément | Valeur |
|---|---|
| Sources du candidat | `5ad1f524c83a9cfaa519e1286aae7fc4f0242b2e`, sur la lignée `35f5155e67b4aaf8cafcc6b280d8259fbd6787c6` |
| Fichier privé, depuis le répertoire parent du dépôt | `OS-archives/v025-geometrie-ecam/novaos-passif-4005560320-3a2e7e5e.img` |
| Taille logique | 4 005 560 320 octets |
| SHA-256 de tous les octets | `3a2e7e5eb9ca0aa728c43f55965a0e8580a9d6885ea697a2e52f28b4d54ffa79` |
| Reproductibilité | Deux constructions identiques des quatre fichiers de démarrage, puis comparaison intégrale des images et relecture du SHA-256 en archive. [Détail](qualification.json) |

Conserver cet exemplaire livrable jusqu’à remplacement et validation des deux PC. Son allocation initiale mesurée est de 16 352 Kio sur APFS. Les preuves publiées permettent le rejeu sans VM. Le noyau réseau actif de laboratoire a une empreinte différente et reste exclu de cette image.

## Cause du refus et correction

Le [registre physique](../qualifications-demarrage.md) consigne les deux succès Dynabook sur l’ancienne image `f84e5830`. Les 21 fonctions EFI étaient recensées mais le diagnostic s’arrêtait avant le premier retrait. La route racine était recoupée, avec titulaire PI inconnu. Le MSI était indisponible pour cette série. La dérogation porte uniquement sur la poursuite du développement. Le [rectificatif de source Intel](sources.md) distingue le document Rocket Lake du profil Tiger Lake.

Le contrôle introduit par `60af5dbc240e71d27a2d8e49dcfebde817f85c98` dans `Observation::route_ecam` exigeait, pour une entrée unique commençant à zéro, que `(dernier_bus + 1) << 20` égale la taille de PCIEXBAR. Le parcours natif imposait aussi une entrée unique. Cette égalité confondait l’espace réservé avec les bus publiés. Q35 et le relevé MSI couvrent les 256 bus et masquent donc l’erreur.

Sur le Dynabook, la [table Windows vérifiée](sources.md) borne les bus à 0–88. Le registre observé `C0000001` décode 256 Mio à partir de `C0000000`. La fenêtre candidate de 89 Mio se termine avant `C5900000`. La dernière page possible commence à `C58FF000`. Les 167 Mio jusqu’à `D0000000` restent exclus et inaccessibles.

La [contre-épreuve](comparaison-ecam.txt) compile les deux lecteurs avec la même fixture réduite, puis change seulement le dernier bus. L’ancien lecteur atteint les quatre unités à 255 et produit le refus physique à 88 avec zéro retrait. Le nouveau atteint quatre unités dans les deux cas. Les 2 426 retraits de ce montage incluent une sonde du pont supplémentaire. Cela isole la cause du message. Les valeurs MMIO et la carte injectées ne prédisent pas la suite sur le PC.

### Du bus annoncé à la lecture autorisée

1. **Décodage matériel.** Vérifier activation, taille, alignement et fin du décodeur. Conserver toute son étendue dans les exclusions, même pour un trou ou une fin non publiée.
2. **Réservation.** Recouper EFI, PI, ressources PCI et plateforme, mémoire Limine, RAM, ACPI, RMRR et fenêtres voisines. Dans le cas de route PI recoupée utilisé par la fixture, exiger aussi le titre complet, la plage EFI MMIO exacte sans alias virtuel et les attributs compatibles. Le titulaire inconnu seul échoue.
3. **Description.** Le [plan](../../../boot/preparation-a8/geometrie_ecam.rs) traite chaque couple segment et intervalle. La base MCFG désigne le bus zéro. Une page vaut `base + (bus << 20) + (devfn << 12)`, même pour un début non nul. Valider les bornes avant lecture. Refuser inversion, débordement, segment contradictoire, chevauchement physique ou double attribution d’un bus. Un trou reste interdit.
4. **Accessibilité effective.** Le [parcours](../../../boot/preparation-a8/ressources_natives.rs) exige des racines prouvées séparément, suit les ponts avec leurs bornes, vérifie identités, population et stabilité. Un bus annoncé peut être inaccessible. La fixture couvre plusieurs segments, plusieurs bases, deux racines, un départ non nul et les chaînes PCIe non monotones MSI. Les tests parcourent les 256 numéros de bus sur trois segments, aux deux extrémités de fonction.
5. **Attribution CPU.** Le [lecteur](../../../kernel/src/memory/mmio_passif.rs) recoupe le pont, la mémoire décodée, MCHBAR et ses voisins, les décodeurs stables, les BAR concurrents et les portées DMAR. SPI interne derrière DMI reste une exclusion. Aucun accès à sa page dans le modèle. Une contradiction bloque ses dépendances.
6. **Droits.** Une seule page temporaire BSP en lecture seule, non exécutable, non cachable. Vérifier la traduction puis le retrait. Un retrait incertain arrête les lectures et conserve la quarantaine. Aucun prêt DMA, IRQ, pilote actif, écriture NOVALOGS ni remise xHCI dans le candidat.

La taille du plan suit les entrées. Le lecteur ACPI amont conserve sa garde de 32 entrées pour borner le traitement au démarrage. Au-delà il refuse la table. Son évolution exige un budget mémoire contrôlé et des essais de tables étendues. Le profil Intel actuel reconnaît 64, 128 ou 256 Mio sous 39 bits. Il produit une preuve de racine au segment 0, bus 0. Plusieurs racines ou décodeurs indépendants sont exercés sur modèle. Le noyau refuse une racine supplémentaire tant que le producteur correspondant manque. Aucune règle ne sélectionne un modèle de PC.

## Jusqu’aux registres

Le diagnostic traite d’abord l’unité affectée à Ethernet, en gardant toutes les exclusions. Pour chaque correspondance individuelle, il recoupe les décodeurs avant et après lecture. Les [lectures bornées](../../../kernel/src/hardware/physical_dma/lecture.rs) contrôlent deux fois VER, CAP, ECAP, GSTS et FSTS sans acquittement. RTADDR, IQA si QI et IRTA si IR restent opaques. Seuls présence et mode applicable sont exploités. Aucun pointeur DMA hérité n’est suivi.

| Adresse déclarée | Source et portée à corroborer au prochain démarrage |
|---|---|
| FED91000 | VTVC0BAR, unité par défaut dont Ethernet, Dynabook et MSI |
| FED90000 | GFXVTBAR, fonction graphique 00:02.0, les deux PC |
| FED84000 | iTBT0, sous-arbre 00:07.0 du Dynabook |
| FED85000 | iTBT1, sous-arbre 00:07.1 du Dynabook |

**Modèle uniquement.** Le [test du chemin natif](../../../boot/preparation-a8/parcours_natif_tests.rs) atteint 4/4 avec 2 425 retraits simulés et 2/2 avec 1 337. Il vérifie l’ordre, les registres attendus, les adresses interdites, le changement de décodeur et l’arrêt après retrait douteux. Les collisions dans la dernière page du décodeur restent bloquantes même au-delà du dernier bus. Les rejeux des topologies complètes de 21 et 16 fonctions conservent leur refus d’activation lié aux alias. Ces deux types de tests ont des entrées et des objectifs différents.

| [Niveau](../../../AGENTS.md#niveaux-dadmission-des-pilotes) | État physique et portée du laboratoire |
|---|---|
| 1 Découverte | Identités et tables historiques. Confirmer la population sur le nouveau démarrage. |
| 2 Attribution CPU | Géométrie corrigée, recoupement de chaque fenêtre encore requis sur les PC. |
| 3 Lecture passive | Registres positifs simulés. Q35 passif refuse sa DRHD faute de décodeur indépendant. |
| 4 DMA | Domaines et retraits du banc actif uniquement. Alias, permissions et purge physiques non prouvés. |
| 5 IRQ | Remappage et faute injectée en laboratoire. Routage, masquage et purge physiques à établir. |
| 6 Remise exclusive | Preuves de bail et de PHY éprouvées sur modèle. Propriété et transactions héritées inconnues sur les PC. |
| 7 Activation | Limitée au banc isolé. Refus sur l’image commune. |

## Non-régressions rejouées

| Contrôle | Résultat du lot |
|---|---|
| [Q35 passif](qualification.json) | 9/9 verdicts, 1/2/4/6/8 CPU, xAPIC et x2APIC à huit CPU, identifiants discontinus à quatre et six, STANDARD et QR, allocations fragmentées et hautes. Neuf fonctions inventoriées. 780 retraits vérifiés par démarrage, 7 020 au total, zéro incertain. La sonde indépendante des pages CPU porte sur STANDARD instrumenté. |
| [R02 et HHDM](comparaison.json) | Le témoin fragmenté reproduit Occupied. Le témoin haut [reproduit Missing](hhdm-ancienne.png) à `ffff800100000000`. Après scission EFI, l’ancien chargeur copie 180 des 181 entrées et perd le début de RAM à 4 Gio. Les deux variantes corrigées copient 181/181. Traduction vérifiée à la frontière et succès des deux entrées sur l’image livrée. |
| Console et [traces](traces.zip) | [STANDARD](standard.png) et [QR](qr.png). Zéro pixel divergent sur les neuf écrans finaux 2048 × 2048. Spleen et pagination sur hôte, neuf tailles dont 1920 × 1080, deux ordres de couleur. Trois reconstructions optiques complètes de 13 pages et 6 166 octets chacune, empreintes distinctes selon la carte. |
| Supports passifs | Compteurs inchangés entre les deux bornes des essais, zéro octet écrit, témoins SATA et NVMe intacts, USB complet comparé. Le firmware avait déjà lu 4 608 octets SATA avant la première borne STANDARD. Les deux captures Ethernet restent vides. Aucune extrapolation aux PC. |
| ArmVirt et hôtes | GICv2 1/2/4/8 CPU, quatre rendez-vous complets. Tests EFI, MMIO, PCIe, acteurs hôtes et protocoles sur Darwin ARM64 puis x86_64 sous Rosetta. 48 sélecteurs ABI inchangés. Aucun nouveau contrat public. |
| Variables et verrou | Campagnes en série sous verrou partagé. Une copie inactive par campagne et profil. Contrôles de PK, KEK, db, dbx à chaque passage, originaux vérifiés, copies retirées, y compris les essais préliminaires. Aucun essai Secure Boot actif ni modification OEM. |

## Ethernet PCI sur banc isolé

Le noyau 82574L du laboratoire sépare les fins TX et RX. Une perte après émission laisse la réception offerte au périphérique. Le chemin du pilote Ring 3 ne rend son crédit qu’après achèvement et interruption correspondante. Le service traite indépendamment les deux canaux applicatifs, les arrivées et les temporisations. L’ordre des segments dépend des applications et de l’horloge du pair. Les adresses, le pair et les quotas restent ceux du laboratoire. Aucun raccordement extérieur.

- [Deux captures et journaux](ethernet.zip). Sur la même incarnation, 930 trames en 142,270 s du premier au dernier événement du pair. 611 émissions invitées, 319 retours. Le destinataire reçoit 608 émissions. La liaison supprime les émissions 7, 8 et 25 avant traitement, deux renouvellements puis les premières données TCP IPv4. La relecture compare l’ordre et les octets dans chaque sens. Elle rejette les 319 altérations individuelles des réponses et une substitution commune aux témoins.
- DHCPv4 et DHCPv6 réussissent T1, perdent le renouvellement suivant puis aboutissent à T2 environ 8 s après ce premier renouvellement réussi. Diffusion DHCPREQUEST avec ciaddr en IPv4, Rebind sans identifiant serveur en IPv6. Seul le serveur délégué peut répondre. Une erreur IPC ne vaut pas silence du lien. Les délais portent sur l’émission. Après expiration, la résolution est refusée.
- Deux applications Ring 3, client IPv4 et serveur IPv6. IPv6 progresse pendant la perte IPv4. Retransmission après 2,439 s. Le même écouteur accepte un second client après 124,031 s, avec sonde précoce et attentes expirées entre les deux. Trois connexions de 96 tours de 48 octets, soit 13 824 octets utiles par sens. La seconde demande de socket au-delà du quota est refusée. Fermetures ordonnées, processus terminés. Un enfant à la fois par écouteur dans ce profil. Le pair de test connaît les messages attendus. Aucune qualification de charge générale, de bascule vers un serveur inconnu ou de service de production permanent.
- Douze profils Q35 actifs ou négatifs. Sur le parcours long, 1 148 remappages MSI observés, huit pages rendues au CPU, FSTS final nul. Rejeu ICMP, UDP, MSI-X, coexistence et perte d’un domaine. Le stockage témoin délégué en lecture continue à progresser. Faute DMA, IRQ étrangère et perte du pilote entraînent le refus de réemploi. Refus AHCI, NVMe et xHCI sans remise. Le pilote, le service et les applications restent distincts.
- [Producteurs ALX B0 et Intel TGP](acteurs.json). Sur hôte, retirer chaque preuve et changer le bail ou le PHY au dernier contrôle provoque un refus. La sonde Ring 3 réutilise son noyau historique et les pilotes du candidat, six parcours de 288 trames sur modèle, huit fautes avec révocation. Aucun de ces essais ne mesure un contrôleur physique ALX ou TGP.

Le [contrôle final](oracles.txt) passe 16 tests Python. Les deux tests ajoutés après les 14 du banc refusent notamment une géométrie effacée dans un seul parcours et le remplacement de la capture du destinataire par les émissions avant perte. La relecture historique à 178 trames reste valide pour son propre profil et échoue bien avec l’exigence actuelle.

[Écarts préliminaires](preliminaires.json). Une fixture à registre vide et une réponse DHCP au mauvais routeur ont été corrigées côté test. La première tentative réseau a demandé 60 000 ticks au-delà de la borne IPC de 15 000. Le premier client est sorti avec le code 3, puis la sonde a expiré. Les attentes sont maintenant bornées et répétées, le port est fermé avant l’attente d’expiration et l’observateur détecte une sortie en erreur. L’essai suivant manquait de capture après perte. Seule la campagne finale avec les deux captures fonde les mesures ci-dessus.

## Critères des prochains essais physiques passifs

Après autorisation, vérifier le SHA-256 source et l’identité du support dédié. Utiliser exactement la même image et les deux entrées sur chaque PC. Photographier la synthèse, noter entrée, pont, géométrie, première exclusion et plage, dernière fonction si disponible, verdict de chaque DRHD, compte des retraits et verdict terminal. Conserver les QR utiles si un refus subsiste. Consigner les contrôles omis, la relecture éventuelle et le retour Windows. Aucun démarrage matériel effectué pour ce lot.

Attendre 89 bus sur 256 si la MCFG Dynabook est inchangée, 256 sur 256 sur le MSI dans la même hypothèse. Exiger un passage sans R02, zéro retrait incertain, zéro pilote actif, terminal passif et explication individuelle de chaque refus. La disparition du message initial ne suffit pas à qualifier VT-d. Une discordance, une lecture hors périmètre ou une absence de verdict impose l’arrêt de la qualification concernée. La validation physique MSI, l’accès réel aux registres et les niveaux 4 à 7 restent ouverts.
