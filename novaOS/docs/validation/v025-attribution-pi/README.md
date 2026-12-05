# NovaOS v0.25.0 · Attribution VT-d et remise matérielle

[English](README.en.md) · [Relevés et analyse](materiel.md) · [Qualification](qualification.md) · [NOVALOGS](usb.md) · [Sources](references.md) · [Reproduction](reproduire.md) · [Protocole proposé](operateur.md) · [SHA-256](SHA256SUMS)

**Décision proposée à la MOE. Maintenir le nouveau candidat sur la branche et A8 fermé.** Les six démarrages de `3415574c` sont validés. Après vérification des relevés et des preuves, seule cette révision `ad4bb5b6144f795fbcc8bcfa0072a86d65ad43ba` a rejoint main par avance rapide. Le candidat ci-dessous a passé le laboratoire. Il attend la validation physique des deux PC et une décision distincte avant intégration.

## Une seule image à présenter

`OS-archives/v025-attribution-pi/novaos-passif.img` dans les archives privées du projet, x86_64, **4 005 560 320 octets**. SHA-256 intégral **`4f137611c538f00e427e73c88cae11fe36476df90d67fe7eb37d32cd306e4676`**. Deux constructions identiques octet par octet. [Manifeste et révision des sources](construction.json). Aucun profil actif de laboratoire à installer sur une clé.

Par défaut, diagnostic passif. Deuxième entrée pour les QR comprimés fixes, troisième pour les QR bruts. La [nouvelle annexe](format.md) conserve les preuves de chaque unité et le chemin USB déclaré, même en cas de refus local lorsque ces données sont disponibles. Utiliser le lecteur de cette révision. Aucune vidéo. Aucun dépôt physique, pilote actif ni prêt DMA autorisé.

## Ce qui est établi

| Relevés de 3415574c | Résultat vérifié | Ce qui reste inconnu |
|---|---|---|
| Dynabook | 3 QR comprimés et 22 bruts identiques après décodage. 21/21 fonctions, 2 519 retraits vérifiés. DPC et VC franchis. 0/4 DRHD | Producteur de la réservation MCHBAR et titres des quatre unités |
| MSI | 2 QR comprimés et 18 bruts identiques après décodage. 16/16 fonctions, 996 retraits vérifiés. 0/2 DRHD | Exclusion indépendante du GM107, chemins latéraux et couverture IRQ |

Sur le Dynabook, le chargeur précédent signalait une image inconnue parce qu'il ne recherchait pas son rôle pour MCHBAR. La nouvelle vérification confronte le descripteur PI aux deux bornes, à l'image chargée, au code DXE ou du pont et à la route matérielle. Seul le cumul des preuves et exclusions peut ouvrir une observation temporaire RO/NX/UC. Sur le MSI, les deux ponts ne démontrent pas une redirection obligatoire vers l'IOMMU. Le veto reste nécessaire. Les valeurs synthétiques ne remplacent aucune mesure.

Le laboratoire valide les trois entrées, les contre-épreuves mémoire, ArmVirt/GICv2, 48 sélecteurs, huit démarrages NOVALOGS et les 13 scénarios Ethernet isolés. Les deux profils actifs utilisent chacun leur propre binaire.

## Chemin critique

1. Après décision, relever sur le Dynabook le producteur de FEDC0000, les lectures MCH autorisées, les quatre décisions DRHD et en priorité **FED91000**. Collecter simultanément la route xHCI. Si le producteur est tiers ou indéterminé, obtenir sa spécification ou une preuve indépendante de non-conflit. Ne pas autoriser sur simple réservation.
2. Sur le MSI, obtenir une preuve bornant les effets et alias de la VSEC ou une exclusion indépendante de bout en bout. Les fenêtres disjointes seules échouent. Préserver les réserves graphiques, USB et le stockage.
3. Pour chaque contrôleur candidat, établir les demandeurs et leurs alias, l'état hérité, les domaines et pages propres, le routage et le drainage IRQ, la révocation et la quarantaine. Protéger les pairs sans réinitialisation globale. Une lecture admise de registres ne suffit pas pour activer.
4. Pour NOVALOGS, prouver en plus la continuité de la clé et du port, la remise exclusive xHCI et la durabilité réelle. Pour Ethernet, obtenir séparément l'autorisation physique limitée avant tout essai des pilotes Ring 3 Intel TGP et ALX B0, de leurs PHY et de leur retrait. Aucun droit actif issu de Q35 n'est transféré.

Aucun essai matériel de cette livraison, aucune modification de firmware OEM et aucune écriture USB physique. Le retour automatique sur clé reste bloqué sur PC. La version officielle est inchangée.
