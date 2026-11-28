# Phase 6B en pause · 28 novembre 2026

> État historique à la suspension. La MOA a ensuite autorisé la reprise. Les résultats finaux figurent dans le [rapport 6B](live-noyau-6b.md).

Reprise soumise à une autorisation explicite de la MOA. Point de sauvegarde local sur `codex/live-noyau-phase6b`, base 6A `9445077fe45a4f7534eec34f72352740e8ae0aed`. A8 reste fermé pour tout nouvel essai. Les essais, constructions et publications sont suspendus.

## Observations physiques communiquées par la MOA

La MOA a réutilisé la même Kingston et vérifié l’empreinte intégrale du support après écriture de l’image 6A. Sur le MSI GE62 6QC, les trois premiers jalons, « SMP vérifié · 04 CPU » et le verdict OK ont été observés. Sur le **Dynabook**, précédemment désigné Lenovo, seuls les jalons d’entrée noyau, de mémoire initialisée et d’ordonnanceur actif ont été observés. L’inventaire EFI antérieur annonçait huit processeurs logiques. Le modèle exact reste inconnu. La MOA a éteint les deux machines manuellement et confirmé le retour à Windows. Ce relevé du Dynabook est partiel et n’emporte aucune autorisation rétroactive. L’observation physique ne mesure ni les E/S SATA ni l’isolation DMA.

## Résultats acquis sous QEMU

| Image, journal et banc | Observation à la pause |
|---|---|
| 6A originale, Q35/OVMF, TCG multi, 8 vCPU | Les huit CPU sont en ligne et acquittent l’arrêt. La sonde utilisateur panique sur sa garde limitant le test à quatre CPU. La série donne R05. La cause du blocage physique du Dynabook reste inconnue. |
| Première construction intermédiaire 6B, même banc à 8 vCPU | La série atteste le rendez-vous 0xff, le stationnement de sept secondaires et R00. Le scanout et les E/S SATA n’ont pas été contrôlés indépendamment sur ce passage. |
| 6A à 16 vCPU en TCG multi, puis première construction intermédiaire 6B à 16 en TCG mono-thread | Les délais d’observation respectifs de 65 et 145 secondes ont expiré avec uniquement les séquences de console du firmware sur la série. L’entrée EFI NovaOS et l’exécution du noyau restent indéterminées dans ces essais. |
| Construction ultérieure intégrant le chemin x2APIC et construction de pannes | Les deux constructions ont abouti. Aucune des deux n’a démarré dans un essai observé avant la pause. |

Le code sauvegardé répartit la sonde de préemption en groupes en fonction des TCB disponibles, fait participer le coordinateur au rendez-vous, expose les identités APIC, les masques de progression et l’étape courante. Il contient le suivi temporel du diagnostic et la prise en charge du mode x2APIC dans le profil Live. Le sélecteur de pannes appartient à une fonctionnalité de compilation dédiée. Ces modifications restent en qualification.

## Conservation locale

Les sorties privées sont conservées sur disque dans `novaOS/build/6b/` de ce worktree, hors du répertoire temporaire partagé. Elles comprennent les journaux de construction, les ELF, les trois fichiers disque clairsemés et les observations brutes dans `temoin6a-8/`, `temoin6a-16/`, `pilote-8/` et `pilote-16/`. Ce dossier occupait environ 470 Mio de blocs alloués à la pause. Chaque image fait 4 005 560 320 octets. Les empreintes ci-dessous proviennent des constructeurs terminés.

| Fichier relatif à novaOS/build/6b | SHA-256 |
|---|---|
| candidat/novaos-live.img · premier intermédiaire essayé | `a490af86820ffa7c370f07638dc5c0caaece7c3c077fe88e5432c1818ed981ae` |
| 6b/novaos-live.img · dernière construction, non qualifiée | `d8e47e7698fb1b5f3f3cce97e9a6d3d98f11f3105ab47da67b51278a57e459c6` |
| 6b-pannes/novaos-live.img · laboratoire exclusivement | `ce3ba41e274265e0daee85569879ed47827b87f960ef94d8e4e72a73a91bc2cf` |

L’image physique de référence 6A et son archive de preuves restent conservées séparément dans `OS-worktrees/archives-live-noyau-phase6a/`. Le témoin QEMU a ouvert l’image en lecture seule après vérification de son SHA-256 intégral.

## Opérations restantes après autorisation

1. Mettre à jour le README et le registre physique, corriger les renvois au Dynabook et conserver la provenance des observations EFI et noyau.
2. Localiser le dernier point atteint à 16 vCPU. Examiner la MADT, les identifiants matériels et le relais Limine, puis distinguer un arrêt du firmware, du chargeur ou du noyau.
3. Vérifier sur le dernier binaire les profils 1, 2, 4, 8 et 16 vCPU, SMT actif et inactif, identifiants discontinus et modes APIC réellement disponibles. Recouper pixels, registres, exécution des processeurs, préemptions et rendez-vous.
4. Exercer les trois pannes prévues sur l’ELF de laboratoire, contrôler R05, l’étape visible, l’état terminal de chaque CPU et les limites des temporisations. Vérifier l’absence du sélecteur de panne dans le candidat.
5. Mesurer indépendamment les E/S du SATA témoin depuis la première instruction EFI jusqu’à l’arrêt. Terminer les non-régressions AArch64, x86_64 et ABI, la relecture de l’image exacte, le bilan mémoire et disque, le rapport et la procédure du prochain essai soumis à la MOA.
6. Une fois la qualification achevée, appliquer la clôture de campagne et la procédure de livraison du mandat. Le point intermédiaire reste local.
