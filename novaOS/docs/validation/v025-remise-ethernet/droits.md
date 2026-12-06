# Propriété des deux contrôleurs et limites du courtier

Analyse antérieure au retour physique. Les [relevés réels de type 17](physique.md) et la [stratégie de remise](strategie.md) complètent les simulations ci-dessous.

[English](rights.md) · [Relecture chiffrée](relecture.json) · [Six unités, CAP et ECAP](../v025-prise-ethernet/unites.json) · [Références](references.md)

## Ce que les mesures établissent

Les deux clichés binaires R05 sont historiques. Le [lecteur](../../../tests/ethernet_pci/rejouer_remise.py) reconstitue les deux variantes de chaque rapport, compare les octets et les deux SHA-256 attendus et rapproche les six jeux de registres. Les ajouts de type 17 du contrôle hors ligne sont synthétiques. Seul un nouveau démarrage pourra renseigner ces champs. Deux machines distinctes portent une unité à la même adresse FED91000. Aucune de leurs décisions de propriété ne se transfère à l'autre.

| Preuve R05 | Dynabook TECRA A50-J | MSI GE62 6QC |
|---|---|---|
| Ethernet | 00:1f.6, 8086:15fc rev 20, TGP | 03:00.0, 1969:e0a1 rev 10, ALX B0 |
| COMMAND hérité | 0006, BME ouvert | 0007, BME et E/S ouverts |
| Fonctions déclarées sur FED91000 | 18 dont le stockage 58:00.0 | 15 dont le stockage 00:17.0 |
| Fonctions avec BME positionné dans cet ensemble | 10 | 9 |
| GSTS Ethernet | 40000000 | 00000000 |
| Droit de programmer la racine ou d'attribuer DMA et IRQ | Aucun | Aucun |

BME signale une permission héritée. Il ne mesure aucun transfert. Le nombre de fonctions déclarées ne borne ni les alias ni les voisins pair à pair. FSTS nul ne prouve aucun drainage.

## Dynabook

Les quatre unités ont RTPS à un et TES à zéro dans les échantillons. Le matériel a chargé une racine. L'arrêt de la traduction ne donne ni son propriétaire, ni la disposition de ses tables, ni la permission de remplacer RTADDR. FED90000 (VER 40) reste hors du profil actif legacy. Une observation de FED91000 (VER 10) ne justifie aucune écriture sur les trois autres unités.

Deux possibilités sûres existent en principe. Un propriétaire identifié peut rester seul écrivain et fournir un domaine prouvé, ou il peut remettre toute la portée à la plateforme dans un état froid démontré. NovaOS n'a aucun protocole d'import chaud avec ce propriétaire. Une lecture seule, ExitBootServices, une temporisation, la seule extinction de TE ou un document de la campagne précédente ne peuvent constituer ce transfert.

Pour une remise froide il faut un producteur de plateforme identifié **avant** perte du propriétaire. Exiger une continuité vérifiable sur le même démarrage, liée à l'unité, au titulaire et à l'époque. Geler soumissions, délégations, reprogrammation et topologie. Rapprocher tous les SID, alias, exceptions firmware, RMRR, contextes, invalidations en vol, sources IOAPIC, MSI/MSI-X et destinations. Conserver les droits nécessaires aux autres consommateurs sous la même autorité ou refuser si leur continuité est impossible. Le propriétaire doit fermer et drainer les sources qu'il peut légalement remettre, rendre les files, traiter les écritures postées et interruptions en vol et démontrer l'absence de réarmement SMM/gestion. Ne jamais forcer un retour à froid pour satisfaire le test.

La [garde](../../../boot/diagnostic-5u/garde.rs) des nouvelles unités contrôle deux passages inversés, encadrés par GSTS/FSTS. Elle exige le profil attendu, les capacités QI et IR avant leurs registres, l'absence d'état de mémoire protégée incompatible si applicable et des mots nuls pour racine, tête, queue, adresse de file et IRTA. Elle s'applique à la prise initiale et de nouveau avant la publication de la racine dans le chemin actif existant. Une unité déjà sous contrôle NovaOS suit le contrôle de ses propres tables. Le diagnostic ne suit aucun pointeur hérité. Si RTPS persiste ou si un consommateur reste inconnu, la voie froide est fermée. La coopération du propriétaire, ou une autre remise démontrée de la plateforme, est alors indispensable.

Pour TGP, PMCSR D0, FWSM, MANC, STATUS, IMS, RCTL, TCTL, EXTCNF_CTRL et FFLT_DBG peuvent révéler un obstacle. Le bit SWFLAG ne prouve ni l'absence d'AMT/ME, ni la propriété durable du PHY. Il manque un propriétaire capable d'exclure les accès concurrents MAC, MDIO, PHY, les reprises de gestion et le réveil, ainsi qu'un contrôle autorisé de l'identité PHY, des anneaux, transactions pendantes et errata de cette révision. Aucun reset, accès NVM, commande MDIO ou acquittement destructif pour deviner ces états. Un échantillon sans indicateur de gestion reste insuffisant.

## MSI

Le registre de bus de 00:1c.3 (A113) place le bus 03 en aval. La lecture spécifique du pont Intel sépare CAP à +4 et CTL à +8. Les mots à 144h et 148h donnent 000F et 0000. Aucun de ces contrôles n'est actif. Même le contre-exemple CTL 000F laisse absent le bit 0010 de renvoi amont demandé par le profil de coupure 001D. Ce masque est une exigence de ce profil. Il ne démontre aucune impossibilité universelle du silicium.

La [fermeture transitive](../../../boot/preparation-a8/perimetre.rs) conserve les frères, les chemins de pont et les alias connus. Une coupure exige aussi des pièces indépendantes sur les alias exhaustifs, la traduction, la stabilité des routes et l'absence de contournement en racine. Un alias recolle deux sous-ensembles. Le Live ne fournit aucune de ces séparations. Le groupe prudent porte sur les fonctions visibles et peut dépasser la portée DMAR. Les dépendances inconnues restent bloquantes.

La VSEC GM107 de 01:00.0 demeure opaque. La lecture CPU isolée de deux DRHD n'autorise aucune activité du GPU. Un DID distinct ne filtre pas un transfert direct en amont de l'IOMMU. Avec les preuves actuelles, impossible d'isoler la carte seule. Il faudrait soit un chemin de confinement indépendant, documenté et relu sur cette topologie, soit une maîtrise exclusive du groupe inséparable incluant GPU, stockage, USB, routes, alias, fenêtres et moteurs. Si aucun de ces chemins ne préserve les voisins protégés, le refus est définitif pour cette configuration. Aucune écriture ACS ou hypothèse de GPU inactif.

## Accès effectivement raccordés

* Le Live choisit le profil avec classe, identité et révision. Il conserve les pilotes en Ring 3 et ne les lance pas. Le [lecteur](../../../kernel/src/memory/mac_passif.rs) peut lire directement des mots du BAR0 via les fenêtres CPU temporaires RO/NX/UC. Il exige notamment la chaîne ECAM stable, le décodage mémoire, D0, l'inventaire sans veto, le titre CPU direct sans translation ambiguë, les exclusions, la couverture PI libre UC et deux passages identiques. Une route complexe ou un titulaire inconnu bloque. Aucun accès au BAR du MSI sous veto. Les constats PCI disponibles restent exportables.
* Les offsets sont fixés par [profil](../../../user/ethernet-pci/lecture_bornee.rs). Les pages ALX +1000h et TGP +0/+5000h sont les seules nécessaires. Une première version du contrôle comptait seulement les étendues PI contenant la page. Un fragment concurrent était invisible. Dans le [contre-exemple](../../../boot/preparation-a8/parcours_natif_tests.rs), une plage de 256 octets à BAR+5800h suffisait à rendre le titre ambigu alors que la sonde annonçait une lecture stable. La correction compte toute intersection et refuse avant la première lecture du BAR. Les tests vérifient les pages réellement consultées.
* Le [courtier privé](../../../kernel/src/hardware/physical_dma/port_oem.rs) et sa [liaison noyau](../../../kernel/src/hardware/physical_dma/natif.rs) savent adresser des registres volatils sur des feuilles superviseur déjà attribuées. Sous le verrou de l'unité, la liaison impose jeton courant, SID unique, aucun prêt, contexte ouvert ou route active pour la cible, tables surveillées et correspondance PA/VA UC vérifiée pour chaque page. Le prérequis de propriété de plateforme est explicite dans le contrat interne unsafe. **Aucun appelant matériel habilité dans le Live.** Aucun pointeur, masque ou offset libre confié à Ring 3.
* L'exercice fermé exige BME et E/S à zéro, INTx masqué, MSI/MSI-X inactifs et moteurs au repos à l'entrée. Sur ALX il maintient COMMAND, masque les interruptions du MAC puis arrête les files et le MAC. Sur TGP il borne la transition de SWFLAG et sa restitution, masque via IMC, vérifie IMS et arrête RX puis TX. Il conserve les autres bits lors des opérations masquées. Le modèle historique conserve sa transition INTx fictive séparée. Toute incohérence après engagement laisse la cible en quarantaine. Aucun droit de transmission et aucune libération de page ne résultent de cet exercice.
* La preuve de propriété, l'arrêt d'un moteur réellement actif, le drainage externe, la purge de bout en bout et la révocation physique avec réemploi restent à obtenir. Le modèle exerce les refus et les transitions sur RAM. Le 82574L émulé exerce la voie active de laboratoire distincte. Aucune de ces preuves ne transforme la liaison fermée en fournisseur de droits OEM.

[Critères de décision et première liaison](validation.md)
