# Rejeu des descripteurs PCI réels · 2 décembre 2026

**Décision demandée à la MOE.** Accepter les deux corrections d’interprétation et la correction du délai du canal optique. Le nouveau candidat commun reste passif. Une collecte complète et une preuve indépendante de propriété demeurent nécessaires avant toute attribution physique. [English](README.en.md) · [Reproduction et opérateur](reproduire.md)

## Résultats physiques et limites

L’image utilisée par la MOA portait le SHA-256 `8f4cdc1adb67b98208c2fe38527bdcadb2b90830e24187b769d414e99de02a94`. Les identités de modèle dans les deux en-têtes concordent. Les originaux privés ont été hachés avant et après lecture. Vision a parcouru toute la durée à intervalles de 0,4 s. Une seconde extraction FFmpeg à 8 images/s a relu les deux dernières secondes du MSI et les dix-neuf dernières du Dynabook. La MOA confirme qu’il n’existe pas de suite à ces films.

| Mesure | MSI GE62 6QC | Dynabook TECRA A50-J |
|---|---:|---:|
| Durée, taille vidéo en octets | 42,305 s · 339 002 822 | 83,912 s · 678 449 630 |
| Lectures QR, doublons compris | 101 | 305 |
| Pages distinctes / annoncées | 17/25 | 23/30 |
| Octets reconstitués / annoncés | 8 160/12 000 | 11 040/14 266 |
| TLV complets puis octets du TLV interrompu | 327 + 10 octets | 483 + 12 octets |
| Listes complètes, premier refus inclus | 54 | 82 |
| Fonctions intégralement rejouées / annoncées | 10/16 | 16/21 |
| Dernière fonction commencée, exclue du verdict | 0000:00:1c.3 | 0000:00:1f.0 |

Dans les deux en-têtes le bit de dépassement du budget est nul. L’intégrité du **préfixe** a été mesurée. La fin de chaque flux et son empreinte intégrale restent invérifiables. Les fichiers privés portent les noms `prefixe.bin` et `prefixe.json`. Le collecteur strict continue de refuser un fichier incomplet.

| SHA-256 | MSI | Dynabook |
|---|---|---|
| Film original | `564c27c0735f4721eb8c7a11b4398f6d267cbb73c847a68c26634a68f130fc2f` | `0576d4b84b0d9a964fad4eb1f764494d2080628d4d0a2d928ca9f61267f77d3e` |
| Préfixe mesuré | `c40071b0d0d107c6951316f303acbf182dc729d97973755b298f3ac270887f42` | `2081860ed30bbb5fabd46046d0e43715d3dedd35c313d2f00e924f064ac7d610` |
| Flux entier, valeur annoncée par les QR | `d787ee2cf144a30f9a57c6dafd583980c6f2fffdfd9cf863e55f2be0439cc97c` | `666f160e7592a27e3c9465b2492571d3cbd0bde300372b72c382dd5d82e51eeb` |

## Causes reproduites et contrôles conservés

**MSI.** La quatrième entrée de Configuration() est un QWord mémoire de 46 octets. L’en-tête est `8a 2b 00 00 00 00`, suivi du u64 petit-boutiste 64, puis de quatre u64 nuls (minimum, maximum, translation, longueur). La cinquième diffère par l’attribut 06h. L’ancienne vérification renvoyait la cause 5 sur une longueur nulle avant de parvenir à la vraie fenêtre de bus 0–3. La nouvelle règle reconnaît exclusivement cette classe de fenêtre racine vacante (largeur 32 ou 64, attribut 0 ou 6). Elle ne publie aucune étendue. Les fenêtres mémoire non vides et les BAR continuent à exclure leurs plages. Une racine privée de plage de bus demeure refusée.

**Dynabook.** Le premier refus enregistré dans ce démarrage est l’étape 16, détail 0010h, BDF 0000:00:00.0. EFI_SUCCESS accompagne les deux seuls octets `79 00`, End Tag sans somme obligatoire. L’ancien lecteur réclamait une ressource mémoire dans toute liste BAR réussie. Le nouveau vérifie le DWORD PCI lu et la liste ensemble. Un BAR entièrement nul et une liste constituée d’un End Tag valide ne publient aucune adresse. Un BAR non nul avec la même réponse, une somme incorrecte ou une lecture PCI indéterminée restent refusés. Prise isolément sans registre, la liste rend toujours la cause 8.

Le rejeu indépendant du GPU 0000:00:02.0 reproduit **également** l’ancien refus à l’index BAR 3, offset PCI 24h. Les deux vrais BAR 64 bits, dont la première base 603c000000h, passent leurs contrôles de taille et d’adresse. Ce résultat explique la forme relevée au GPU dans l’essai antérieur. Son ordre d’énumération et ses octets exacts restent inconnus. Le démarrage filmé n’a pas signalé le GPU comme premier périphérique en défaut.

Les mêmes fonctions C que dans le premier EFI ont été compilées avant et après correction. Le rejeu contextualise chaque appel avec sa racine, son BDF, les seize DWORD et les réponses EFI effectivement présentes. Les différents index d’un BAR 64 bits et de ses DWORD restent distincts. Les 53 et 81 appels disponibles ont un statut EFI nul. Sur les fonctions complètes, les fenêtres, les tailles, les translations (toutes nulles dans ces listes), les routes racine et les exclusions sont compatibles après correction. Sur le MSI, 18 entrées et 19 paires de plages mémoire imbriquées sont observées. Sur le Dynabook, 24 entrées et 22 paires. Chaque recouvrement observé a un lien parent/enfant dans la topologie visible. La suite manquante pourrait révéler un autre parent ou un alias.

Les deux MCFG des inventaires Windows ont été relues séparément avec vérification de leur empreinte et de leur checksum ACPI. MSI E0000000h, bus 0–255. Dynabook C0000000h, bus 0–88. Ces intervalles sont contenus dans leurs PCIEXBAR activés de 256 Mio. Les fenêtres racine des protocoles UEFI décrivent respectivement les bus 0–3 et 0–88. La comparaison des exclusions visibles avec ECAM et avec la première page de chacune des 2 et 4 DRHD ne révèle aucun chevauchement. Elle ne prouve ni la complétude des exclusions, ni la propriété GCD/PI, ni la permission de lecture native. Dernière mesure physique conservée pour les DRHD lisibles : 0/2 et 0/4. [MCFG](../vtd-ressources-console/mcfg.json) · [Registre physique](../qualifications-demarrage.md)

## Comparaison des implémentations

UEFI distingue les descripteurs d’adresse renvoyés par les deux protocoles PCI et les valeurs de configuration du périphérique. Le texte de GetBarAttributes décrit une ou plusieurs ressources avec un End Tag. L’acceptation d’une liste vide est une tolérance bornée par la lecture indépendante du BAR. ACPI distingue ressources courantes, possibilités et contraintes d’allocation. [UEFI 2.11 §§14.2.18 et 14.4.18](https://uefi.org/specs/UEFI/2.11/14_Protocols_PCI_Bus_Support.html) · [ACPI 6.6 §6.4](https://uefi.org/specs/ACPI/6.6/06_Device_Configuration.html)

Linux (`97d73c8251226cf27cc6656b4c542869bb8c69fa`, GPL-2.0, arbre local en lecture seule) sépare l’interprétation des ressources ACPI et la découverte PCI. FreeBSD releng/14.3 filtre des longueurs nulles dans son parcours ACPI. EDK II stable202411 construit des descripteurs pour les BAR et les fenêtres racine avec des conventions différentes pour le champ maximum. Ces exemples éclairent le codage des champs, sans donner de propriété physique à NovaOS. Les correctifs MIT sont propres au projet. [Linux ACPI](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/acpi/resource.c#L207) · [Linux PCI](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/probe.c#L201) · [FreeBSD](https://github.com/freebsd/freebsd-src/blob/57f378aacdc129c20479543617cf670626766919/sys/dev/acpica/acpi_resource.c#L229) · [Comparaison EDK II, BSD et licences](../vtd-normalisation-ressources/references.md)

## Défaut supplémentaire du canal QR

L’ancien export affiche chaque page durant deux secondes avant de demander le stationnement des AP. Le délai SMP de 45 secondes continue à courir à l’étape Online. Sur la même topologie Q35 à quatre vCPU, deux racines et 32 pages, le candidat intermédiaire atteint la page 22 puis déclenche R05, étape 5. Le correctif termine et vérifie le stationnement avant la présentation, puis renouvelle le délai uniquement après le rendu effectif de chaque page. Les délais de stationnement et de détection d’absence de progression demeurent actifs. L’ordre est vérifié sur l’image définitive jusqu’au verdict, avec quatre CPU arrêtés et 32 pages décodées depuis les pixels, identiques aux 14 968 octets acquis en RAM (SHA-256 `64d121956f7781fca216ff7b2a8fd815eadf698e051f4034da87806bf46b5f46`). Sur le Dynabook, la page 23 persiste jusqu’à la fin du film. Le film ne contient aucun R05 lisible. Le lien avec le défaut reproduit en laboratoire reste une hypothèse physique.

## Qualification et limites

- ARM64 Darwin et x86_64 Rosetta : fixtures EFI/BAR, 8 contrôles GOP, 8 tests de remise, 8 MMIO et le rendu console sur chaque hôte. ASan/UBSan ARM64 sur le parseur et les protocoles simulés. Cinq tests Python de transport et de troncature. Le registre conserve 48 sélecteurs.
- Q35 sur le PE final : menu par défaut sans seconde passe de collecte, APIC non contigus 0,1,2,4,5,6, lecture ECAM native. Choix QR réel au clavier émulé, quatre vCPU avec SMT, deux racines, refus ECAM attendu et 32 QR complets. Démarrage EFI distinct en x2APIC, aucun appel SetVariable observé, zéro E/S SATA supplémentaire de l’entrée EFI à HLT. OVMF avait déjà effectué six lectures SATA (4 608 octets) avant cette entrée. Deux écritures PCI de même valeur sur xHCI restent visibles dans la trace firmware. Secure Boot inactif.
- Sur le premier build de contrôle, le témoin Q35 à quatre CPU a confronté VER, CAP, ECAP, GSTS, FSTS et pointeurs applicables à un lecteur indépendant. La provenance FlatView du témoin n’est pas incluse dans l’image physique. Onze démarrages contrôlés sur les deux campagnes successives, deux copies 5M retirées et originaux vérifiés.
- La remise VT-d multi-domaines, la protection des pages et les échanges ICMPv4 sur 82574L avec nsh et netctl relèvent des qualifications historiques. Aucun échange actif ni essai ArmVirt, Secure Boot actif ou physique dans cette campagne. [VT-d multi-domaines](../vtd-multidomaines-physiques/README.md) · [Témoin réseau et console](../vtd-ressources-console/README.md) · [Preuves Q35](preuves-q35.zip)

Image finale de 4 005 560 320 octets, SHA-256 `c1f699460c04dcf08ce728532286f43fff9b9577ec4feb8b399cee04f230bd85`. Les deux constructions de l’ESP concordent. La reconstruction depuis l’image compacte a été comparée sur toute la géométrie à celle exécutée sous Q35. Aucun droit d’écriture native sur NOVALOGS ni d’activation Ethernet physique.
