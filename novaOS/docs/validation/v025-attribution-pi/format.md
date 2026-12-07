# Annexe optique expérimentale · Experimental optical appendix

[Producteur / Producer](../../../boot/preparation-a8/annexe_optique.rs) · [Projection](../../../boot/preparation-a8/collecte_pi.rs) · [Lecteur / Reader](../../../boot/collecte-pci/relire.py) · [Exemple / Example](operateur.md)

Le format de transport, les tailles de glyphes, les choix du menu et les 48 sélecteurs restent inchangés. Le lecteur livré accepte les rapports précédents. Les anciens lecteurs peuvent refuser l'annexe enrichie. Aucun nouveau service IPC, droit matériel ou contrat SDK. Ce diagnostic privé n'est ni signé ni utilisable comme reçu de remise.

Transport framing, glyph sizes, menu choices and the 48 selectors are unchanged. Use the matching reader, which accepts earlier reports. Older readers may reject the extended appendix. No new IPC service, hardware right or SDK contract. This private diagnostic is unsigned and cannot serve as a handoff receipt.

## NovaOS/PCI/1+natif2

Le préfixe EFI conserve sa vérification indépendante. Le type 12 indique la version 2 dans l'index, puis viennent les observations par fonction (13), les verdicts par unité (14), un bloc de cartes (15) et, pour le profil de provenance USB, l'origine ou son refus (16). En l'absence de nouvelles cartes valides, ne pas reconstruire les détails manquants à partir des seules adresses. Ne jamais prendre une liste de portées pour des domaines actifs.

The EFI prefix remains independently verifiable. Type 12 carries appendix version 2 in its index, followed by function observations (13), unit verdicts (14), one map record (15) and, for the USB provenance profile, origin or refusal (16). Do not fill missing details from addresses alone. Scope lists describe declared assignments only.

Le type 15 est une suite de lignes de 40 octets, petit-boutiste `<II4Q`. Les lignes sont groupées par cible, MCH si connue, puis chaque unité, y compris après un premier refus. Le noyau projette les cartes en RAM. Il ne sonde aucun registre pour remplir un champ vide. / Type 15 contains 40-byte little-endian rows. Groups start with MCH if known and cover every unit, even after a refusal. Projection uses in-memory facts only and never probes to fill an absent field.

| Nature / kind | Indicateur / flags | Quatre mots de 64 bits / four 64-bit words |
|---|---|---|
| 1, 2 | PI complet / complete PI | MCH ou DRHD / MCH or DRHD base, taille / size, 0, 0 |
| 3 | Type EFI / EFI type | base, taille / size, attributs / attributes, adresse virtuelle présente / virtual address present |
| 4 | Type PI + (titulaire / allocator << 8) | base, taille / size, attributs / attributes, capacités / capabilities |
| 5, 6 | 0 | exclusion ou plateforme / exclusion or platform base, taille / size, 0, 0 |
| 7 | passe / pass 0, 1 | indice / index in DECODEURS, valeur lue / observed value, 0, 0 |
| 8 | (segment << 16) + RID (champs disjoints / disjoint fields) | 0, 0, 0, 0 |

Dans le type 16, la cible porte le segment et le RID du contrôleur déclaré. Le corps `<IQHBB` donne octets par secteur, blocs, LUN (256 si inconnu), indicateurs GCD USB et nombre de couples port/interface bruts. Les couples sont suivis du motif ASCII. En cas d'origine inconnue, seul le motif est fourni. Les six niveaux maximum sont la capacité du chemin USB transmis. Au-delà, refuser au lieu de tronquer. Le lecteur croise classe, fonctions et unités. Il force `ecriture_physique_autorisee=false`. Ni pointeur de firmware ni numéro de série du support dans ces nouveaux champs. Protéger les rapports qui décrivent la topologie et la mémoire.

In type 16 the target encodes the declared controller segment and RID. The little-endian payload gives sector size, block count, LUN (256 if unknown), USB GCD flags and number of raw port/interface byte pairs. The pairs precede an ASCII blocker. Unknown origin carries the blocker alone. The path representation holds six levels and refuses overflow instead of truncating. The reader cross-checks class, functions and units and always sets physical write permission to false. The new fields send neither firmware pointers nor media serial numbers. Treat topology and memory reports as private.

La borne de l'annexe suit le budget existant du collecteur (1 Mio plus 16 octets d'en-tête). Une erreur de taille, un indice incohérent, un rapport incomplet ou une empreinte divergente invalide la collecte. Le nombre de QR dépend du rapport. Une planche trop dense peut nécessiter plusieurs clichés fixes. / The appendix inherits the collector's 1 MiB plus 16-byte header budget. Size errors, inconsistent indices, incomplete evidence or digest mismatch invalidate a collection. Symbol count depends on content. A dense sheet may need several stills.
