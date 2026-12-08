# NovaOS v0.25.0 · Phase 6B.1 · Calibrage APIC et portabilité SMP

**Candidat QEMU qualifié à 1, 2, 4, 6, 8 et 16 CPU sur Q35.** Le même retrait expérimental de l’IRQ0 fait échouer l’image 6B et laisse l’image 6B.1 terminer. **Dynabook : cause physique encore indéterminée.** La MOA doit autoriser séparément tout nouvel essai A8.

| Élément livré | Identification |
|---|---|
| Base de développement | `a7d72ffc7c3946b9ee9988a356b514dbc044dcd8`, branche `codex/live-noyau-phase6b1` |
| Image Live x86_64, 4 005 560 320 octets | `2739e8719378720af51f764e9b5b4191276689c25dc1214e38c90b611a198b62` |
| Premier PE EFI | `403370b0b652a3e57baa6d532059704f4ea4ab8136ed74ebe0a7b8f735537fcf` |
| Noyau ELF du support | `fdf421fb697a22811ac8f720a80f273f2ccd53bcf9dcd1f2de5b05328d5091ba` |
| Témoin distinct de pannes | `17df2d1921d90d23da9862a9d8f7bc322c90269b9ac863c69373cc59ff54335d` |
| Conservation | Image brute dans le répertoire durable `OS-worktrees/archives-live-noyau-phase6b1/novaos-live-x86_64.img`, hors de tout répertoire de compilation. Image compressée et preuves versionnées dans le [dossier de validation](validation/live-noyau-6b1). |

Deux constructions dans des répertoires neufs ont produit la même image. Comparaison octet par octet entre la reproduction et la copie brute durable. Vérification indépendante des deux GPT, des deux FAT32, de la liste des fichiers de NOVAOS et des 24 emplacements vierges de NOVALOGS. Les images 6A et 6B ont été relues intégralement et leurs SHA-256 historiques confirmés.

## Observation physique du 28 novembre 2026

Sur le Dynabook de modèle non confirmé, la MOA a observé sur **6B** les jalons entrée noyau, mémoire initialisée, ordonnanceur actif, puis **R05, étape Calibrage APIC**. Huit CPU découverts, un seul démarré et entré dans l’ordonnanceur, masques 0000/0000. Identités APIC dans l’ordre affiché : 0, 2, 4, 6, 1, 3, 5, 7. Extinction manuelle et retour à Windows confirmés. SHA-256 source vérifié ; confirmation explicite de la relecture intégrale après écriture encore attendue. Le correctif de la sonde limitée à quatre CPU en 6A est déjà présent en 6B. [Registre des observations physiques](validation/qualifications-demarrage.md)

## Défaut démontré et modification

Sur 6B le BSP arme le décompteur LAPIC masqué au diviseur 16, puis attend huit incréments du temps de l’ordonnanceur. Ces incréments dépendent des IRQ du PIT0 livrées via le PIC. Le compteur LAPIC peut progresser sans que cette attente termine. Le point de départ peut aussi tomber entre deux fronts de la référence. Le test A/B emploie les deux images de livraison d’origine. Un point d’observation externe arrête le BSP au passage à l’étape 3, puis QEMU fait passer le seul bit IRQ0 du masque maître de 0 à 1 (0xFE → 0xFF) à deux vCPU.

| Même intervention du banc | Dernière étape | CPU démarrés / planifiés | Rendez-vous / fin | Verdict |
|---|---|---|---|---|
| Noyau 6B | 3, calibrage APIC | 1 / 1 | 0 / 0 | R05 |
| Noyau 6B.1 | 15, terminé | 2 / 2 | 3 / 3 | R00 |

La visibilité du troisième jalon physique n’identifie ni la route PIT/IRQ0 réelle, ni le mode ou la fréquence du LAPIC du Dynabook. Restaient aussi possibles un refus de configuration, une référence absente/immobile, un décompteur local arrêté ou une IRQ locale bloquée. Le nouveau panneau permet de les séparer si le BSP, le framebuffer et le chemin de refus restent utilisables.

Le profil Live 6B.1 vérifie CPUID, IA32_APIC_BASE et le mode rendu par Limine avant d’utiliser xAPIC MMIO non caché ou x2APIC MSR. Il vérifie l’identité du BSP, la portée des destinations, la priorité TPR et le diviseur. Il mesure deux fenêtres indépendantes des ticks logiciels et exige un accord des deux estimations à 1/16 près. Cette tolérance de cohérence constitue un critère de refus ; elle ne fournit aucune fréquence de substitution. Le BSP programme ensuite une interruption LAPIC périodique 0xE0 à la cadence de l’ordonnanceur (250 Hz nominalement), observe deux entrées dans le gestionnaire qui acquitte le LAPIC, puis libère les AP. IRQ0 reste masquée pendant cette transition, une livraison ancienne du PIC reçoit son EOI sans double comptage du temps.

| Source | Critère d’usage et niveau de preuve |
|---|---|
| TSC architectural | Le TSC invariant et un triplet CPUID.15H dénominateur/numérateur/cristal non nul sont nécessaires. Les conversions utilisent un intermédiaire large avec contrôle du résultat. Un TSC annoncé à fréquence connue sert de référence au décompteur LAPIC ; deux mesures contrôlent leur progression. Calculs positifs, entrées nulles et débordements testés sur Darwin ARM64 et Rosetta. Les profils QEMU mesurés n’ont pas livré ce triplet utilisable. Chemin CPUID.15H de bout en bout encore à qualifier sur une plateforme qui l’annonce. |
| PIT0 interrogé | Le canal déjà détenu est programmé en mode 0. La lecture de statut distingue chargement et expiration, le latch donne le compte ; une fenêtre ambiguë est refusée. Fréquence de référence **nominale** 1 193 182 Hz ; les fréquences du TSC et du LAPIC sont **mesurées par rapport à elle**. Source des six démarrages candidats. |
| RTC CMOS | Le seul témoin QEMU autorisé pour ce cas fait stagner la lecture PIT et emploie deux intervalles entre secondes CMOS, avec contrôles de validité et de progression. R00 après A02 mémorisé. La politique NMI héritée du port sélecteur 0x70 reste indéterminée sur PC ordinaire ; le candidat se limite donc à TSC.15H et PIT0. |
| HPET, base MHz et TSC Deadline | Une table HPET ne garantit ni l’autorité d’accès aux registres, ni un compteur activé. Sa mise en service ouvrirait un chemin matériel supplémentaire. CPUID.16H est une indication nominale de fréquence du processeur ; elle ne donne pas la fréquence LAPIC. La capacité Deadline est relevée ; ce profil utilise le décompteur périodique. |

Ces choix concernent le diagnostic Live x86_64. Les profils ordinaires et les archives historiques conservent leur chemin d’origine. [Manuel Intel, CPUID et APIC](https://cdrdv2-public.intel.com/868137/325462-089-sdm-vol-1-2abcd-3abcd-4.pdf) · [Intel, sélecteur RTC/NMI](https://cdrdv2-public.intel.com/631120/631120-002.pdf) · [Code du calibrage](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/arch/x86_64/lapic/calibrage.rs)

## Lecture de l’écran

Relever le mode et le masque `caps` en hexadécimal. Les bits 0 à 7 indiquent respectivement APIC, x2APIC, MSR, TSC, TSC invariant, TSC Deadline, triplet 0x15 exploitable et indication nominale 0x16. La ligne de référence identifie sa source, sa fréquence et l’étape. Les lignes suivantes donnent les comptes initial/final du LAPIC, les deux relevés de référence, la fréquence LAPIC ramenée **avant** diviseur 16, la fréquence TSC estimée, la durée de mesure et le nombre d’IRQ constatées au dernier dessin. L’attente affiche les cycles bruts et sa conversion en microsecondes une fois l’étalonnage validé. Avant validation, une conversion à zéro a valeur indéterminée. Le journal RAM retient également le dernier échec de référence avant un repli.

| Code visible sous R05 | Signification | Preuve QEMU |
|---|---|---|
| A01 | Source indisponible | Cas synthétique du témoin qui force le refus avant la sélection d’une référence. |
| A02 | Référence immobile | Lecture PIT figée, LAPIC distinct. |
| A03 | Décompteur LAPIC immobile | Compteur matériel du modèle armé à zéro, début et fin à zéro. |
| A04 | Fréquences incohérentes | Diviseur du modèle modifié à 32 pendant le second échantillon, confirmé par le moniteur. |
| A05 | Interruption locale non reçue | LVT périodique masquée dans le modèle. Zéro IRQ, attente d’environ 500 ms mesurée. |
| A06 | Délai de lecture expiré | Budget de scrutations réduit, compteur de référence progressant sans atteindre l’intervalle demandé. |
| A07 | Configuration incompatible | Branche de refus de configuration injectée avant accès au timer ; aucun MSR du modèle altéré pour ce cas. |

Les boucles antérieures à l’étalonnage disposent d’un budget fini de lectures et de cycles bruts. La mesure de deux échantillons prend environ 40 ms avec PIT ; elle n’inclut pas le dessin du panneau. Le panneau conserve le dernier état si le BSP cesse toute exécution. Un accès MMIO qui ne revient pas, une double faute ou une surface inutilisable peuvent empêcher tout nouvel affichage.

## Relevé physique reçu en phase 6C

Le 28 novembre 2026, la MOA a confirmé le verdict OK sur Dynabook à huit CPU par le chemin TSC.15H. Le registre conserve les valeurs relevées et la portée de l’essai. La MOA a depuis confirmé le parcours PIT0 sur le MSI GE62 6QC à quatre CPU et le retour à Windows le même jour. L’identité de la clé de cet essai MSI reste à consigner. [Registre physique](validation/qualifications-demarrage.md)

## Qualification du candidat

QEMU Q35/TCG, OVMF standard en mode Secure Boot inactif ; image USB en lecture seule. Le firmware Homebrew est celui de 6B pour 1–8 CPU, le firmware distribué avec UTM est celui de 6B à 16 CPU. Le processus reste QEMU. L’observateur s’arrête à la première instruction EFI et à `nova_start`, relève MADT et réponse Limine, contrôles WP/NXE et tables de pages, identités QOM, registres, progression utilisateur, piles terminales, compteurs du disque SATA et scanout. Il recalcule la fréquence à partir des compteurs et compare au diviseur, au LVT et à la recharge lus directement dans le LAPIC émulé.

| vCPU | RAM (Mio) et topologie | Hz LAPIC calculés | Deux IRQ observées après armement (µs) | Cadres libres de 4 Kio | Tas occupé (octets) |
|---:|---|---:|---:|---:|---:|
| 1 | 256, xAPIC | 1 000 026 819 | 8 818 | 41 962 | 9 248 |
| 2 | 384, deux cœurs, xAPIC | 999 684 919 | 8 808 | 74 610 | 74 784 |
| 4 | 512, SMT, x2APIC | 1 000 208 770 | 8 795 | 107 234 | 205 856 |
| 6 | 512, deux sockets, ID 0,1,2,4,5,6 | 999 443 041 | 8 825 | 107 150 | 336 928 |
| 8 | 512, quatre cœurs SMT, xAPIC | 998 656 516 | 8 866 | 107 068 | 468 000 |
| 16 | 1 024, huit cœurs SMT, xAPIC | 1 001 172 843 | 9 031 | 258 040 | 992 288 |

Six R00 sur le candidat. Sur l’ELF de pannes, sept refus bornés A01–A07 et deux R00 (repli RTC, BSP privé d’IRQ0 depuis l’initialisation du timer). Les 15 captures terminales de 1 280 × 800 ont été contre-lues sur les 374 784 pixels du panneau et sur sa stabilité. Les CPU pris en charge sont à l’arrêt local, IF masqué, chacun sur sa pile. Lors d’un refus précoce, les AP restent dans Limine. QMP et traces de périphériques mesurent **zéro opération SATA entre l’entrée EFI et l’arrêt** ; les lectures antérieures du firmware restent visibles dans les deux relevés. Aucun démarrage de pilote réseau ou stockage, nouvelle autorisation DMA ou écriture dans NOVALOGS.

Les six régressions SMP des noyaux ordinaires AArch64 et x86_64 réussissent à 1, 2 et 4 vCPU par ISA. Neuf tests du registre ABI et contrôle de génération réussis, 48 sélecteurs. Les archives sont relues en ARM64 natif et x86_64 sous Rosetta. Aucune exécution de 6B.1 sur matériel physique. Fréquences et temps du modèle TCG ne prédisent ni la fréquence du Dynabook, ni son comportement énergétique.

## Coût mémoire

Les pages contrôlées du noyau passent de 1 371 en 6B à **1 373** en 6B.1 (+8 Kio). Il y a 222 pages de code RO/X, 1 132 de constantes RO/NX, une de requêtes RO/NX et 18 de données RW/NX. Le tas au point de mesure reste identique à 6B sur les six cellules. Les cadres libres diminuent de quatre à un CPU, de deux dans les cinq autres profils.

| Poste | Mesure et périmètre |
|---|---|
| État fixe SMP, LAPIC, journal de calibrage et garde globale | 688 octets de symboles B/D comptés dans l’ELF, dont 144 octets de relevés et 8 octets de comptage des IRQ. La garde utilise deux mots de 8 octets. |
| BSP et observation | 32 976 octets de tables BSP (dont deux IST de 16 Kio), IDT 4 096, 128 octets de pointeurs aux tables, profilage CPU 2 048. Ces objets distincts et le Core de 25 400 octets portent le sous-total statique recensé à 65 336 octets. Ce périmètre exclut alignements inter-symboles, code, autres sondes et mémoire dynamique. |
| Ordonnanceur | Core inclut la file Ready de 272 octets et 128 octets de CPU courants. Le Vec détient séparément 32 emplacements × 208 = 6 656 octets de charge utile. Chaque TCB possède un masque d’affinité de 8 octets inclus dans son slot. |
| Masques et synchronisation | ONLINE/ACK du noyau : 8 octets chacun ; ACK TLB : 16 × 8 ; compteurs de progression 6B : 5 × 8. Ces objets sont déjà compris dans le sous-total correspondant. Un futur ensemble de 1 024 CPU occupe 128 octets de bits avant métadonnées. |
| Coût par CPU ajouté | Une pile idle de 64 Kio mappés et 8 Kio de garde virtuelle. Les tables x86 d’un AP demandent 32 976 octets utiles. Le tas mesuré croît de 65 536 octets par AP, allocation de ces tables incluse. À RAM identique de 512 Mio, perte mesurée de 84 cadres de 4 à 6 CPU, puis 82 de 6 à 8. Cela représente 168 puis 164 Kio par CPU en incluant le reste du noyau et les tables. |

Les mesures à un et quatre CPU restent les références pour la faible empreinte. Le noyau réserve encore des structures pour 16 CPU et 32 tâches. Une extrapolation linéaire du banc actuel ne donne pas le dimensionnement du futur ordonnanceur NUMA. [Détail des symboles et mesures](validation/live-noyau-6b1/memoire.json) · [Audit par mécanisme](audit-cpu-6b1.md)

## Conservation et bilan disque

Le répertoire de compilation privé comptait **1 371 128 Kio de blocs alloués** (1,31 Gio), pour zéro après retrait. Sur le volume du Mac, l’espace immédiatement disponible est passé de **74,05 à 74,58 Gio**, soit +542,28 Mio observés. APFS, les clones et les variations simultanées du volume empêchent d’attribuer au nettoyage un gain égal à la somme des tailles logiques. Les relevés de campagne sont restés au-dessus de la réserve de 30 Gio. Le fichier candidat de 4 005 560 320 octets occupait 17 152 blocs de 512 octets lors de sa vérification.

La copie brute durable, l’ELF symbolisé du candidat, le témoin de pannes compressé, les journaux de contre-lecture hôte et le reçu de clôture sont conservés hors du temporaire. Les preuves publiées ont été vérifiées avant retrait des sorties privées. Les deux anciennes images et leurs archives ont été préservées.

## Architecture et admission

L’exigence pré-stable est **au moins 1 024 CPU logiques**, avec paliers de qualification et évolutions au-delà. Le placement hétérogène doit respecter ISA, contexte, affinité, caches, NUMA, charge et priorité avant de choisir performance, équilibre ou économie. Le même principe d’extensibilité s’applique à toute ressource NovaOS/NovaFS. Les deux architectures d’exécution sont exclusivement x86_64 et AArch64 ; les PC x86_64 démarrent par UEFI. Le BIOS Legacy et les processeurs x86 32 bits restent hors support. La compatibilité ne reçoit aucun seuil arbitraire d’année. Les standards matériels modernes sont prioritaires. [Feuille de route](reconciliation-v0300/cpu-prestable.md) · [Principes permanents](principes-extensibilite.md)

## Prochain essai physique, soumis à une nouvelle autorisation MOA

1. Désigner machine, unique essai, opérateur et Kingston de 4 005 560 320 octets. Recueillir l’accord sur les risques STANDARD, notamment DMA antérieur non attesté, lectures de firmware et éventuel repli Windows. Conserver les moyens de sauvegarde et récupération Windows déjà convenus.
2. Comparer la taille et le SHA-256 source ci-dessus. Toute préparation ultérieure de la clé exige l’autorisation correspondante et une relecture **intégrale** de la clé après écriture. Une empreinte du fichier seul ne valide pas le support. Un désaccord impose l’abandon.
3. Conserver le mode Secure Boot convenu pour cette image, le menu UEFI ponctuel et la politique de la MOA. Photographier uniquement le panneau, sans identifiant privé. Relever mode, capacités, source, valeurs A/B, fréquences, délais, Axx/Rxx, liste d’ID, CPU planifiés et masques de rendez-vous.
4. R00 témoigne du scénario diagnostiqué. En cas de refus, d’écran figé ou de jalon absent, relever la dernière étape et le temps observé ; arrêter localement selon la procédure convenue et vérifier le retour volontaire à Windows. Une réussite Windows ne prouve pas l’absence d’E/S internes pendant le démarrage. Toute répétition requiert un mandat.

[Reproduction du banc](../boot/live-6b/phase-6b1.md) · [Empreintes de livraison](validation/live-noyau-6b1/SHA256SUMS)
