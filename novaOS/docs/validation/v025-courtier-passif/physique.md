# Clôture physique passive du courtier Ethernet · 7 décembre 2026

[English](physical.md) · [Empreintes et résultats](preuves-physiques.json) · [Relecture privée et préparation Git](relecture-physique.md) · [Qualification de laboratoire](README.md)

**Six démarrages réussis et 53 QR sur 53 vérifiés.** Aucun nouveau refus inattendu ni régression visible sur les parcours observés. La condition de démarrage des deux PC est satisfaite. L'intégration attend la décision MOE. A8 physique reste fermé.

| Référence | Identité |
|---|---|
| Candidat accepté pour ces essais | `0d1b245bfd59998d99d16daa89219ca4416ad103` |
| Sources de l'image | `abd6ed0639f36eca99e6272cb21b9a8ff5b7a616` |
| SHA-256 des 4 005 560 320 octets relus dans l'archive | `965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b` |

## Preuves physiques

| PC | STANDARD | QR Zstd | QR brut | PCI | DRHD lues | Retraits vérifiés / incertains |
|---|---|---|---|---:|---:|---:|
| Dynabook TECRA A50-J | 5735 | 5736 · 3/3 | 5737 · 26/26 | 21/21 | 4/4 | 8 860 / 0 |
| MSI GE62 6QC | 5738 | 5739 · 3/3 | 5740 · 21/21 | 16/16 | 2/2 | 4 999 / 0 |

Les numéros identifient les originaux IMG_….HEIC. Les deux écrans STANDARD montrent le verdict passif, zéro pilote actif et aucun prêt DMA. Les pieds des planches QR corroborent les succès déclarés par la MOA. Sur 5739 le début du verdict est hors cadre. Les relevés QR confirment le refus d'activation sur les deux machines. Les nombres de retraits proviennent des rapports, et des écrans STANDARD lorsqu'ils sont visibles. Ils ne comptent pas les lectures du MAC.

| PC | Zstd → rapport NVPCID01, octets | SHA-256 commun aux deux reconstructions |
|---|---:|---|
| Dynabook | 5 168 → 20 768 | `73e35283b168a5e75f555bc0070eade0e7d56d6a984c0dede63d3604a7c49e23` |
| MSI | 4 231 → 16 369 | `3f7edcfead95ccf2adcff815226bb607e4474f0e4e259b36e0412f64733bf925` |

Pour chaque planche, les indices sont complets et uniques. Les tailles, l'en-tête NVP2, le SHA-256 embarqué du rapport et la structure sont vérifiés, sans épuisement du budget. Le flux brut et le résultat de décompression sont identiques octet par octet pour chaque PC. Le manifeste donne les empreintes calculées de chaque trame, du flux, du rapport et du préfixe EFI. Ces contrôles établissent l'intégrité de la reconstruction. La MOA fournit le rattachement des photos à l'image. Identité de la clé, relecture physique intégrale et retour Windows non communiqués. Les six HEIC, les pages et les rapports complets restent privés.

## Dynabook · ce que prouve le code PI 4097

Par rapport au [candidat physique précédent](../v025-remise-ethernet/physique.md), le préfixe EFI reconstruit est identique. Sur 660 enregistrements, seul le type 17 de remise Ethernet change. Deux lignes expliquent les cinq octets de moins après adaptation de l'enveloppe. Le titulaire passe de `1` à `4097` et le refus passe de « ressource PI occupée ou incompatible » à « delegation exclusive absente ». Les registres VT-d publiés et la géométrie sont stables.

**4097 est un code de provenance produit par NovaOS.** Le [classement ajouté dans b88e4675](https://github.com/NaviStorm/NovaOS/commit/b88e4675f8a248401091325a826bb256fd554bba) explique le changement sans supposer un changement de firmware ou de propriétaire. L'ancien 1 signalait un ImageHandle présent sans DeviceHandle identifié. La valeur décimale 4097 (`0x1001`, `NOVA_PI_FENETRE_PONT`) conserve cette présence et précise le rôle du producteur. Elle ne désigne ni un numéro de processus, ni l'identité d'une image signée, ni un droit sur le contrôleur ou sa racine VT-d.

1. Avant ExitBootServices, [nova_titulaire_pi et ses contrôles](../../../boot/preparation-a8/ressources_mmio.h#L465) exigent un hôte reconnu, une racine unique, une fenêtre productrice sans translation correspondant exactement à la plage GCD de type 3 et une route ECAM recoupée. Les descripteurs sont rapprochés aux deux extrémités, avec relecture de la base.
2. Le chargeur contrôle le protocole de l'image chargée, sa couverture intégrale par de la mémoire de services de démarrage sans trou, chevauchement, attribut Runtime ou interdiction de lecture. Il rattache à cette image quatre entrées du protocole d'allocation du parent et les entrées Configuration, Pci.Read et Mem.Read du pont. Un classement simultané comme cœur DXE et pont est refusé. Le rapport conserve le résultat de ces contrôles. Les handles et pointeurs de code ne permettent aucune vérification indépendante après coup à partir du QR. La mention « image inconnue » de la fenêtre ECAM à C0000000 concerne une autre plage.
3. Pour l'I219-V13 `0000:00:1f.6`, la racine produit `[0x6A000000,0x84420000)`. BAR0 occupe exactement ses 128 derniers Kio `[0x84400000,0x84420000)`, soit 32 pages de 4 Kio. Translation nulle, attribut PI 1, capacités `0xc300000000026001`. Le [chemin natif](../../../boot/preparation-a8/arbre_pci.rs) et les contrôles préalables de route et d'exclusion atteignent la demande de titre. La commande PCI `0006` inclut BME déjà établi. NovaOS n'en déduit aucun prêt.
4. Le [profil passif](../../../kernel/src/memory/mac_passif.rs#L43) passe explicitement `None`. Le [refus avant ouverture](../../../kernel/src/memory/mac_passif.rs#L229) précède donc la validation complète du titre, le parcours des 32 pages et la première lecture MAC. Le code 4097 satisfait une condition attendue du [contrôle du parent](../../../kernel/src/memory/delegation_mac.rs#L127). Ce contrôle complet n'a pas encore été franchi physiquement. Le changement d'ordre des contrôles contribue aussi au nouveau motif. Aucun déplacement du BAR n'est observé.

**Prochaine condition concrète.** L'autorité privilégiée doit maintenir, dans la même incarnation, l'exclusion de tout concurrent et un titre consommable une fois, lié à la carte EFI finale, au producteur, à la génération et à l'enfant. Le chemin natif peut établir lui-même la fin des droits du producteur de démarrage, le succès de la sortie, l'exclusion des agents persistants, la protection continue de la mémoire et l'exclusivité route/cache. Il doit revérifier ces garanties pendant les accès. Une fois l'enfant entier contrôlé, seuls les [huit registres prévus](../../../user/ethernet-pci/lecture_bornee.rs#L50) sur les pages 84400000 et 84405000 peuvent relever d'un titre CPU temporaire RO/NX/UC. Les cas 00 et 20 du [modèle](../v025-courtier-ethernet/delegation.txt) illustrent ce passage. Aucune nouvelle photographie de la même classification ne peut créer l'exclusion.

La remise DMA/IRQ reste indépendante. Sur FED91000, GSTS `40000000` indique RTPS établi et TES inactif. La racine héritée reste présente, son propriétaire inconnu, son remplacement interdit. Le chemin passif la préserve sans suivre ses tables. Aucun contrôle indépendant de leur contenu ni preuve de drainage n'en découle. Il reste à protéger les 18 fonctions de cette unité, notamment le stockage et les routes d'interruption, à maîtriser les alias, les agents MAC/PHY et les transactions en vol, puis à qualifier la révocation. FSTS nul est une observation ponctuelle.

## MSI · veto et non-régression R05

Les 514 enregistrements et le rapport complet sont identiques au précédent. Les deux DRHD restent lisibles. Le port 00:1c.3 expose ACS CAP/CTL `000f/0000`. Les effets de la VSEC GM107, les alias et les routes pair à pair restent insuffisamment maîtrisés. Le veto sur la lecture du BAR0 ALX et sur l'activation reste justifié.

IMG_5738 montre le franchissement de l'ancien seuil sur IRQ à **34 364 028 320 cycles**, dernier retrait **4 365**, puis 4 999 retraits vérifiés et le verdict terminal. Cette mesure appartient au seul écran STANDARD. Elle confirme la progression après le seuil sans établir le délai mural de l'incident initial. Aucun R02 ou R05 terminal visible sur les six parcours.

## SMP et limites de la clôture

Le [lancement](../../../kernel/src/main.rs#L147) et la [garde avant Ring 3](../../../kernel/src/admission_a8.rs#L1105) imposent tous les CPU découverts en ligne, étape de calibrage 5, erreur 0 et au moins deux IRQ locales. La suite attend le retour du masque en ligne à 1 après demande de stationnement. Les succès impliquent le franchissement de ces contrôles sous l'identité d'image déclarée.

Aucun cliché final ni QR ne donne les valeurs exactes des compteurs de départ, d'ordonnancement par CPU, du masque ONLINE initial ou du nombre d'IRQ. Les effectifs historiques de 4 et 8 correspondraient à 000F et 00FF si inchangés. Ces valeurs ne sont pas des mesures de cette campagne. Le chemin passif se termine avant le [test des tâches SMP](../../../kernel/src/main.rs#L332). Ses masques [ARRIVED et DONE](../../../kernel/src/sched/smp_probe.rs) ne sont donc pas qualifiés ici. Les fractions du pied de console indiquent la pagination.

Aucun nouveau démarrage, aucune nouvelle image et aucun développement fonctionnel pour cette clôture. Les observations ne certifient ni l'absence physique de toute E/S interne, ni un échange Ethernet, ni l'isolement DMA/IRQ en activité. La fusion reste distincte de toute décision d'activation.
