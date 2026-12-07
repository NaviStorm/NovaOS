# Attribution PCIe et collecte indépendante

[Rapport](README.md) · [English](attribution.en.md) · [Références et masques](references.md) · [Population et relevés bruts](population.md) · [Différentiel](hotes-bar.json)

## Pourquoi le Dynabook s'arrêtait plus tôt

Le rejeu [des trois lecteurs](../../../boot/preparation-a8/comparer_dpc.py) compile le même petit appelant sur Darwin ARM64 et x86_64. Les valeurs photographiées sont conservées dans [fab25cc7.txt](../../../boot/preparation-a8/rejeu_bar/fab25cc7.txt). L'inventaire antérieur recoupe 0000:00:07.0 avec 8086:9a23, classe 060400, révision 01. La décision revérifie l'identité en direct. Le lien entrant, le mot PCI Express Flags 0042, les autres valeurs de la page de test et le corps du VC sont simulés.

| Lecteur | Lectures de +a04 | 9a23, +a00 = 0001001d, +a04 = 00000020 | VC du NVMe testé séparément |
|---|---:|---|---|
| main 7d7e9ea8 | 0 | réserve seulement trois mots DPC et passe | type inconnu |
| candidat 61d670d5 | 1 | refus de taille RP nulle | géométrie simulée acceptée |
| présent lot | 4 | suffixe opaque exclu sous les conditions ci-dessous | géométrie simulée acceptée |

Le changement de parcours est introduit par `db71f4fa` dans la prise en charge des voisins de VC. Le parcours de bus rencontre le port avant le NVMe 58:00.0. La vérification de longueur supplémentaire bloque donc avant l'ancien obstacle. Les photos seules ne donnent pas le corps du VC ni son successeur réel à +260. Il reste à les vérifier. Le différentiel ne suppose aucun changement du BIOS.

## Preuve limitée pour DPC

Dans [extensions.rs](../../../boot/preparation-a8/extensions.rs), la version 1 décrit de la configuration PCIe dans une fonction de 4 Kio. Le mot photographié comprend la capacité et le contrôle. Le bit 5 annonce les extensions RP. Les bits 11 à 8 valent zéro. Le bit 13 est réservé sans support FLIT et doit rester nul dans notre lecteur. Avec support (bit 15 des capacités PCI Express), il devient le bit 4 de la taille. L'état instantané du lien ne décide pas ce décodage. La géométrie des journaux RP FLIT reste refusée. Sans extension, une taille non nulle est refusée. En forme RP ordinaire sans FLIT, le lecteur réserve jusqu'à +20h puis 4 × N octets pour 4 à 9 mots.

Linux documente précisément des ports touchés, dont 9a23, et emploie quatre mots pour le diagnostic. Cette convention n'établit pas la taille physique. NovaOS conserve l'annonce nulle. La seule poursuite dérogatoire de géométrie exige simultanément le port racine PCIe v2 non FLIT, en-tête de pont, identité et classe ci-dessus, DPC v1 unique à +a00, mot brut 00000020 stable et lien terminal. L'adresse est relative à la fonction. Aucun modèle d'ordinateur ou BDF ne confère ce droit.

1. Le plus grand journal non FLIT tient dans la page. La totalité de [a00,1000[ est néanmoins indisponible, y compris les trous. Le même bitmap contrôle corps, successeurs, retours et tables différées de toute la chaîne. Une table antérieure pointant dans le suffixe, un cycle ou un recouvrement invalide la vue. Le filtre de lecture interdit aussi +a08 et la suite sur cette identité, même si un faux lien arrive avant DPC.
2. La structure normalisée après le contrôle contient le statut, la source et des informations de confinement et de journalisation d'erreurs. Les adresses éventuellement capturées décrivent des transactions passées. Aucun calcul de fenêtre BAR, de routage CPU, de domaine ou d'adresse DRHD ne consomme ces champs. La taille réelle n'entre dans aucun calcul d'attribution. Aucune inférence sur la santé du port, un événement DPC, sa récupération, l'autorité DMA ou l'activation du lien.
3. Chaque passe compare à nouveau le port et les deux mots. L'inventaire répète la chaîne et compare les vues entre passages avant les autres apertures. Aucun accès au statut, journal, acquittement ou écriture de configuration. Toute autre taille incohérente, identité divergente, troncature, lecture instable ou perte de titre conserve le veto. Ce raisonnement est limité à la structure DPC normalisée. Il ne s'étend jamais à un corps constructeur.

## MSI et VSEC

La fonction 01:00.0 est recoupée avec 10de:139b A2. Les deux en-têtes +600 = 9001000b et +604 = 02410001 indiquent ID 1, rév. 1, 36 octets, fin exclue +624 et lien +900. Le lecteur borne l'enveloppe et relit ses deux mots. Les [masques GM107](references.md) concernent la sauvegarde du pilote et un miroir de la configuration dans BAR0. Ils ne décrivent pas les effets de lecture à froid ni les décodages. Le nouveau motif explicite est `VSEC NVIDIA | effets et ressources GM107 non prouves`. Aucun accès au corps, à +900 par ce lien, aux pointeurs privés ou au miroir. La sonde EFI auxiliaire s'arrête également devant les liens non terminaux DPC/VSEC/DVSEC insuffisamment prouvés.

Pour lever le veto il manque une définition applicable au GM107 A2 de chaque mot et trou, des effets de lecture sans propriété du GPU et des éventuels champs d'activation, bases, tailles, traductions, alias ou exclusions. Une preuve documentée que le corps ne participe à aucun décodage pertinent permettrait aussi de le garder opaque si toutes ses bornes et celles de la chaîne étaient indépendamment prouvées. Un démarrage supplémentaire ne peut pas fournir à lui seul ce contrat.

## Portée des refus et contenu du QR

Le [lecteur](../../../boot/preparation-a8/ressources_natives.rs) distingue une vue complète, une fonction écartée et un arrêt de parcours. Le [chemin noyau](../../../kernel/src/memory/mmio_passif.rs) contrôle la population attendue, la route, les exclusions et le mapping temporaire RO/NX/UC. Chaque page est retirée avant la suivante. Un refus local garde le premier veto de l'inventaire. Avant de continuer, le lecteur exige une identité et une route conventionnelles stables, le titre des BAR et fenêtres corroboré deux fois et la preuve du retrait. Il réserve la fenêtre d'un pont refusé contre les chevauchements, sans descendre derrière lui. Il vérifie la racine et les ascendants déjà établis avant un autre bus. Une fonction sœur ne peut déduire MFVC d'une fonction zéro refusée. Perdre la racine, un titre nécessaire, une route, la mémoire de suivi ou une preuve de retrait arrête le parcours dépendant. Une réussite ultérieure ne rétablit jamais l'admission. Les DRHD, les pilotes et le réseau ne reçoivent aucun droit de cette collecte.

Le [producteur](../../../boot/preparation-a8/annexe_optique.rs) complète en RAM le flux NVP1 existant. L'option QR garde NVPCID01, le découpage de 480 octets et le contrôle SHA-256. La longueur globale est publiée après succès. L'ancien préfixe se restitue en rétablissant sa longueur. Le [décodeur](../../../boot/collecte-pci/relire.py) lit aussi les anciens relevés. L'annexe est descriptive et locale au démarrage. Le SHA détecte une erreur de transport, sans attester l'origine.

* TLV 12 révision 1. Frontière EFI, comptes, retraits, doute, veto et motif d'arrêt éventuel.
* TLV 13 par fonction attendue. BDF, identité et classe EFI, résultat local, motif et couples déplacement/valeur effectivement lus. Aucun balayage de trous. Les valeurs distinctes d'un même mot sont conservées dans la passe. Le statut « sans observation » n'autorise aucune interprétation des valeurs absentes. Une source globale interrompue peut ne fournir que l'arrêt et la dernière position visée.
* TLV 14 par déclaration DRHD disponible. Segment, base, motif ou cinq registres passifs. L'absence de déclaration exploitable ne prouve pas l'absence d'unité.
* Les contrôles de taille, ordre, unicité des fonctions et cohérence du veto restent obligatoires. Si le budget optique existant de 1 Mio + 16 octets ou une allocation empêche l'annexe complète, la console signale le repli sur EFI seul. Si la remise elle-même manque, ne conclure à aucune couverture. Aucun transfert USB supplémentaire.

## Contre-épreuves

Les [tests de chaînes](../../../boot/preparation-a8/rejeu_bar/confinement_dpc.rs) croisent 128 combinaisons de support FLIT, extension RP et taille, et vérifient les accès interdits par instrumentation. Les [populations](../../../boot/preparation-a8/rejeu_bar/populations.rs) incluent un témoin historique entièrement complété où six lectures simulées réussissent. Ce témoin omet le nouvel obstacle NVIDIA. Avec les deux mots réels superposés sur chaque modèle, MSI observe les 16 fonctions dont ALX et refuse les deux DRHD. Dynabook observe les 21 et lit quatre réponses injectées, FED91000 en premier, sous les hypothèses de port et VC simulées. Un autre cas injecte deux refus indépendants sur 21 fonctions. Un pont écarté bloque le NVMe dépendant et préserve l'autre bus. Sur MSI une perte de titre arrête le parcours avant ALX. Aucune de ces variantes ne mesure un accès physique.
