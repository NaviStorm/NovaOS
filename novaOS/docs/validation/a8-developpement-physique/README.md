# Candidat Ethernet passif commun au MSI et au Dynabook

**1er décembre 2026.** La même image x86_64 a atteint le verdict passif et l’arrêt local sur Q35 avec Secure Boot actif et inactif. La première instruction du PE, les deux contextes utilisateur, les compteurs SATA et les pixels ont été observés indépendamment. A8 passif et A8 réseau actif restent fermés sur les deux PC. [English](README.en.md) · [Procédures par PC](../../ethernet-physique/admission-passive.md) · [Confinement requis](../../ethernet-physique/admission-reseau.md)

## Image livrée

| Objet | SHA-256 |
|---|---|
| Image brute Kingston, 4 005 560 320 octets | `fc1bbe42a3b14d71c9a4c66056065a439d72555a76f1efe072ebc1ea5b81da58` |
| Référence brute compacte, 71 303 168 octets | `e16202e5e8fe65509b9db590a80100bd91e597f7e9899b1072b4b988d5801c59` |
| Premier EFI, fichier complet | `372dd3c3eb63966c2fa853c8542dd5fdc06e257dbb5273d60fee1fbe9af8473b` |
| Empreinte Authenticode du PE | `6105e61053e93632094bfd1bc89d6bce9e251db3bc928377c9d34e5c4793e473` |
| Noyau avec gestionnaire, catalogue et deux pilotes | `ca836de3e4d12edd6a9b136ad4520b3d49f0a0c3ff2c8c5356358d7341dcdb69` |

Deux constructions indépendantes depuis Limine 10.8.5 et les sources ont produit deux images Kingston identiques par comparaison intégrale. Une troisième reconstruction depuis la référence compacte rejoint les mêmes octets. Les GPT primaire et secondaire, les deux FAT32, le chemin EFI amovible, tous les fichiers de NOVAOS et les 24 emplacements vides de NOVALOGS sont vérifiés. La copie de livraison clairsemée est conservée dans `OS-archives/a8-developpement-physique/novaos-a8-developpement-4005560320.img` à côté du dépôt, jusqu’au remplacement validé de cette candidature. [Image compacte](novaos-developpement-68mio.img.gz) · [Empreintes des preuves](SHA256SUMS)

## Politique et correctifs

| Profil | Confiance et résultat |
|---|---|
| Développement, Secure Boot inactif | Le firmware donne la main sans authentifier le premier EFI. Le chargeur vérifie la configuration et le noyau. Le gestionnaire contrôle la politique, les manifestes Ed25519, les permissions et les ELF des pilotes. L’écran affiche la confiance réduite. Une sélection et une identification Ring 3 réussies autorisent uniquement le verdict passif. |
| Développement, Secure Boot actif | La politique firmware doit admettre le premier EFI. Sous OVMF, une seule empreinte a été ajoutée à `db`; mêmes contrôles internes et même refus d’activation. Un état Secure Boot indéterminé ou un inventaire incohérent entraîne un refus. |
| Distribution de production | Compatibilité Secure Boot obligatoire pour v0.30.0. Admission OEM du PE exact, autorité de production distincte, rotation, révocation et politique de version à qualifier. Certification Microsoft reportée. Le magasin et les clés de laboratoire restent propres à QEMU. |

L’ancien noyau affichait un refus Secure Boot après l’identification réussie d’un pilote en mode inactif. Le verdict distingue maintenant la confiance du chargeur et le succès de l’identification. Un système sans pilote compatible identifié reçoit un refus explicite. Limine 10.8.5 écrivait aussi `LimineLastBootedEntry` sur le chemin d’amorçage automatique malgré `remember_last_entry: no`. L’appel a été retiré du chargeur de cette image. La configuration BLAKE2b lie le noyau entier au PE. Les deux modes vérifient ensuite les mêmes paquets à partir des octets utilisés en Ring 3. [Chargeur](../../../boot/preparation-a8/limine.patch) · [Admission du noyau](../../../kernel/src/admission_a8.rs)

## Observations

| Contrôle | Résultat et portée |
|---|---|
| Q35, TCG, 384 Mio, 1 vCPU, USB xHCI, SATA témoin | Gestionnaire et e1000e 82574L `8086:10d3` exécutés à CPL3. Texte exécutable relu, ELF identique sur les deux démarrages. `8086:100e` classé inconnu. Zéro activation et zéro trame sur les deux NIC. 20 lignes de pixels vérifiées en mode actif, 21 en mode inactif. HLT, WP et NXE observés. |
| Stockage et PCI | Six lectures SATA, 4 608 octets, avant l’entrée EFI. De l’entrée à HLT, zéro lecture, écriture ou FLUSH supplémentaire. Empreinte du témoin conservée. Deux écritures PCI COMMAND xHCI dans ExitBootServices, valeur 7 sur 7. Traductions VT-d inactives sur ce profil. L’attribution au rappel firmware détaillée précédemment et les 58 lectures du repli après rejet restent des observations Q35. [Attribution historique](../a8-diagnostic-final/README.md) |
| Flash | À l’entrée du PE de la VM active, OVMF avait déjà créé `certdb=04000000` et `VendorKeysNv=01`. La copie inactive contenait déjà ces valeurs. Dans les deux profils, PK, KEK, db et dbx sont restés dans leur état autorisé. Le point d’arrêt à l’adresse de SetVariable a compté zéro appel de l’entrée EFI à HLT. Les magasins entiers sont identiques à l’entrée et après l’arrêt pour chaque profil. |
| Hôtes et non-régression | Sur Darwin ARM64 et Rosetta x86_64, 11 tests de pilotes, 12 de catalogue/console, 3 de remise et 5 de capacités par architecture. Relecture VT-d sur 3 contextes et 4 feuilles et IRQ sur 8 instantanés. Neuf tests du registre ABI, 48 sélecteurs conservés. Douze tests Python des gardes. ArmVirt, relecture du même invité historique et de sa capture, 20 trames vers le pair, 32 en retour, volume préservé. Aucun redémarrage ArmVirt pour ce changement propre au chargeur x86_64. |
| Machines physiques | Les contrôleurs ALX E2400 et Intel I219-V13 ont des tests de sélection sur hôte. Leur exécution sur le matériel, le PHY, les IRQ, la protection DMA et les E/S internes restent à mesurer par machine. La même unité VT-d peut desservir NIC et SATA. Exiger les propriétaires, groupes, alias, exclusions de pages, routes IRQ, drainage, invalidation confirmée et révocation indépendante avant toute activation. Toute ressource incertaine reste en quarantaine. |

Le premier passage inactif, avec un PE intermédiaire, a révélé l’écriture de Limine et deux créations authentifiées par OVMF. Il reste classé comme contre-exemple à la politique alors en vigueur. L’accord ultérieur limite ces deux initialisations à leurs valeurs, GUID et attributs précis. Dans la copie réutilisée, l’ancienne variable Limine a été conservée à l’identique. En mode actif, elle est absente. Une première tentative d’observation du PE corrigé en mode inactif a manqué son adresse de chargement sur la copie réutilisée. Le parcours complet a été mesuré sur la même copie au point d’entrée corrigé. Les deux copies ont été supprimées après vérification des originaux, des enregistrements persistants et de l’absence de lecteurs. La confirmation vaut pour ce firmware et ces démarrages. [Contre-exemples](contre-exemples.json) · [Copie active](admission-active.json) · [Actif](actif.json) · [Inactif](inactif.json) · [Retrait](fin-magasins.json) · [Initialisation EDK II](https://github.com/tianocore/edk2/blob/edk2-stable202408/SecurityPkg/Library/AuthVariableLib/AuthVariableLib.c)

Une mutation d’un octet de la section exécutable du PE final a aussi été vérifiée hors ligne. Son empreinte diffère de l’unique ajout et le PE est dépourvu de signature intégrée. Le rejet firmware d’un PE altéré a été observé sur le candidat précédent. [Mutation du PE final](mutation-pe-hors-ligne.json)

## Reproduction hors ligne

Depuis la racine du dépôt, fournir un chemin neuf sous OS-build et le fichier de police font8x8 0.3.1. La reconstruction utilise uniquement des fichiers ordinaires. Le banc Q35 requiert deux décisions de magasin ponctuelles et les accords d’exécution correspondants, une banque par profil, un répertoire privé et le verrou commun. Les constructeurs ne délivrent pas ces accords. [Banc](../../../boot/preparation-a8/developpement.py) · [Construction](../../../boot/preparation-a8/candidat.py)

```sh
(cd novaOS/docs/validation/a8-developpement-physique && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/boot/preparation-a8/geometrie.py --developpement --octets 4005560320 ../OS-build/candidat-neuf.img
python3 -B novaOS/boot/preparation-a8/relire_developpement.py --police "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
python3 -B novaOS/boot/preparation-a8/relire_final.py
```

La MOE recommande l’examen du dossier passif MSI, puis du dossier Dynabook avec la même image. Chaque essai nécessite ses autorisations propres. La clôture de v0.25.0 exige une qualification Ethernet effective sur les deux ordinateurs.
