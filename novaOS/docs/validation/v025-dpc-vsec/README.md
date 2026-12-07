# NovaOS v0.25.0 · DPC Intel, VSEC NVIDIA et collecte PCIe groupée

[English](README.en.md) · [Attribution et preuve des bornes](attribution.fr.md) · [Sources](references.md) · [Fiche des quatre démarrages](campagne.md) · [Reproduction](reproduire.md)

**Candidat passif de laboratoire. Intégration bloquée. A8 réseau physique fermé.** Aucun essai, changement de firmware ou accès aux périphériques des deux ordinateurs durant ce lot. Aucun pilote actif sur l'image de diagnostic. Le profil Ethernet actif est un autre produit, réservé à Q35 isolé.

## Livraison unique

| Élément | Référence |
|---|---|
| Branche | `codex/v025-ethernet-physique-integre`, sans fusion |
| main préservé | `7d7e9ea8f082063edc24b8f81582d37e91229f7a` |
| Base du chantier | `61d670d58c987299f46c60a3a77d2fa420d4f82d` |
| [Sources qualifiées](https://github.com/NaviStorm/NovaOS/commit/507b8760bab9d5ff0b9803e0e964b64aec4f73d6) | `507b8760bab9d5ff0b9803e0e964b64aec4f73d6` |
| Archive privée, depuis le dossier parent du dépôt | `OS-archives/v025-dpc-vsec/novaos-passif.img`, x86_64, 4 005 560 320 octets |
| SHA-256 intégral | `fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441` |

Deux constructions propres avec Limine 10.8.5, comparaison des répertoires de démarrage et des images entières, puis comparaison et relecture de l'archive. Voir [construction](construction.json), [qualification](qualification.json) et [empreintes publiques](SHA256SUMS). Garder cette image pour les quatre relevés et leur contre-vérification jusqu'à remplacement validé. Aucun binaire USB de livraison dans Git.

## Décisions par machine

| Relevé MOA du candidat antérieur `fab25cc7` | Résultat de ce lot |
|---|---|
| Dynabook TECRA A50-J, 55 retraits vérifiés, 0 incertain, 0 pilote, 0/4 DRHD | Le rapprochement donne 8086:9a23 rév. 01. Le précédent lecteur vérifiait une taille RP que main ignorait. Pour le port exact et les conditions testées, le nouveau lecteur exclut la fin de la page DPC et garde la taille brute zéro. Le port réel, le support FLIT, VC sur 58:00.0 et les quatre unités restent à contrôler. |
| MSI GE62 6QC, 247 retraits vérifiés, 0 incertain, 0 pilote, 0/2 DRHD | Le refus 10de:139b A2 reste nécessaire. Les masques GM107 décrivent la sauvegarde et la restauration. Il manque la sémantique d'accès et de décodage de la VSEC. Sur le modèle, la collecte se poursuit jusqu'à ALX sans aucun accès au corps NVIDIA ni aux DRHD. |

La [transcription](population.md) sépare les mots photographiés, les données antérieures et les compléments simulés. Les deux lectures physiques prioritaires de FED91000 restent à établir. Un verdict PASSIF OK signifie que le diagnostic a atteint son arrêt local. Chaque unité conserve son propre verdict.

## Qualification exécutée

| Contrôle | Résultat et limite |
|---|---|
| [Trois révisions, deux ISA hôtes](hotes-bar.json) | Même différentiel DPC, VSEC et VC sur Darwin ARM64 et x86_64 sous Rosetta. Par ISA, 76 tests Rust de remise, inventaire, MMIO, héritage et annexe, 3 de console, tests EFI C et 7 contrôles Python du canal optique. Les 48 sélecteurs ABI sont conservés. |
| [PCIe](capacites.md) | VC, MFVC, tables, exclusions EFI et RCRB, alias, SR-IOV, mutations, troncatures, retours de chaîne et chevauchements. 128 cas taille/FLIT/RP. Les refus locaux restent visibles et bloquants. Les bus sans route indépendante restent fermés. |
| [Q35 passif](traces.zip) | 9/9 démarrages du candidat, STANDARD et QR, 1/2/4/6/8 vCPU, xAPIC et x2APIC, APIC discontinus dont 0/2/4/6, mémoire haute et fragmentée. Par essai, 738 retraits RO/NX/UC vérifiés, zéro incertain et zéro pilote. Refus attendu de FED90000, décodeur indépendant absent sur Q35. |
| [Console et HHDM](console.md) | Concordance des pixels, Spleen 8 × 16 en Full HD. Deux contre-épreuves historiques séparées, R02 Occupied et [Missing](hhdm-ancienne.png). Le chemin corrigé aboutit. Lisibilité des dalles physiques à confirmer. |
| [QR](qr.png) | Trois reconstitutions complètes à partir des pixels, chacune 15 pages et 7 194 octets. SHA et retour JSON vers binaire vérifiés, neuf identités et classes EFI/ECAM concordantes, refus DRHD transmis. Le nombre de pages sur PC dépendra du relevé. |
| Supports | Images USB, SATA et NVMe témoins inchangées, aucune écriture observée. Compteurs stables dans la fenêtre instrumentée. Chaque relevé SATA comportait déjà 4 608 octets lus au chargement. Aucune extrapolation aux PC. Pas d'export NOVALOGS. |
| ArmVirt | Prévol GICv2, SMP à 1/2/4/8 vCPU et contrôles de protection. Cette non-régression AArch64 ne qualifie pas VT-d. |
| [Ethernet séparé](ethernet.fr.md) | 13/13 scénarios Q35, refus attendus compris, vérificateur obligatoire positif. Relecture distincte des 930 trames historiques. Modèles Ring 3 ALX B0 et TGP. Aucune extension de pile réseau. |
| Magasins | Verrou commun, une copie inactive réutilisée par banc et profil, contrôle de PK, KEK, db, dbx à chaque démarrage, retrait et intégrité des originaux. Aucun essai Secure Boot actif ou UTM. |

Les détails et limites de la collecte figurent dans [l'analyse](attribution.fr.md). En particulier, un échec global de traduction, de retrait ou de preuve de route peut encore empêcher les relevés dépendants. Le QR inclut les absences et le motif disponible. La lecture hors VM du dossier VC antérieur reste valide.

## Chemin critique avant Ethernet physique

1. Obtenir l'accord pour **une campagne passive groupée** selon la [fiche](campagne.md). Corréler le mode et l'image sur chaque PC. Exploiter tous les BDF refusés ou sans observation ensemble, en priorité l'unité réseau FED91000. Rechercher en parallèle la définition GM107 applicable. Éviter une image par obstacle.
2. Fermer les titres BAR, ponts, routes CPU, exclusions, Requester ID, alias, RMRR et affectations DRHD sur toute la population dépendante. Les rejeux historiques de groupe gardent des refus Ambigu/Alias. Même une lecture VT-d réussie ne transfère aucune propriété.
3. Démontrer la continuité d'autorité, le repos du MAC et du PHY, les pages et domaines privés, l'indépendance des IRQ, la révocation, le drainage et les invalidations avant réemploi. Maintenir la quarantaine si une preuve manque. Protéger les autres domaines, notamment stockage et USB.
4. Établir séparément les particularités ALX B0 et Intel TGP sur les révisions réelles, leurs séquences de remise et leurs errata. Soumettre les quatre résultats et les obstacles à la MOE. Toute fusion exige validation physique des deux PC et décision MOE. Toute activation physique exige en plus une autorisation A8 explicite.

La console hors maintien des diagnostics, le post-quantique, les autres médias réseau, le partage mobile, NOVALOGS natif et le nettoyage historique restent reportés. Les engagements de feuille de route restent inchangés.
