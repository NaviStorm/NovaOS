# NovaOS v0.25.0 · Collecte PCIe groupée et export des diagnostics

[English](README.en.md) · [Résultats détaillés](qualification.md) · [Reproduction](reproduire.md) · [SHA-256](SHA256SUMS)

**Décision proposée à la MOE — conserver le candidat passif sur sa branche.** Le dépôt automatique NOVALOGS fonctionne dans le laboratoire instrumenté. Le support commun aux deux PC reste en lecture seule côté NovaOS. Utiliser la deuxième entrée pour les photos fixes. Aucun essai physique, aucune fusion ni ouverture A8 dans ce lot.

## Candidat unique

- Archive privée du projet, `OS-archives/v025-collecte-groupee/novaos-passif.img`, x86_64, **4 005 560 320 octets**.
- SHA-256 intégral `3415574ccd79241d2a7ff5a11f96271a7817b6ceee2600d14bf7eec2d72df58b`.
- Deux constructions distinctes du chargeur et du noyau, comparaison des quatre fichiers, comparaison octet par octet des images GPT, puis contrôle de l'archive. [Manifeste](construction.json).
- Trois choix sur le même noyau. Le premier démarre le diagnostic STANDARD après huit secondes. Le deuxième présente une planche QR fixe comprimée en RAM. Le troisième force les octets bruts. Ni clavier après remise, ni vidéo nécessaires pour les deux relevés comprimés testés. La lisibilité réelle reste à confirmer.

## Acquis et obstacles

| Élément | Résultat | Limite |
|---|---|---|
| [Films du candidat précédent](materiel.md) | MSI 30/30 pages, Dynabook 37/37, empreintes et reconstruction vérifiées. Les quatre démarrages sont validés par la MOA. | 0/2 et 0/4 DRHD admises, zéro pilote actif. |
| Intel | Le port 9A25 suit désormais le même contrôle strict que 9A23, sur un ensemble vérifié de 19 identités. Aucune lecture du journal DPC. | Le rejeu franchit les 21 fonctions du Dynabook localement. Il ne démontre aucune admission VT-d physique. |
| NVIDIA | Correction de la lecture documentaire de +61C. Les BAR ordinaires du GM107 et d'ALX ont des fenêtres disjointes. | Le VSEC reste opaque. Rien ne démontre l'absence de décodage ou de chemin latéral supplémentaire. Veto conservé. |
| [NOVALOGS](usb.md) | Huit démarrages Q35. Cinq fichiers, huit écritures synchronisées et relues, marqueur final, 117,631 ms du premier envoi à la dernière relecture. Sept secours restituent le même binaire. | Pas de preuve équivalente de remise physique xHCI. Aucun droit issu du laboratoire sur la clé candidate. |
| [Photographies](photos.md) | Deux symboles fixes par relevé réel après réencodage Zstandard binaire. 18/18 reconstructions sur rendus contrôlés. Anciennes pages et mode brut conservés. | Les rendus ne prédisent pas les reflets, la mise au point ni une éventuelle croissance du journal. |
| [Non-régression](qualification.md) | Q35 passif 10/10, ArmVirt GICv2 4/4, Ethernet Q35 isolé 13/13 avec contrôle obligatoire, ABI 48. | Les profils actifs sont distincts et réservés au laboratoire. |

## Suite soumise à décision

1. **Dynabook.** Lors d'un essai expressément autorisé, tracer l'empreinte et le choix du menu. Vérifier le second DPC, les différences EFI après remise, les exclusions SPI et le verdict individuel des quatre unités, d'abord FED91000. Un passage local ne vaut pas preuve globale.
2. **MSI.** Conserver le veto jusqu'à preuve documentée des effets et alias GM107, ou séparation complète démontrée indépendamment. Poursuivre les observations indépendantes sur les 16 fonctions. Relever les deux unités. Une nouvelle photographie du seul en-tête ne lèverait pas le veto.
3. **Les deux.** Pour chaque démarrage autorisé, noter les vérifications faites ou omises du support et du retour Windows, les pilotes actifs, retraits incertains et verdicts. Attendre zéro pilote, zéro retrait incertain et un arrêt local. En cas d'écart, arrêter l'essai, conserver le relevé et ne délivrer aucun droit. Vérifier la planche avec le [lecteur](photos.md). Aucune collecte vidéo demandée.
4. Avant tout Ethernet physique, démontrer attribution, isolation des domaines et IRQ, propriété, drainage et retrait des baux ALX B0 et Intel TGP. Pour l'USB, satisfaire séparément les conditions de [remise et persistance](usb.md). Le profil STANDARD ne fournit aucune attestation DMA antérieure au chargement.

Les [sources étudiées](references.md) et les [contre-exemples](qualification.md) fixent les limites de ces conclusions. Aucun nouveau service réseau, sélecteur ou contrat applicatif. Le transport diagnostique expérimental NVP2 est spécifié et versionné dans la fiche photo. Aucun changement de version officielle.
