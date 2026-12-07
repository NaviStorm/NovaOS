# De la VSEC observée à l'admission VT-d

[English](attribution.en.md) · [Sources et empreintes](references.md) · [37 fonctions](population.md) · [Validation](README.md)

## Refus reproduit

Sur les deux entrées du [Dynabook](../qualifications-demarrage.md), le contrôle SR-IOV de 00:02.0 a pu passer. L'arrêt suivant concerne la configuration PCIe de 00:14.3. Dans d99c9eab, le lecteur refusait les corps propriétaires par principe. Le [rejeu différentiel](../../../boot/preparation-a8/comparer_vsec.py) compile les deux lecteurs et présente les mêmes quatre cas à chacun. L'ancien s'arrête avant toute lecture du corps dans les quatre cas. Le nouveau refuse encore un identifiant inconnu avant le corps, un corps indisponible et une référence vers un autre BAR. Il termine l'inventaire sur la variante documentée, avec deux lectures de trois mots. Cela explique le refus historique. La variante effective du corps sur la machine reste à mesurer.

## Décodage

Les deux premières lignes viennent du relevé. Les trois autres illustrent **uniquement l'injection du banc**. Toutes les valeurs du tableau sont hexadécimales. [Intel 631120-002, §§21.1.42–46](https://cdrdv2-public.intel.com/631120/631120-002.pdf#page=854).

| Offset | Mot | Interprétation |
|---|---|---|
| 164 | 0001000B | VSEC PCIe 000B, version étendue 1, prochain lien nul. |
| 168 | 01400010 | ID Intel 0010 DevIdle, révision interne 0, longueur 014 soit 20 octets incluant les deux en-têtes. Fin exclusive 178. |
| 16C | 00000000 | SW LTR non implémenté. Exiger VALID nul et les bits réservés nuls. L'offset et le BAR sans validité ne désignent rien. |
| 170 | 31800001 | Pointeur DevIdle valide vers BAR0. Extraire les bits 31..20 comme déplacement en octets, ici 318. Ne jamais lire la cible. |
| 174 | 00000800 | Latence de retour sous tension. Échelles 2 et 3 pour 1 et 32 µs. POLV nul signifie moins de 1 µs selon Intel. Autres échelles ou bits réservés refusés. |

DevIdle décrit la mise au repos de la fonction. La latence est informative. Le pointeur désigne une commande MMIO d'alimentation dans une fenêtre existante. Une écriture pourrait changer l'état de la fonction. Le lecteur se limite à la configuration, sans commander le repos, suivre le pointeur, lire la NVM, activer de VF ou accorder un accès DMA. L'absence d'ouverture supplémentaire résulte du profil documenté et de l'inclusion contrôlée dans une exclusion déjà prouvée.

## Conditions cumulatives

1. Le [lecteur commun](../../../boot/preparation-a8/ressources_natives.rs) suit les liens à partir de la racine, même descendants. Il borne les accès à la page de configuration, vérifie version, alignement, absence de cycle et d'intersection des mots occupés. La longueur en octets doit être un multiple de quatre, au moins 8 (12 pour le préfixe DVSEC lu par mots). C'est une restriction conservatrice du lecteur. La longueur entière est réservée avant d'interpréter le corps.
2. Pour 000B, le fournisseur vient de la fonction. Pour 0023, le fournisseur désigné vient du second mot et l'ID des 16 bits bas du troisième. Les deux ont une révision interne sur quatre bits. Un en-tête bien formé seul ne prouve aucun effet. Les DVSEC, y compris les localisateurs CXL, et les VSEC non attribuées restent bloquantes. Aucun corps opaque n'est exploré.
3. Le [profil Intel](../../../boot/preparation-a8/constructeur.rs) exige 8086:A0F0, classe 028000, révision 00, 10 ou 20, PCIe type 0 sans pont, bus 0 D20:F3, entrée unique à 164 atteinte par la chaîne et identité exacte ci-dessus. La position est celle du registre de famille. Aucun nom de PC ni adresse physique ne sélectionne ce profil. Les variantes 00 et 10 sont documentées, sans validation physique. Les trois mots ne sont lus qu'après vérification de la chaîne. Refus si mot illisible, pointeur absent, réservé, mal aligné ou BAR différent.
4. Il faut un titre EFI mémoire unique pour BAR0, 64 bits non préchargeable, 16 Kio alignés, base non nulle identique au registre et traduction CPU identité. Vérifier les additions et l'inclusion du mot complet. Maintenir l'exclusion du BAR entier, tous les contrôles EFI/PI, de ponts, de voisinage et de recouvrement. Le titre EFI historique 603D164000 et la base Windows 7FFFEB8000 relèvent de contextes différents. Aucune n'est injectée en production.
5. Comparer les deux vues, puis les inventaires successifs. Un changement, une disparition ou un retrait non prouvé empêche l'admission. Une égalité échantillonnée ne garantit aucune immobilité entre lectures. Le banc fait varier séparément chaque mot et vérifie aussi la disparition du profil. Le test d'instabilité a révélé six lectures d'un en-tête pour deux attendues. L'ancien passage ACS pouvait repartir sur une chaîne modifiée. ACS, ATS, PRI et PASID utilisent désormais les positions déjà contrôlées. Un changement de lien est refusé avant lecture de la nouvelle cible. Le test interdit même une lecture du numéro de série placé sur ce trajet.

## Parcours et obstacles restants

Les [projections](../../../boot/preparation-a8/rejeu_bar/populations.rs) conservent les deux mots VSEC et les six champs SR-IOV communiqués. Liens non relevés, autres capacités manquantes, corps DevIdle, états de BAR manquants, ressources et réponses nécessaires au parcours complet restent simulés quand absents. Les variantes négatives exercent notamment les bornes, les chevauchements, les profils et les mutations. Le test vérifie le refus sur les deux architectures hôtes.

Le chemin conserve les contrôles de MCFG partielle (167 Mio hors MCFG exclus), du SPI, des BAR, ReBAR, VF BAR, des alias, puis de MCHBAR et des décodeurs voisins. Les accès temporaires restent RO/NX/UC avec retrait vérifié. Dans le modèle, la DRHD par défaut couvrant Ethernet FED91000 est lue en premier, puis FED90000 sur les deux profils et FED84000/FED85000 sur le Dynabook. Chaque unité fournit VER=10, CAP=1234, ECAP=A, GSTS=FSTS=0 injectés. Aucune table héritée suivie. Ces six parcours valident le lecteur. Aucune lecture physique de ces registres n'est attestée ici.

Le chapitre 12 du PCH invite à vérifier les ports racines, notamment ACS, DPC, L1SS et Secondary PCIe. D'autres fonctions ont des descripteurs de veille en capacité conventionnelle 09 (voir notamment les chapitres 9, 11, 19 et 23). Leur disposition peut différer. Le profil CNVi ne les couvre pas. Les chemins Thunderbolt, SSD, lecteur de cartes et 3165 requièrent leurs propres chaînes réelles. ReBAR et SR-IOV gardent leurs contrôles de tailles, versions, index, propriétaires et activation. Tables de télémétrie Intel, plages CXL, Enhanced Allocation, MR-IOV et Alternate Protocol restent refusés lorsque leur effet reste incertain. Les collectes ne contiennent pas une copie exhaustive de toutes les pages étendues. Aucun prochain obstacle physique précis ne peut être déduit. Photographier les mots et le premier refus, sans présumer de sa cause.
