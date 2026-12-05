# R05 · Résultats physiques du 5 décembre 2026

[English](physical.md) · [Relecture des preuves](controle-photos.md) · [Matrice mémoire](memoire.md) · [Comparaison Q35 antérieure](qualification.md)

La MOA valide les six démarrages passifs de la révision `6fee4ac8744d958c6cc84b1846a53cbb058d5f7b`. L’image archivée de 4 005 560 320 octets a été relue intégralement. SHA-256 `e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5`. Le rattachement des essais à l’image vient de la MOA. Identité individuelle de la clé, relecture du support et retour Windows non communiqués. La fusion attend la décision finale MOE. A8 fermé.

| Machine | STANDARD | QR Zstd | QR brut | PCIe | DRHD en lecture | Retraits vérifiés |
|---|---|---|---|---:|---:|---:|
| MSI GE62 6QC | IMG_5722 | IMG_5723 | IMG_5724 | 16/16 | 2/2 | 4 999 |
| Dynabook TECRA A50-J | IMG_5725 | IMG_5726 | IMG_5727 | 21/21 | 4/4 | 8 857 |

Les deux pages STANDARD et les planches concordent sur les relevés communs. Zéro retrait incertain et zéro pilote actif. Les bords gauches des deux photos compressées coupent le début du verdict, dont la fin « OK » reste lisible. La MOA confirme les modes et les succès. Le QR transporte les relevés PCI et leur annexe native. Les durées, le témoin R05 et les masques SMP ne figurent pas dans cette charge utile.

## Ce que démontre le MSI

Sur IMG_5722, une IRQ du processeur d’amorçage observe **34 361 347 280 cycles** au retrait **4 362**. Le seuil global antérieur de 2³⁵ est dépassé de 1 608 912 cycles. L’ancien calcul aurait refusé cette exécution. Le [suivi corrigé](../../../kernel/src/suivi_inventaire.rs) reconnaît les retraits distincts vérifiés dans le délai, puis l’inventaire atteint 4 999 retraits et le verdict passif. Les trois entrées réussissent. Le défaut de surveillance reproduit sous Q35 et son correctif sont ainsi confirmés sur le parcours physique.

Le premier changement embarqué exposant le défaut est `5ed7763d`. La poursuite de la lecture isolée au-delà du veto GM107 allonge le travail antérieur au lancement des processeurs secondaires. Sur cet essai, la recherche d’alias totalise environ 16,98 s. Les temps sont inclusifs. Le numéro 4 362 appartient à cette exécution corrigée. IMG_5721 ne donnait ni cycles ni cause interne. Les 1 à 2 s initialement estimées restent inexpliquées face aux 14,91 s correspondant au seuil avec la fréquence historique. L’attribution exclusive de cet ancien arrêt reste incertaine.

## Portée de la preuve SMP

Le [chemin passif](../../../kernel/src/main.rs#L147) attend tous les bits ONLINE des CPU annoncés. Chaque secondaire signale son entrée dans [l’ordonnanceur](../../../kernel/src/sched/mod.rs#L648). [L’admission](../../../kernel/src/admission_a8.rs#L1052) revérifie ce masque, le calibrage et au moins deux IRQ locales, puis exige le retrait des secondaires jusqu’au BSP seul avant d’afficher le résultat. Les six succès confirment cette synchronisation pour les CPU découverts.

Les photos STANDARD montrent les pages 2/3 et 3/4. L’effectif et le masque instantané de la première page manquent. Les inventaires antérieurs donnent quatre et huit CPU, donc `000F` et `00FF` attendus si les mêmes effectifs sont découverts. Le chemin passif se termine dans `executer` avant l’appel distinct à [smp_test](../../../kernel/src/main.rs#L332). Le [rendez-vous des travailleurs](../../../kernel/src/sched/smp_probe.rs#L84) avec les masques ARRIVED et DONE n’est donc pas exercé par ces six essais. Aucun résultat QEMU ne remplace cette mesure.

## Lecture VT-d et limites d’activation

| MSI · unité | Décodeur stable lu deux fois | VER | CAP | ECAP | GSTS / FSTS |
|---|---|---|---|---|---|
| FED90000 | GFXVTBAR FED90001 | 10 | 01C0000C40660462 | 0000007E3FF0505E | 0 / 0 |
| FED91000 | VTVC0BAR FED91001 | 10 | 00D2008C40660462 | 0000000000F050DA | 0 / 0 |

Valeurs hexadécimales. Les décodeurs actifs concordent avec les deux DRHD. GFX couvre le graphique intégré `00:02.0`. L’unité partagée VTVC0 couvre 15 fonctions, dont le GPU discret, Ethernet, xHCI et le stockage. Les deux unités annoncent VT-d 1.0, SAGAW 04, MGAW 39 bits, invalidation en file et remappage d’interruptions avec identifiants étendus. Les capacités diffèrent, notamment le bit DT d’ECAP présent sur GFX seul. Toute configuration future doit partir des valeurs de chaque unité. [Intel VT-d 5.0, chapitre 11](https://cdrdv2-public.intel.com/831418/vt-directed-io-spec.pdf#page=243)

Sur MSI, TES, RTPS, QIES et IRES sont à zéro à l’instant du relevé. La page STANDARD indique l’absence d’adresse de racine, de file et de table d’interruptions configurées. FSTS nul décrit l’état échantillonné. La preuve couvre les lectures CPU isolées. Les deux ponts affichent ACS CAP 000F et CTL 0000. Les alias, le trafic pair à pair, les RMRR et les effets de la VSEC GM107 restent à maîtriser avant transfert. Le veto matériel demeure, sans droit DMA, IRQ ou USB.

Sur Dynabook les quatre lectures sont conservées. FED90000 annonce 40, FED91000, FED84000 et FED85000 annoncent 10. GSTS vaut 40000000 sur chacune, avec RTPS à un, racine présente, TES à zéro et FSTS nul. La présence d’une racine héritée laisse sa propriété et son contenu inconnus. Le titulaire PI exact du BAR0 xHCI reste à établir. Les deux rapports USB indiquent un LUN non confirmé et interdisent l’écriture physique. Les deux PC nécessitent une preuve séparée de confinement, de remise et de révocation avant toute activation.

Cette clôture documentaire réutilise la qualification critique du même binaire. Aucun redémarrage, aucune écriture sur support de test et aucune nouvelle image.
