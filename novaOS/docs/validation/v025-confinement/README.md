# NovaOS v0.25.0 · Confinement matériel et préparation Ethernet

[English](README.en.md) · [Relevés physiques](materiel.md) · [Qualification](qualification.md) · [Reproduction](reproduire.md) · [Opérateur](operateur.md)

**Décision proposée à la MOE.** Soumettre une seule image à la prochaine validation passive des deux PC. Maintenir A8 fermé. Aucun démarrage physique, dépôt USB natif physique ni essai Ethernet physique réalisé par CodexDev. Seule la base `ffb8272289813a784238fc5f5bbea067f9d1795f`, validée sur les six démarrages de 4f137611, a rejoint main. Le candidat suivant reste sur `codex/v025-ethernet-physique-integre`.

## Candidat commun x86_64

- Archive privée sœur du dépôt, `OS-archives/v025-confinement/novaos-passif.img`, 4 005 560 320 octets.
- SHA-256 intégral `99d5bb00ac1f64477361832bb35184ab43d71b2a44c2608300f2918a3f339549`.
- Deux constructions identiques octet par octet. STANDARD par défaut, deux planches QR fixes au choix. Les variantes actives de laboratoire sont séparées. Aucune clé préparée.
- [Empreintes publiques](SHA256SUMS), [outils et sources](construction.json), [capture STANDARD Q35](standard.png), [secours comprimé Q35](qr.png). Les photos des propriétaires restent privées.

## Décisions matérielles et chemin critique

1. **Dynabook en priorité.** Les quatre photos concordent par paire. Sur le Dynabook trois unités sont lisibles en version 1.0. La quatrième, FED90000, ne conservait pas le DWORD refusé. Sa version exacte reste inconnue. Le nouveau lecteur rapporte VER par unité et borne les versions compatibles en lecture passive. La MOE est invitée à faire relever les deux mots au prochain essai groupé seulement en cas de refus. La réussite des trois autres unités ne qualifie aucune traduction active.
2. **Sécuriser le moteur partagé FED91000.** TGP, les deux xHCI et le NVMe protégé y figurent. L'état hérité ne permet ni bascule de racine ni prêt DMA. Prouver les titres des tables ou une remise sûre, le confinement de chaque demandeur et alias, les exclusions, le routage et la purge des IRQ, puis la révocation. Ce point bloque les deux transports.
3. **MSI.** Le [comparatif Linux, NVIDIA et BSD](isolation.md) explique pourquoi un pilote hôte ALX peut démarrer sans comprendre la VSEC GM107. Le correctif distingue les DWORD ACS Intel. Le calcul générique forme un périmètre conservateur et vérifie les conditions de séparation sur modèles. Les [quatre rejeux](groupes.txt) ne prouvent aucune coupure matérielle. Le veto reste nécessaire. Il manque les contrôles ACS effectifs, une preuve de non-recouvrement des décodages et une fermeture des chemins P2P, alias et interruptions du groupe opaque. Aucune modification BIOS demandée.
4. **Remise et autorisations séparées.** Le [protocole NOVALOGS soumis à la MOE](remise.md) exige la continuité du support de démarrage, un seul contrôleur et des secteurs préalloués, un arrêt vérifié et une preuve indépendante de protection des témoins. Sur le Dynabook, 00:14.0 est la cible à corroborer, 00:0d.0 reste exclu. Pour Ethernet, soumettre ensuite TGP puis ALX au contrôle de propriété, de PHY, de drainage et d'isolation avant de proposer une activation limitée au pair autorisé. Le profil Q35 ne vaut pas autorité OEM.

Les [mesures par étape](mesures.md) distinguent les coûts imbriqués. Le partage d'une vérification complète entre unités consécutives évite 783 retraits sur la fixture à quatre unités. Le gain sur les quelque 42 secondes physiques reste à mesurer pendant les essais ordinaires. [Sources et licences](sources.md) · [Capacités PCIe](catalogue.md).

Les contrôles de laboratoire ont abouti, y compris les 13 scénarios Ethernet isolés et les huit cas NOVALOGS. Le comparateur de pixels corrigé est testé avant réservation du banc. La [fiche opérateur](operateur.md) demande les trois entrées sur chacune des deux machines, sans vidéo. Aucune intégration du nouveau candidat avant qualification physique et décision MOE.
