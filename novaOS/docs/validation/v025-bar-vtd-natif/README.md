# NovaOS v0.25.0 · Attribution native des BAR et lecture passive VT-d

[English](README.en.md) · [37 fonctions et provenance](population.md) · [Reproduction](reproduire.md) · [Empreintes](SHA256SUMS)

**Décision proposée à la MOE le 4 décembre 2026.** Retenir le candidat pour validation passive. Garder la branche ouverte. Les registres positifs des six unités proviennent de simulations. Aucun des deux ordinateurs n’a encore validé ce binaire. Le réseau actif du nouveau code reste à qualifier en laboratoire. A8 réseau physique fermé.

| Livraison | Valeur |
|---|---|
| Base et sources du candidat | `274f685d355df05b049acda218f7fb688557c4cf` → `a4a9094a6086d0369de7c32775207c762195e954` |
| Branche unique | `codex/v025-ethernet-physique-integre`, sans intégration dans `main` (`590cf1f995b1af25fe8664a7c5055890a8f94371`) |
| Image x86_64 privée, relativement au parent du dépôt | `OS-archives/v025-bar-vtd-natif/novaos-passif.img` |
| Taille, SHA-256 intégral | 4 005 560 320 octets, `dce5dc0ee6d942842de2b1609fdb1db7822fd22ac038eff879d1191deba56c17` |
| Identité | Deux constructions comparées octet par octet, quatre fichiers amorçables identiques, nouvelle comparaison du contenu amorçable avec les sources finales, SHA-256 relu dans l’archive. [Manifeste](qualification.json) |

### Ce que les deux démarrages prouvent

Le [registre permanent](../qualifications-demarrage.md) consigne STANDARD et QR sur le Dynabook avec l’ancienne image `3a2e7e5e…`. Les 21 fonctions sont celles de la remise EFI. L’énumération native s’est interrompue. Les 17 retraits vérifiés, le refus de quatre DRHD et l’absence de R02 sont compatibles entre eux. Le MSI reste indisponible. La dérogation couvre la poursuite du travail. Toute fusion attend les deux validations matérielles et la décision MOE.

### Origine du refus

Sur la base, une seule instruction émet [`type BAR ambigu`](https://github.com/NaviStorm/NovaOS/blob/274f685d355df05b049acda218f7fb688557c4cf/novaOS/boot/preparation-a8/ressources_natives.rs#L339-L348). Le libellé commun remonte à `c2516cc627ba27321fd425f25b2cfc1d3397be32`. Trois conditions y conduisaient pour un mot mémoire non nul.

| Condition | Témoin synthétique | Refus actuel si la fonction existe |
|---|---|---|
| Type réservé, bits 2..1 à 11 | +10 = 00000006 | Type mémoire réservé |
| Paire 64 bits sans place pour le mot haut | +24 = 00000004 sur type 0, même règle à +14 sur pont | Mot haut hors en-tête |
| Ancien codage sous 1 Mio avec base hors domaine | +18 = 00100002 | Plage incompatible |

Le [parcours du parent](https://github.com/NaviStorm/NovaOS/blob/274f685d355df05b049acda218f7fb688557c4cf/novaOS/kernel/src/memory/mmio_passif.rs#L425-L460) passe par `recenser → explorer_plan → explorer → decouvrir → page_chipset → observer_liens → lire_une`. La première ou la seconde lecture peut échouer. La fermeture enregistre la position même si le décodage échoue, puis propage l’erreur avant tout passage à la page suivante. Le premier contexte de refus reste affiché. **Pour ce message précis, 0000:00:00.1 désigne donc la page décodée lors de l’échec.** Pour une incohérence globale constatée après parcours, la dernière page ne localise pas nécessairement la cause.

Le lecteur avait franchi les contrôles d’identité apparente et d’en-tête. Rien ne prouve qu’une fonction matérielle existe à cette adresse. La valeur lue, son index, la répétition concernée et la raison de la réponse du silicium sont inconnus. Aucun alias particulier n’est démontré. Dans les anciens QR des deux machines, +0C de 00:00.0 vaut zéro, les six mots BAR sont nuls et les inventaires ne signalent aucun voisin du même emplacement.

Le défaut logiciel établi est le parcours systématique des 256 fonctions possibles par bus, avant recoupement d’identité. Le [comparatif exécutable](../../../boot/preparation-a8/comparer_bar.py) compile le parent et le candidat avec les mêmes entrées. Sur les trois stimuli, le parent lit .1 et refuse, quel que soit le bit multifonction. Le candidat évite .1 sur une fonction zéro simple et refuse précisément les trois encodages si elle annonce plusieurs fonctions. Cela démontre le mécanisme et sa correction sous cette condition. La cause électrique et le mot historique restent inconnus.

### Contrat du lecteur

* En adressage conventionnel, vérifier identité, classe, format et stabilité. Si la fonction zéro stable est simple, refuser un voisin annoncé par EFI et omettre ses autres fonctions. Conserver les trous et les fonctions hautes si zéro manque ou si plusieurs fonctions sont possibles. Refuser un routage ARI actif non qualifié. Le rapprochement final exige la population attendue.
* Le type 0 offre au plus six mots BAR, le type 1 deux. Les numéros de bus et fenêtres de pont ont leur propre décodage. CardBus et formats inconnus sont refusés. Les liens PCIe peuvent descendre. Cycles et recouvrements restent interdits.
* Zéro seul n’établit ni implémentation ni taille. Aucun titre n’en découle. Une borne EFI restante ou un BAR mémoire typé sans base bloque. Les ports restent distincts du MMIO. Un décodage désactivé ne libère aucune plage par hypothèse. ROM active refusée. Aucune écriture de dimensionnement.
* Conserver le mot bas comme identité d’une paire 64 bits. Vérifier type, largeur, taille, alignement, traduction bus/CPU, propriétaire et chevauchements. Une fenêtre ou une ressource fixe protège une exclusion sans donner de droit général. Le rapprochement utilise le déplacement normalisé. L’indice d’interrogation EFI des archives et le numéro du DWORD peuvent diverger après une paire.
* ReBAR v1 est lu sans redimensionnement. Vérifier nombre, bornes, index unique pointant sur un mot bas mémoire, taille sélectionnée annoncée et égalité avec la taille EFI. Les tailles étendues hors des 28 bits de la première carte restent refusées. Leur traitement exige un décodeur documenté et des témoins. Aucune réduction silencieuse.
* Le premier échec d’inventaire reste bloquant pour ce démarrage. Le rapport garde segment, BDF, dernier ID ou lien, et, pour le registre localisé, index ou fenêtre, déplacement, ID, en-tête, commande, mots bruts disponibles, titre EFI ou contrôle ReBAR et règle de refus. Le contexte est copié pendant la lecture. Une donnée indisponible reste absente. [Lecteur](../../../boot/preparation-a8/ressources_natives.rs) · [tests](../../../boot/preparation-a8/rejeu_bar/refus.rs) · [sortie](../../../kernel/src/admission_a8.rs).

Références de lecture du format et des interfaces, [UEFI 2.10, chap. 14](https://uefi.org/sites/default/files/resources/UEFI_Spec_2_10_Aug29.pdf#page=698), [EDK II PciIoGetBarAttributes](https://github.com/tianocore/edk2/blob/master/MdeModulePkg/Bus/Pci/PciBusDxe/PciIo.c) et [PCI-SIG, extension des tailles](https://pcisig.com/PCIExpress/ECN/Base/ExpandedResizableBARs). Le témoin Linux local 7.4.0-rc2, `drivers/pci/probe.c` lignes 2828–2836 et 2875–2908, distingue ARI et fonction simple. Consultation en lecture seule, sans reprise de code GPL.

### Du recensement aux DRHD

Les [projections MSI](../../../boot/preparation-a8/rejeu_bar/msi.pci) et [Dynabook](../../../boot/preparation-a8/rejeu_bar/dynabook.pci) conservent les faits disponibles. Les archives privées restent séparées. Le [projecteur](../../../boot/preparation-a8/projeter_pci.py) contrôle les sommes des membres utilisés, les tables DMAR/MCFG et la reconstruction du préfixe QR. Les 30 et 25 ressources Windows, ports compris, servent au recoupement. Un exemple empêche de les transformer en titres EFI. Le lecteur de cartes Dynabook est à 843FF000 sous Windows et à 84300000 dans le QR.

| Origine ou résultat | MSI | Dynabook |
|---|---:|---:|
| Identités et classes recensées | 16 | 21 |
| Anciens QR, en-têtes complets de 64 octets | 10 | 16 |
| En-tête partiel | 00:1c.3, 4 mots | 00:1f.0, 5 mots |
| Descriptions mémoire EFI exploitables | 12 | 14 |
| Exclusions PCI dans la simulation | 22 | 28 |
| Retraits RO/NX/UC simulés sur le parcours positif | 5 951 | 12 643 |
| DRHD lues en simulation | 2/2 | 4/4 |

Le [rejeu complet des populations](../../../boot/preparation-a8/rejeu_bar/populations.rs) appelle le lecteur du noyau sur des pages en mémoire. Il interdit d’écraser un mot QR. Il complète explicitement ou par zéro les champs inconnus, construit des capacités, des fenêtres, des titres normalisés, une carte EFI/PI partielle de test, des limites DRAM, des décodeurs et des registres fictifs. La commande 0402 et BAR0 FE010000 du SPI reprennent une observation antérieure. Aucun rejeu ne restitue les 92 descripteurs EFI, les 42 exclusions PI et l’enveloppe encore inconnue du démarrage Dynabook. Le MSI avait 23 exclusions sur une collecte antérieure. Le titulaire manquant reste inconnu. Le même total 28 sur Dynabook ne démontre aucune identité des plages.

Le noyau choisit d’abord l’affectation Ethernet, puis les autres unités, toutes conservées pour les collisions. Après rapprochement des titres et contrôle ECAM, MCHBAR et des décodeurs stables, les deux profils simulés atteignent FED91000 (VTVC0) puis FED90000 (graphique). Le Dynabook atteint aussi FED84000 et FED85000 (iTBT). Chaque lecture vérifie la concordance individuelle, les exclusions, la stabilité et le retrait. Les valeurs de test en hexadécimal sont VER 10, CAP 1234, ECAP A, GSTS et FSTS nuls. Les états de racine, file et remappage d’interruptions restent bornés aux registres applicables. Aucun pointeur hérité suivi. Aucun changement VT-d, prêt DMA, transfert xHCI, accès SPI ou export NOVALOGS.

Les essais interdisent la page SPI et les 167 Mio `[C5900000, D0000000[` extérieurs aux 89 bus MCFG. Ils altèrent chaque titre non racine à tour de rôle. Restaurer sa valeur en cours de démarrage ne lève jamais le premier refus. Les contrôles antérieurs sur pièces fragmentées, ponts, capacités non monotones, collisions et retraits incertains ont été rejoués. Ces accès positifs restent conditionnés par les valeurs injectées.

### Qualification du candidat

| Essai exécuté | Résultat |
|---|---|
| Q35, STANDARD et QR | 9/9 verdicts passifs. STANDARD 4, 1, 6 et 8 CPU, QR 2, plus les deux entrées en mémoire fragmentée et haute. xAPIC, x2APIC à huit CPU, identifiants discontinus 0/2/4/6 et 0/1/2/4/5/6 |
| Inventaire Q35 | 9 fonctions, six emplacements simples. 738 retraits vérifiés par démarrage contre 780 auparavant, soit 42 lectures de fonctions voisines évitées. Zéro retrait incertain. Refus attendu faute de décodeur VT-d indépendant |
| Supports et réseau | Compteurs bloc USB/SATA/NVMe stables sur l’intervalle instrumenté, témoins contrôlés, deux captures Ethernet vides par cas, zéro pilote actif. Aucune extrapolation au firmware réel |
| Console et QR | Pixels Spleen comparés, aucune divergence. Trois reconstructions de 13 pages et 6 166 octets chacune. [STANDARD](standard.png) · [QR](qr.png) · [mémoire haute](qr_haut.png) |
| R02 | Témoin Occupied reproduit. [Missing](hhdm-ancienne.png) à FFFF800100000000 avec 180 entrées copiées sur 181 après nouvelle allocation. Chargeur corrigé et variante compacte copient 181/181 et couvrent 4 Gio. [Contre-épreuve](comparaison.json) |
| ArmVirt/GICv2 | 1/2/4/8 CPU, quatre rendez-vous complets. Non-régression du noyau ARM, aucune attribution Intel sur ARM |
| Hôtes Darwin ARM64 natif et x86_64 Rosetta | Suites mémoire, remise, registres, parcours, EFI, console et réseau. Contrôle des 48 sélecteurs. [Journaux et captures](traces.zip) · [résultats](hotes-bar.json) |
| Acteurs Ring 3 Q35 sans carte | [Six succès et huit refus](acteurs.json) sur modèle CPU, restitution et invalidation des dérivés |

Verrou partagé, une copie inactive par campagne et profil, comparaison de PK, KEK, db et dbx autour des démarrages, retrait des copies et contrôle des originaux. Un premier lancement du modèle CPU a été arrêté par le confinement local qui empêchait le contrôle de charge via `ps`, avant ouverture du magasin. Le modèle sans carte a ensuite terminé sous le verrou normal. Le confinement supplémentaire du banc actif intervient désormais après ce contrôle. Son prévol indépendant refuse les sockets IP et accepte le canal Unix.

### Port Ethernet expérimental

Le 82574L de laboratoire utilise le service et les codecs existants. Un écouteur distribue les connexions par tuple délégué, avec flux, échéances, silence de 120 s et handles séparés. Quota d’essai de deux enfants pour trois tuples, sans modification d’ABI. Le troisième SYN est refusé à saturation puis admis après libération. Les charges IPv6 du pair varient sans recompilation. Deux identités DHCP partagent la même MAC du banc. Le changement exige T2, la correspondance source/identifiant et le maintien de l’adresse et du préfixe. Les annonces valides bornent une adresse SLAAC et une route via la passerelle, avec sonde, seconde annonce, échange vers une adresse hors préfixe et retrait. Un seul pair joue ces rôles. Aucune authentification du routeur, découverte générale ou preuve DAD sur un LAN. Références [DHCPv4](https://www.rfc-editor.org/rfc/rfc2131.html), [DHCPv6](https://www.rfc-editor.org/rfc/rfc9915.html), [ND](https://www.rfc-editor.org/rfc/rfc4861.html), [SLAAC](https://www.rfc-editor.org/rfc/rfc4862.html).

Le [producteur](../../../user/ethernet-pci/producteur.rs) rapproche deux paires de repos et une route MSI contrôlée sur le même bail ALX B0 ou Intel TGP. Les ruptures de preuve, changements d’identités ou lectures discordantes refusent la remise. Une garde exclusive indépendante reste indispensable contre un retour à la valeur initiale entre lectures. Sources simulées seulement. Aucun producteur physique de confiance qualifié.

* **Nouveau sur hôte.** Trois graines par ISA, mêmes empreintes. Pour chaque graine, 723 trames sorties et 628 entrées représentées en mémoire, deux silences DHCP et deux pertes TCP simulées, 96 tours IPv4 et 504 IPv6 sur quatre connexions successives ou concurrentes, progression pendant les pertes, reprise et expiration. Horloge RA/TCP simulée de 159 650 ms. Un SYN-ACK répété avant départ de son ACK révélait une erreur du pair. Seule la répétition exacte avec réponse encore en file est comptée sans rejouer le contenu. Le [test permanent](../../../tests/vtd_natif/modele_flux.py) utilise des tubes et des horloges séparées. Il n’exerce ni temps mural, ni matériel, ni échanges IPC invités complets.
* **Historique relu.** Les [930 trames](../v025-geometrie-ecam/ethernet.zip) restent intactes. Les deux captures, trois pertes sur la liaison, reprise à 2 439 ms, silence de 124 031 ms, durée de 142 270 ms, domaines DMA, IRQ, révocation et quarantaine ont été revérifiés sur ces preuves. La nouvelle garde accepte les 930 trames dans leur sens et les refuse en sens inverse sur les deux ISA.
* **Manquant.** Le noyau du banc actif compile. La revue automatique a refusé deux fois le lancement Ethernet émulé, y compris la variante confinée, en considérant le mandat passif insuffisant pour ce lancement. Elle exige une confirmation explicite après refus. Aucune nouvelle capture active. La stabilité en temps réel, le chemin SDK/IPC invité prolongé, la régression des pertes et le confinement DMA/IRQ actif du nouveau code restent ouverts. `--exiger-reseau` échoue bien sur ce dossier. La suite historique reste obligatoire lors du prochain essai autorisé.

### Validation physique restante

Après accord pour un essai passif, contrôler le SHA-256 source, identifier la clé et photographier STANDARD et QR sur chaque machine. Noter l’entrée, le premier obstacle, le BDF, le déplacement et les mots bruts, les titres, la géométrie, les DRHD, les retraits et le verdict. Consigner les vérifications omises, dont relecture du support et retour Windows. Aucun nouvel essai physique effectué ici.

Si 00:00.0 reste simple et sans voisin EFI, .1 doit être omise. Un nouveau refus sur une fonction annoncée doit fournir sa règle. Vérifier en priorité les dernières fonctions non couvertes par QR, les fenêtres des ponts, la ressource SPI exclue, la concordance PI/EFI et les limites DRAM. Ensuite contrôler les décodeurs actifs et chaque état VT-d, indépendamment. Exiger zéro pilote, zéro retrait incertain et un arrêt passif sur les deux entrées. Une photographie de refus localisé est utile. L’admission d’une DRHD exige sa preuve complète et la lecture stable de ses registres. Aucun verdict passif n’autorise le réseau.
