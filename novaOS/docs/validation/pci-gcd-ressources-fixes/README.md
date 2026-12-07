# Ressources PCI fixes et carte GCD du firmware

**Candidat passif x86_64 commun au GE62 6QC et au TECRA A50-J.** L’image contient le diagnostic standard et son secours QR. Taille exacte **4 005 560 320 octets**. SHA-256 intégral `7f6044f8459e74228869566c5a9ebcbaced6ee708c18f0a2e0567514971b1114`. L’exemplaire conservé se trouve dans `OS-archives/pci-gcd-ressources-fixes/novaos-passif-4005560320-7f6044f8.img`, à côté du dépôt. Sa reconstruction depuis les quatre fichiers de démarrage a été comparée octet par octet au fichier exercé par Q35. [Rapport anglais](README.en.md) · [Mesures](qualification.json) · [Empreintes des preuves](SHA256SUMS)

## Ce que les deux PC ont établi

Sur la révision **8d458527**, la MOA a obtenu quatre verdicts terminaux, standard et QR sur chaque PC, avec zéro pilote actif. Le MSI affichait 33 descripteurs EFI, deux DRHD refusées et le contrôle GCD 3. Le Dynabook affichait quatre DRHD refusées et un End Tag seul pour le BAR0 SPI. La cause exacte du R02 physique initial reste ouverte. Les observations du présent candidat proviennent du laboratoire. [Registre physique](../qualifications-demarrage.md) · [Contre-exemple Limine et précédent candidat](../correction-r02-inventaire-pci/README.md)

## MSI — pourquoi le diagnostic s’arrêtait au contrôle 3

Le pont observé est 8086:1910 rév. 07, PCIEXBAR `E0000001`, MCHBAR `FED10001`. Pour atteindre le contrôle 3, le chargeur a trouvé une seule table DXE sous le GUID PI, validé son emplacement lisible, sa signature, sa taille et son CRC. Il a ensuite rejeté l’adresse de `GetMemorySpaceMap` **avant l’appel**. Le statut zéro avait été initialisé par NovaOS. L’écran de cette révision ne contenait ni l’adresse ni le type ni les attributs du descripteur fautif. Ces 33 entrées comptées ne permettent pas de départager les motifs.

Le candidat indique l’adresse de la table, celle du service, le motif précis, le type EFI et les attributs bruts. Il exige une carte courante, des descripteurs à géométrie valide et une seule couverture de l’entrée par une page de code Boot Services ou Runtime Services sans protection RP ni XP. Le motif 17 indique une entrée nulle, 18 une adresse hors carte, 19 une géométrie invalide, 20 un recouvrement, 21 un type inadmissible, 22 RP et 23 XP. Une géométrie invalide peut appartenir à un autre descripteur. Un type affiché `ffffffff` signale l’absence de type observé. La preuve porte sur la déclaration du firmware et la table de services en mode STANDARD.

Le service PI par adresse `GetMemorySpaceDescriptor` constitue le repli. Le chargeur vérifie sa propre entrée dans la même table validée. Il parcourt les intervalles contigus depuis zéro jusqu’à la borne CPUID des adresses physiques, avec un budget de mémoire, puis compare un second parcours, titulaires et attributs inclus. Un trou, un statut d’erreur, une variation ou une couverture plus courte conserve le refus. Le motif local 24 indique que le parcours complet stable n’a pas été établi. La carte ainsi obtenue passe les contrôles PI ordinaires. L’UEFI Loaded Image Protocol indique le type général du code et l’étendue d’une image. L’appartenance à cette étendue ne démontre ni la fonction désignée ni les permissions effectives de la page. Elle n’élargit pas les types admis. EDK II/Q35 fournit un service global utilisable dans cette campagne. Son implantation et ses descripteurs ne se transposent pas au firmware MSI. [Table DXE](https://uefi.org/specs/PI/1.8/V2_UEFI_System_Table.html) · [Services GCD, §7.2.4.5 et §7.2.4.8](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) · [UEFI Loaded Image](https://uefi.org/specs/UEFI/2.10/09_Protocols_EFI_Loaded_Image.html)

## Dynabook — preuve indépendante et exclusion du SPI

Le pont est 8086:9A14 rév. 01, PCIEXBAR `C0000001`, MCHBAR `FEDC0001`. À 00:1f.5 le firmware a remis `79 00` et le BAR0 lu valait `FE010000`. Le descripteur s’achève avant toute ressource mémoire. Intel identifie le SPI intégré 8086:A0A4 des PCH 500 on-package, classe 0C8000, D31:F5, révisions documentées 00/10/20. La collecte Windows du Dynabook indique 20. Intel spécifie un BAR mémoire 32 bits de 4 Kio et le bit Memory Space Enable de PCI Command. La fenêtre Windows FE010000–FE010FFF corrobore la géométrie à un autre instant. [Table des identifiants Intel](https://edc.intel.com/content/www/xl/es/design/ipla/software-development-platforms/client/platforms/tiger-lake-mobile-y/intel-500-series-chipset-family-on-package-platform-controller-hub-datasheet-v/007/device-and-revision-id-table/) · [Intel 631120-002, §7.1.2, 7.1.5 et 7.1.7](https://cdrdv2-public.intel.com/631120/631120-002.pdf) · [Inventaire permanent](../../../tests/fixtures/hardware/dynabook-tecra-a50-j/inventaire.json)

Le profil vérifie l’identité, la classe, la révision, le type d’en-tête et le BDF sur la racine découverte. Il relit deux fois l’identité, la classe/révision, la commande et le BAR. Un End Tag initial de checksum omis ou correct permet de chercher une preuve indépendante. Un descripteur présent et contradictoire entraîne un refus. Le BAR doit donner une base programmée et alignée, un type mémoire 32 bits et un chemin de traduction CPU concordant couvert intégralement par une fenêtre produite de cette racine. Aucune adresse de PC n’est utilisée comme valeur de secours. Le bit de préchargement ne donne aucun droit. La photographie affiche BAR brut, commande, MSE et page CPU. La page reste interdite avec MSE à 0 ou 1. MSE indique l’activation déclarée du décodage PCI. Aucun sondage fonctionnel n’a lieu.

Le mappeur oppose cette exclusion aux lectures ECAM, MCHBAR, DRHD et aux dérogations de lecture xHCI. Il interdit aussi les enveloppes physiques définies pour les segments BIOS E/F et les miroirs du haut des 4 Gio, indépendamment des bits activés dans BIOS Decode Enable. La qualification exerce les bornes et les plages voisines. Le candidat ne lit ni le BAR MMIO SPI, ni BDE, ni la flash. Les accès au contrôleur SPI se limitent à sa configuration PCI par le firmware.

## Inventaire partiel et nouvelle photographie

La remise sépare les identités PCI, le nombre de fonctions entièrement parcourues, les étendues bornées à exclure, les ressources attribuées et les enveloppes dont le propriétaire demeure indéterminé. Les compteurs décrivent la partie déjà parcourue. À la première plage sans borne ou sans traduction prouvée, la partie restante demeure inconnue. En cas d’échec, la photo conserve les faits validés et le premier obstacle. Le noyau ne reçoit aucune annexe lui permettant de mapper une page depuis cet inventaire partiel. Une exclusion bornée et traduite peut laisser progresser l’inventaire et les contrôles des ressources disjointes. Chaque DRHD garde son propre verdict, avec recoupement DMAR, décodeur, EFI/PI et exclusions.

Les deux chemins de refus étaient déjà présents au commit `54de8e43ee099cc20fdbe6fc5f7854439fec94b6`. L’historique identifie l’introduction des contrôles. Il ne date pas la première défaillance OEM. Les fixtures reproduisent le contrôle GCD 3 avec une table de CRC valide et une entrée synthétique XP, ainsi que l’End Tag observé et le BAR SPI non nul. La fixture XP illustre un motif possible sur le MSI. Q35 ne possède pas ce PCH.

## Qualification du candidat

| Vérification nouvelle | Résultat et portée |
|---|---|
| Q35, deux menus, SMP et APIC | Sept démarrages du candidat atteignent le verdict passif. 1/2/4/6/8 vCPU, xAPIC et x2APIC. Standard et QR terminent avec la fragmentation injectée et les identifiants 0/2/4/6. L’ancien noyau reproduit `Occupied` puis R02 avec la même coupure de 4 224 octets. |
| Console et QR | Sept comparaisons de la police 8 × 8, zéro pixel divergent. Pour chacun des deux démarrages QR, 13 pages décodées depuis les images et reconstituées en un rapport de 6 166 octets. |
| Droits CPU et supports | Sur le démarrage standard, lecture indépendante des quatre niveaux de tables, CR0.WP, EFER.NXE et PAT au moment des deux lectures xHCI passives. Pages RO, superviseur, NX, UC puis mapping retiré au verdict. QMP et SHA des supports USB, SATA et NVMe contrôlés. Zéro écriture mesurée depuis le démarrage, aucune E/S bloc supplémentaire entre entrée noyau et verdict. Le firmware a lu le SATA en amont. Captures Ethernet vides. |
| ArmVirt/GICv2 | ELF AArch64 sur CD virtuel dédié, 1/2/4/8 vCPU. Correspondance GIC compilé/exposé, rendez-vous, progression des tâches et stationnement des AP vérifiés. Les magasins originaux des deux architectures ont conservé leurs empreintes et les copies ont été retirées. |
| Hôtes et ABI | Sur Darwin ARM64 et x86_64 sous Rosetta, fixtures EFI en C et 30 tests Rust par architecture. Cas de route absente, révision inconnue, changement de BAR, MSE désactivé, carte GCD instable ou trouée, bornes et conflits de pages. Générateur ABI vérifié et 48 sélecteurs comptés. |
| Limite historique | À 192 Mio, Limine a précédemment épuisé sa mémoire avant l’entrée noyau. Ce cas n’a pas été rejoué ici. Aucune correction du chargeur à 192 Mio n’est revendiquée. |

Le script de reproduction prend un nouveau chemin sous `OS-build/novalogs-usb-physique`, le chemin absolu de l’archive Limine 10.8.5 qualifiée et celui du Python du banc. Il mesure la réserve avant construction, prend les verrous via les bancs et enregistre leurs résultats. [Script de qualification](../../../boot/preparation-a8/qualifier-pci-gcd.sh) · [Dépendances et préparation](../vtd-collecte-decodeurs-physiques/reproduire.md) · [Photo standard](standard.png) · [Photo avec fragmentation et QR](qr_fragment.png)

**Prochain relevé sous décision MOE.** Après vérification intégrale du SHA, photographier les deux entrées sur chacun des deux PC. Sur le MSI relever l’adresse DXE, le type, les attributs, le motif local ou le succès du parcours par adresse. Sur le Dynabook relever BAR0, commande, traduction et exclusion SPI, ou le motif empêchant cette attribution. Conserver les lignes par DRHD, le premier obstacle, le nombre de pilotes et le verdict. La fusion attend les résultats physiques. A8 réseau physique reste fermé.

Pour reproduire la campagne, fournir les deux chemins absolus du banc à la commande ci-dessous. Prévoir 10 Gio de travail en plus de la réserve interne de 30 Gio. La comparaison des images contrôle la génération du disque depuis un même ensemble de fichiers. Les ELF ArmVirt de deux constructions du mandat ont différé. Le banc a donc reconstruit le CD et rejoué les quatre topologies avec l’ELF effectivement référencé dans les preuves finales.

```sh
sh novaOS/boot/preparation-a8/qualifier-pci-gcd.sh \
  "$PWD/../OS-build/novalogs-usb-physique/rejeu-pci-gcd" "$LIMINE_ARCHIVE" "$LAB"
D=novaOS/docs/validation/pci-gcd-ressources-fixes
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/boot/preparation-a8/verifier_photo.py "$D" \
  "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
```

**Conservation.** Le fichier d’image dont le nom contient `7f6044f8` occupe 16,48 Mio alloués sur APFS. Il est conservé pour la relecture physique de ce candidat, jusqu’à son remplacement validé. Dans le même dossier privé, le fichier sans suffixe d’empreinte est un intermédiaire de cette campagne (SHA commençant par `0dcd7bb0`, 16,48 Mio alloués). Le contrôle automatique de l’archive a refusé son écrasement. Seul le fichier suffixé est proposé à la MOE. L’intermédiaire pourra être retiré sur décision explicite.
