# NovaOS v0.25.0 · Remise des contrôleurs Ethernet

[English](README.en.md) · [Droits par machine](droits.md) · [Décision et protocole](validation.md) · [Reproduction](reproduire.md) · [Empreintes](SHA256SUMS)

**6 décembre 2026 · [Six validations physiques passives](physique.md), 53 QR sur 53.** Fusion soumise à la MOE. Activation refusée sur les deux PC. A8 fermé. Voir [la remise proposée](strategie.md) et [la comparaison avec Linux](linux.md). Les résultats de laboratoire ci-dessous datent du 5 décembre.

## Image commune

Sources `3bb2224364962c7f1a8d4582821b1b1966d9cd10` sur la base `f4b80d766885fc37239760a6b58a28ffde3c5816`. Le commit documentaire contient les preuves. Deux constructions, comparaison intégrale des fichiers de démarrage et des images, relecture de l'archive privée. [Manifeste de construction](construction.json).

* Chemin depuis le dépôt `../OS-archives/v025-remise-ethernet/novaos-passif.img`
* Taille exacte de 4 005 560 320 octets
* SHA-256 `2ad2632e149232cf88723e0bd3e1388b7161437a272aba1d23af9283ff9dde7f`

## Chemin exécuté et limites

Le Live sélectionne le profil PCI et diagnostique l'état hérité. Si tous les titres et exclusions concordent, il relève deux fois les seuls mots MAC admis par des mappings CPU temporaires RO/NX/UC. Sinon il conserve le motif de refus. L'[annexe QR privée](catalogue.md) permet de récupérer ces résultats sans écrire sur la clé. Aucun pilote Ethernet actif, accès MMIO libre depuis Ring 3, prêt DMA, route IRQ supplémentaire ou remplacement de racine sur PC.

Le courtier noyau dispose d'une liaison volatile bornée aux registres ALX/TGP, avec vérification des pages, de l'identité, du jeton et de l'état. L'arrêt fermé, les refus et la quarantaine ont été exercés sur mémoire de test. L'appel d'écriture exige une remise exclusive préalable. Aucun producteur OEM de cette preuve ni appelant physique habilité dans le candidat. Le drainage d'un moteur physique actif, la purge de bout en bout et le réemploi de ses pages restent à prouver.

**Défaut corrigé pendant le lot.** Un descripteur PI concurrent plus petit qu'une page échappait au contrôle de couverture. Le [contre-exemple synthétique](contre-exemple-pi.txt) superpose 256 octets à BAR0+5800h. Le test permanent exige désormais le refus dès la première intersection ambiguë, avant toute lecture du BAR, même sur une autre page.

## Décisions sur les preuves matérielles antérieures

[Relecture R05](relecture.json) des quatre flux, 51 pages et deux contenus vérifiés par SHA-256, rapprochés des six unités. Les ajouts de type 17 au rejeu sont simulés. Les relevés historiques n'accordent aucun droit sur un autre démarrage.

| Machine | Obstacle et condition de levée |
|---|---|
| Dynabook, I219-V13 | FED91000 indique RTPS=1 et TES=0. Propriétaire inconnu. Préserver les 18 fonctions déclarées, dont le stockage et 10 avec BME, les réservations et les routes IRQ. Obtenir une autorité continue au même démarrage ou une remise froide exclusive prouvée. Prouver aussi la maîtrise MAC/PHY et l'exclusion du réarmement par l'agent de gestion. Un SWFLAG libre seul serait insuffisant. |
| MSI, E2400 | ACS CAP=000F et CTL=0000. Le bit 0010 exigé par ce chemin manque même si tous les contrôles annoncés étaient actifs. Les alias et le trafic direct peuvent réunir les voisins. Conserver le veto GM107. Sans séparation indépendante ou maîtrise de tout le groupe avec préservation des consommateurs, aucune activation sûre par ce chemin. |

Les [conditions cumulatives](validation.md) comprennent la preuve préalable de retrait sans émission, les refus de jetons périmés, les invalidations et la quarantaine en cas de doute. Le futur essai proposé mesurerait exactement une requête et une réponse NV25 sur câble dédié, avec capture indépendante, empreintes dans l'invité et contrôle final des voisins et supports. Cette image ne permet pas de l'activer.

## Résultats du lot

| Périmètre | Preuve et portée |
|---|---|
| [Hôtes](tests-hotes.txt) | Darwin ARM64 et x86_64 sous Rosetta. Par architecture, 39 contrôles de garde, 22 de pilote, 31 de parcours, 24 de remise et 9 de lecture optique. 25 tests Python des oracles. 48 sélecteurs ABI conservés. [Pile](pile.txt). |
| [Q35 passif](qualification.json) | Dix démarrages de cette image, trois modes, 1/2/4/6/8 vCPU, APIC discontinus et fragmentation inclus. Zéro pixel divergent, 738 retraits par cas. QR reconstruits, refus DRHD attendu pour ce profil. Aucun delta d'écriture ni de FLUSH sur USB, SATA et NVMe entre les bornes mesurées. Un onzième démarrage reproduit R02 sur le témoin ancien. |
| [HHDM](comparaison.json) et [R05](horloge.txt) | Trois démarrages HHDM. L'ancien omet la dernière entrée à 4 Gio, les deux corrections la copient. Horloge R05 synthétique rejouée sur les deux ISA hôtes. Ancienne échéance au retrait 4 379, fin corrigée à 4 999. Aucune nouvelle mesure de durée MSI. |
| ArmVirt GICv2 | Noyau AArch64, rendez-vous complets à 1/2/4/8 vCPU. Le chemin OEM x86 reste hors de ce test. |
| [Ring 3 ciblé](acteurs-cibles.json) puis [final](acteurs.json) | Même empreinte des pilotes. Par passage, trois profils sur deux chemins, 288 trames par cas, huit refus et restitution CPU. Périphériques modélisés. |
| [Q35 actif isolé](ethernet.zip) | 13 scénarios 82574L sur un noyau de laboratoire distinct, tous relus avec `--exiger-reseau`. Pertes, perte du pilote, DMA, IRQ inattendue, révocation, quarantaine, multi-domaines et refus des cibles protégées. [Mesures](mesures-reseau.json) et [vérification](verification.txt). |
| [NOVALOGS](novalogs-relecture.txt) | Relecture des huit démarrages historiques. Transport USB inchangé et hors mandat, aucun nouveau démarrage d'export ni écriture physique. |

Dans l'essai prolongé de 157 244 ms, 642 trames vont vers l'invité. Sur 1 511 émissions, 1 507 sont livrées et quatre pertes injectées. Les captures mesurent les reprises à 2 863 831 et 2 675 387 µs. Ces valeurs décrivent le banc. Les [traces](traces.zip), les contrôles de PK, KEK, db et dbx par démarrage, les retraits des copies inactives et les empreintes des originaux sont conservés dans les dossiers de preuve. Aucun essai physique ni changement OEM. Voir les [références](references.md).
