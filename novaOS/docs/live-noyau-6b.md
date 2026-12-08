# NovaOS v0.25.0 · Phase 6B · Portabilité du diagnostic SMP

**Candidat générique x86_64 qualifié sous QEMU de 1 à 16 vCPU.** Sur le matériel physique, la MOA a observé le verdict complet de **6A** sur le MSI et trois jalons sur le Dynabook. Le défaut de la sonde 6A à huit CPU est reproductible. La cause du blocage physique reste ouverte. A8 est fermé pour tout nouvel essai. [Registre physique](validation/qualifications-demarrage.md)

## Provenance et candidat exact

La base 6A est `9445077fe45a4f7534eec34f72352740e8ae0aed`. Le point de suspension `e46348174a2fb0c28c5f38b1c38b40bec6663b07` conserve le premier correctif et les résultats intermédiaires. Le candidat final conserve aussi la borne de cinq secondes du rendez-vous sur les noyaux ordinaires. Deux constructions indépendantes dans deux répertoires libres ont donné la même image, comparée intégralement avec `cmp`. Les reconstructions après ajout puis isolement de l’injection dédiée à l’ordonnanceur ont confirmé l’identité du candidat distribuable. La contre-lecture a vérifié l’ELF et les fichiers présents dans la FAT, les deux GPT et les 24 emplacements de journal vierges. [Point de suspension](phase-6b-pause.md) · [Reproduction](../boot/live-6b/README.md)

| Objet | Taille | SHA-256 |
|---|---:|---|
| Image brute pour la Kingston | 4 005 560 320 octets | `e687c26d8eaef6f21f4588b75720f4e76086504847daa572dbda9a75e92c3cd0` |
| Premier EFI | 241 664 octets | `c783f805531994ea0b51a12bc4ce6e403282a318386cc2c7c4b35f41512446e9` |
| Noyau ELF du candidat | 5 581 080 octets | `a7fe9003e2f37f7ba5378e77ddb08709d046dab316a4fb65520109d58528bfba` |
| Image distincte d’injection de pannes, exclusivement laboratoire | 4 005 560 320 octets | `fbef05169224fd69fd01a9570d9985856dd157888908f2643614e7766605b229` |
| Image 6A historique, relue à la clôture | 4 005 560 320 octets | `9945b4334170495d9a9836f1f8c9224c8293600b33445fc8f7c4d799ba26961a` |

Le candidat utilise un seul binaire, les partitions FAT32 NOVAOS et NOVALOGS et le chemin UEFI amovible. Secure Boot inactif est le profil du noyau Live testé. Le mode indéterminé provoque un refus dans le premier EFI. L’ELF candidat est exempt des symboles de laboratoire `NOVA6B_PANNE` et `NOVA6B_ORDO_FIGE`. Les résultats restent en RAM et à l’écran. [Image compressée](validation/live-noyau-6b/novaos-live-x86_64.img.gz) · [Empreintes des fichiers livrés](validation/live-noyau-6b/SHA256SUMS)

## Résultats physiques communiqués le 28 novembre 2026

La MOA a utilisé la même Kingston et la même image 6A avec contrôle de l’empreinte intégrale après écriture. Sur le **MSI GE62 6QC**, entrée noyau, mémoire et ordonnanceur ont été suivis de « SMP vérifié · 04 CPU » puis du verdict OK et de l’arrêt local. Sur le **Dynabook**, de référence exacte inconnue, le troisième jalon « Ordonnanceur actif » reste le dernier affiché. L’inventaire EFI antérieur comptait huit processeurs logiques dans la MADT. Pour les deux machines, la MOA a confirmé l’extinction manuelle et le redémarrage de Windows. Les E/S internes, les identités APIC détaillées, les acquittements et l’isolation DMA physique n’ont pas été instrumentés. Le relevé du Dynabook reste partiel et ne vaut pas autorisation A8 rétroactive. [Inventaire EFI du Dynabook](diagnostic-standard-dynabook.md)

## Défaut reproduit et correction

À huit vCPU sous Q35, le noyau **6A** avait déjà les huit CPU en ligne. La série enregistre la panique de `smp_users` sur la condition `n <= 4`, puis le masque d’acquittement `0xff` et R05. Cette garde testait la taille de la sonde après le troisième jalon. Sur le Dynabook, aucun relevé série ni code R05 ne permet d’attribuer le blocage à cette instruction. [Traces sous leur provenance d’origine](validation/live-noyau-6b/observations.tar.gz)

La sonde 6B réserve les TCB des tâches idle et du coordinateur, puis répartit les paires de processus utilisateur par groupes selon la place disponible. Chaque CPU exécute deux processus épinglés dont la progression et les préemptions sont vérifiées. Le coordinateur participe au rendez-vous sur le BSP. À seize CPU, les seize tâches idle, le coordinateur et les quinze travailleurs tiennent dans les 32 TCB existants. La limite architecturale existante du noyau est de seize CPU. [Sonde utilisateur](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/sched/process.rs) · [Rendez-vous et migrations](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/sched/smp_probe.rs)

Limine fournit les identités de processeurs, le BSP et le mode APIC. Le noyau conserve un indice logique dense et une identité matérielle séparée. Il vérifie l’identité au démarrage du secondaire, avec les feuilles CPUID de topologie disponibles. En mode x2APIC, le diagnostic vérifie le mode actif dans IA32_APIC_BASE et utilise l’ICR 64 bits pour les IPI. En xAPIC, le LAPIC garde son accès MMIO non caché. Le matériel décide de la topologie. [Découverte et démarrage](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/smp.rs) · [Contrôleur local](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/arch/x86_64/lapic.rs)

Le BSP affiche les identités APIC, les nombres de CPU découverts, démarrés et entrés dans l’ordonnanceur, puis les masques d’arrivée et de fin. Le bit *i* correspond à la ligne APIC d’indice logique *i*. Une publication atomique avec ordre de libération est relue avec ordre d’acquisition. Les étapes identifient notamment le calibrage du LAPIC, le lancement, l’attente des ordonnanceurs, les préemptions, le calcul, les IPC, les traductions, le rendez-vous, la migration et l’arrêt des secondaires. Les pannes testées produisent R05 et conservent la dernière étape. [Progression et temporisations](https://github.com/NovaOS-Foundation/NovaKernel/blob/f3efc891e01352b49225941d15b74cb28be73910/novaOS/kernel/src/live_smp.rs)

L’attente de démarrage des AP observe les ticks avec une échéance de cinq secondes et le TSC avec un budget indépendant calibré. Le diagnostic utilise une borne initiale de 2³⁵ cycles avant le calibrage de fréquence, puis un plafond de 45 secondes par étape. La borne initiale en cycles a une durée physique variable. Les boucles de calibrage et de rendez-vous interrogent directement le compteur sur le BSP. Le chien de garde périodique exige que le BSP puisse encore exécuter son interruption. Un blocage total du BSP, un compteur arrêté, une exception fatale ou une perte de la surface peuvent laisser le dernier jalon figé. Aucune donnée recueillie sur le Dynabook ne tranche entre démarrage des AP, mode APIC, livraison des interruptions, préemption ou synchronisation.

## Qualification Q35

Hôte Darwin ARM64, QEMU 11.1.3, TCG multithread, VGA, USB xHCI en lecture seule, SATA jetable et réseau émulé isolé. L’observateur arrête le deuxième démarrage à la première instruction EFI, relit la table système et la MADT en RAM, puis les instructions à `nova_start`, la réponse SMP de Limine et les protections à `sched::start`. Au terme de l’essai, il lit les masques RAM, les registres de chaque processeur par son index QMP, le scanout et les compteurs du stockage. [Banc](../boot/live-6b/qualifier.py) · [Preuves brutes et contre-exemples](validation/live-noyau-6b/observations.tar.gz)

| CPU | RAM | Topologie | Mode observé | Masque final | Cadres libres de 4 Kio / octets de tas occupés à l’entrée de la sonde |
|---:|---:|---|---|---|---:|
| 1 | 256 Mio | Un processeur | Aucune initialisation LAPIC SMP | 0x0001 | 41 966 / 9 248 |
| 2 | 384 Mio | 2 cœurs, 1 fil/cœur | xAPIC | 0x0003 | 74 612 / 74 784 |
| 4 | 512 Mio | 2 cœurs, 2 fils/cœur | x2APIC | 0x000f | 107 236 / 205 856 |
| 6 | 512 Mio | 2 sockets de 3 cœurs, 1 fil/cœur | xAPIC, ID 0, 1, 2, 4, 5, 6 | 0x003f | 107 152 / 336 928 |
| 8 | 512 Mio | 4 cœurs, 2 fils/cœur | xAPIC | 0x00ff | 107 070 / 468 000 |
| 16 | 1 024 Mio | 8 cœurs, 2 fils/cœur | xAPIC | 0xffff | 258 042 / 992 288 |

Les six profils aboutissent à **R00** sur la même image. Tous les CPU attendus sont passés dans l’ordonnanceur et au rendez-vous. QMP observe une pile distincte, HLT et IF à zéro sur chacun à l’arrêt. L’observateur compare les ID ACPI, Limine et QOM avec ceux des tâches de rendez-vous. La série enregistre les préemptions et la progression des deux processus Ring 3 sur chaque CPU. À huit CPU, une capture supplémentaire au point d’entrée de `smp::launch` montre huit CPU découverts, un démarré, un entré dans l’ordonnanceur et les deux masques de rendez-vous nuls. Le témoin final montre huit participants et `00ff/00ff`.

À seize CPU, le firmware OVMF livré avec UTM donne R00, 237 568 pixels du panneau vérifiés sur une surface de 800 × 600. Les autres profils utilisent le firmware OVMF fourni avec QEMU Homebrew et 534 528 pixels vérifiés sur 1 280 × 800. Les ID APIC effectivement exercés tiennent sur huit bits, y compris en x2APIC. Le routage d’IPI vers des ID supérieurs à 255 et une MADT physique propre au Dynabook restent à vérifier. Le panneau terminal reste identique lors de deux captures séparées par une reprise de la VM. Un essai antérieur à seize CPU avec le firmware Homebrew et l’image intermédiaire n’a présenté aucun témoin d’entrée EFI en 120 secondes. Un autre microcode OVMF sans les variables de mode attendues a atteint le refus `MODE-UEFI`. La cause interne du premier blocage de firmware reste inconnue. Les deux empreintes de firmware et celle du magasin initial figurent dans la procédure. [Capture à seize CPU](validation/live-noyau-6b/verdict-16cpu.png)

| Panne injectée dans le seul ELF de laboratoire, à 2 CPU | Résultat RAM, série et pixels | Portée |
|---|---|---|
| Dernier AP sans remise de contrôle | R05, « Attente ordonnanceurs », 1/2 démarré et planifié, rendez-vous 0000/0000 | Le BSP s’arrête. L’AP manquant n’a reçu aucune pile noyau. |
| Travailleur préemptible qui ne rejoint pas la barrière | R05, « Rendez-vous », 2/2 planifiés, 0001/0000 | Les deux CPU déjà admis acquittent l’arrêt. |
| Tâches de calcul exécutables sans résultat | R05, « Calcul distribue », 2/2 planifiés, 0000/0000 | Le BSP détecte la perte de progression, les deux CPU s’arrêtent. |
| Distribution locale interrompue avant le changement de tâche sur le dernier AP | R05, « Preemption utilisateur », 2/2 planifiés, 0000/0000 | Le dernier AP est entré en interruption depuis Ring 3. Le moniteur observe son bit et ses registres avant le refus. La sonde du BSP expire puis le secondaire acquitte l’arrêt. |

Dans une première injection, le secondaire cessait également d’acquitter les invalidations de TLB. La série enregistre alors « invalidation TLB sans acquittement » et R05, avec les deux CPU acquittant l’arrêt. Cette trace est conservée sous `contre-exemple-tlb`. Le témoin final continue de traiter ces invalidations pour isoler la décision de l’ordonnanceur. Le banc exige la cause série « processus utilisateur sans progression » pour cette quatrième panne.

La réserve **R05 de 6A est levée dans ces quatre modèles QEMU**. Un processeur physiquement défaillant ou des interruptions définitivement absentes sur tous les CPU restent hors de la démonstration. [Capture du refus de rendez-vous](validation/live-noyau-6b/refus-rendezvous.png)

## Mémoire, E/S et non-régression

Le contrôle indépendant des tables CPU du BSP couvre **1 371 pages de 4 Kio**, avec 220 pages de code RO/X, 1 132 de constantes RO/NX, une de requêtes RO/NX et 18 de données RW/NX. WP et NXE sont actifs. Le total 6A était de 1 182 pages, soit une différence de 189 pages (756 Kio) pour les images livrées. Dans les en-têtes ELF, le segment de code passe de 892 740 à 900 196 octets et le segment de constantes de 3 869 091 à 4 634 859 octets. Ce comparatif inclut tout le contenu embarqué. Les cinq mots de progression représentent 40 octets statiques. Le tas du tableau ci-dessus est celui du noyau entier à l’entrée de la sonde. Son maximum pendant l’essai n’a pas été mesuré.

Sur les dix cellules nominales et de panne, les compteurs du disque SATA restent identiques entre la première instruction EFI et l’arrêt. Aucun transfert, aucune commande SATA ni écriture du réseau n’apparaît dans les traces activées. Les six lectures SATA antérieures du firmware (4 608 octets) sont visibles. L’empreinte du disque témoin et les états PCI initiaux et finaux concordent. Les réécritures de la commande PCI xHCI pendant la transition conservent la valeur héritée. Le banc établit la portée de ces observations pour les périphériques émulés. Il ne mesure aucun accès physique, DMA ou SATA, sur le Dynabook ou le MSI.

Les six non-régressions SMP des invités ordinaires AArch64 et x86_64, à 1, 2 et 4 vCPU par architecture, réussissent. Le registre ABI est identique au commit 6A, avec 48 numéros uniques et neuf tests réussis. La contre-lecture de l’archive publiée a également été exécutée sur Darwin ARM64 natif et Darwin x86_64 sous Rosetta. Le premier essai d’en-têtes avec le clang++ Homebrew a échoué dans ses en-têtes C++ pour cible nue. Le contrôle complet passe avec Apple clang/clang++ 21 et Python 3.15. Les politiques STANDARD et RENFORCÉ, leurs preuves historiques, le garde réseau/stockage et les sources ABI restent ceux de 6A. Les campagnes antérieures sans changement correspondant n’ont pas été relancées. [Non-régressions historiques](live-noyau-6a.md#non-régression-et-portée-physique)

## Espace disque et conservation des preuves

Après contrôle des empreintes, de la contre-lecture sur les deux ISA hôtes et des fichiers ouverts, le répertoire privé de compilation 6B est passé de **2 304 948 Kio à zéro** (2,20 Gio de blocs). Le volume APFS indiquait **75,34 Gio disponibles avant retrait et 76,94 Gio juste après**, soit un gain observé de 1,60 Gio. La réserve demandée était de 30 Gio. L’image candidate clairsemée occupe 8 781 824 octets de blocs pour 4 005 560 320 octets logiques. Son fichier brut est conservé dans `OS-worktrees/archives-live-noyau-phase6b/novaos-live-x86_64.img`, indépendamment du worktree. L’archive 6A et son image brute ont conservé leur emplacement. Les sorties QEMU nécessaires sont dans les preuves compressées de ce commit. Les ELF et les témoins intermédiaires indispensables disposent d’une conservation privée séparée.

## Candidature à un nouvel essai

1. La MOA doit désigner la machine et autoriser séparément la préparation de la Kingston et un seul démarrage. Le Dynabook permettrait de localiser le blocage. Conserver le MSI comme témoin physique 6A. Relever la référence constructeur uniquement si elle devient disponible.
2. Vérifier la sauvegarde Windows et la disponibilité privée de la récupération BitLocker. Contrôler l’identité du support externe dédié, la capacité exacte et le SHA-256 de l’image. Après une éventuelle écriture expressément autorisée, relire les **4 005 560 320 octets** et comparer l’empreinte. Un désaccord annule la candidature.
3. Conserver les paramètres de la machine et vérifier que Secure Boot est déjà inactif pour ce profil. Toute modification nécessaire impose l’abandon de cette tentative. Un démarrage ponctuel depuis l’USB et le comportement de repli du firmware doivent avoir été acceptés. Le firmware peut lire le stockage avant l’EFI ou lancer Windows après un rejet.
4. Relever à l’écran le dernier jalon, la liste APIC, les trois nombres de CPU, les deux masques, l’étape et le code R00/R05. Une photo limitée au panneau permet de conserver l’observation avant extinction. Si le panneau reste figé, noter la durée observée et la ligne exacte. L’absence de verdict, une sortie illisible, un repli ou un écran de récupération sont des critères d’arrêt. Aucune saisie de clé de récupération ne fait partie du diagnostic.
5. À l’arrêt local, ou après abandon selon la condition convenue avec la MOA, éteindre manuellement, retirer la Kingston puis redémarrer volontairement Windows. Consigner séparément l’issue de Windows. Le statut du noyau reste celui du dernier jalon effectivement observé.

La politique STANDARD conserve le risque de DMA préalable non attesté et de lectures du firmware. Une panne du SMP ou du framebuffer peut empêcher d’afficher un refus. Le journal reste en RAM. La qualification matérielle du candidat 6B demande un mandat physique distinct.
