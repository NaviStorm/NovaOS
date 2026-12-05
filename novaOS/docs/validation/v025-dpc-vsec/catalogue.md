# Lire le catalogue PCIe · Reading the PCIe catalogue

[Table intégrale du périmètre vérifié / Full table within scope](capacites.md) · [TSV](../../../boot/preparation-a8/rejeu_bar/capacites.tsv) · [Références / References](references.md) · [FR](README.md) · [EN](README.en.md)

## Périmètre au 4 décembre 2026

Le tableau couvre les **59 positions** de 0000 à 003a. Les 47 premières sont rapprochées de la table 3-1 PCI-SIG 1.12, les douze suivantes des définitions publiques plus récentes. Cela comprend le marqueur nul, un retrait et une réservation. Une position recensée ne signifie ni version décodée ni matériel qualifié. Le téléchargement PCI-SIG 1.20 exige une connexion membre. L'exhaustivité des nouvelles affectations et de toutes les éditions reste à vérifier sur un exemplaire autorisé.

La colonne Doc. donne les versions d'en-tête étayées par les références consultées. Une révision interne VSEC/DVSEC ou une vitesse de lien est un autre champ. `?` indique une version non établie et `n/a` une réservation. Par exemple, AER v3 peut porter le journal Flit, L1 PM v2 ajoute le statut et Null autorise toute valeur du champ. Le lecteur refuse encore ces deux extensions et les versions Null autres que 0 et 1. L'ID 0035 a sa propre structure. Aucune assimilation à VC v1.

La colonne Analyse pilote le contrôle du masque de versions dans [le test permanent](../../../boot/preparation-a8/rejeu_bar/canaux.rs). Un tiret laisse toutes les versions refusées. Les 35 couples dirigés vers une analyse restent soumis aux conditions de contenu, de propriété et de stabilité. DVSEC, par exemple, donne un diagnostic de désignation avant refus. Les 1 048 541 autres couples ont été injectés dans le lecteur sur les deux architectures hôtes. Chaque essai impose un refus avant la lecture du premier mot de corps. L'exhaustivité de cet essai porte sur les **champs ID × version** avec un en-tête isolé. Les corps valides et hostiles ont leurs propres essais bornés.

Pour étendre le registre, confronter la prochaine édition autorisée à la table, documenter version et géométrie, déterminer si la structure peut créer une cible, puis ajouter le cas positif et ses contre-épreuves avant tout élargissement du lecteur. Régénérer le tableau avec `verifier_bar.py --rassembler` et contrôler les deux hôtes. L'échec sur une famille encore inconnue conserve l'obstacle dans le diagnostic.

## Scope on 4 December 2026

The table covers **59 positions** from 0000 through 003a. The first 47 match PCI-SIG 1.12 table 3-1. More recent public definitions supply twelve additional positions. This includes Null, a withdrawn assignment and a reservation. Listing does not establish decoding or hardware coverage. Downloading PCI-SIG 1.20 requires a member login. Completeness for newer assignments and all revisions still needs comparison with an authorised copy.

Doc. lists header versions supported by the available references. Vendor payload revisions and link speeds use separate fields. `?` means unconfirmed and `n/a` marks a reservation. AER v3 can carry Flit logs, L1 PM v2 adds status and Null permits any version nibble. The reader still refuses these two extensions and Null versions other than 0 and 1. ID 0035 has a separate layout and cannot enter the classic VC parser.

The parser column drives the permanent version mask test. A dash rejects every version. All 35 dispatched pairs still require layout, ownership and stability checks. DVSEC can identify a designation before denying it. Tests inject each of the other 1,048,541 pairs into the actual reader on both hosts and fail on any body read or acceptance. This exhausts **ID × version** for an isolated header. Valid and hostile payloads have separate bounded coverage.

For new assignments compare an authorised edition, record version, geometry and possible address decoding, add success and failure tests before accepting more formats, regenerate the table with `verifier_bar.py --rassembler` and check both hosts. An unknown family remains an explicit diagnostic obstacle.

## Légende commune · Shared key

| Famille | FR | EN |
|---|---|---|
| I | Information, état ou mesure | Information, status or measurement |
| T | Trafic et liaison | Traffic and link |
| P | Énergie | Power |
| S | Sécurité ou confinement des fautes | Security or fault containment |
| D | Identités, traductions ou DMA | Identities, translation or DMA |
| Q | Interruptions ou notifications | Interrupts or notifications |
| R | Ressources, cibles ou routes potentielles | Potential resources, targets or routes |
| O | Charge opaque, propriétaire, retirée ou réservée | Opaque, proprietary, retired or reserved |

| Décision | FR | EN |
|---|---|---|
| H | En-tête seul | Header only |
| B | Délimitation, sans exploitation de la fonction | Bound layout without using the feature |
| V | Analyse de trafic VC ou MFVC | VC or MFVC traffic analysis |
| X | Preuve supplémentaire de ressources ou de profil | Additional resource or profile proof |
| F | Refus, même si une enveloppe est identifiable | Deny even when the envelope is identifiable |

Les lettres se cumulent. Aucune décision n'autorise une écriture, une interruption ou un prêt DMA. Tout ID absent est inconnu et refusé.

Families can overlap. No decision grants writes, interrupts or DMA loans. Every unlisted ID is unknown and denied.

[Limites DPC et VSEC](attribution.fr.md) · [DPC and VSEC limits](attribution.en.md)
