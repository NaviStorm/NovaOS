# Relevés physiques et attribution / Physical records and attribution

[FR](README.md) · [EN](README.en.md) · [Projection publique](../../../boot/preparation-a8/rejeu_bar/fa8940c9.pci) · [Garde native](../../../boot/preparation-a8/extensions.rs)

## Provenance / Provenance

La MOA valide quatre démarrages de `fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441`, STANDARD et QR sur chaque PC. Les deux flux QR sont rattachés à leurs films par le nom et le contrôle privé des empreintes. Les doublons fournis ont été comparés. La relecture réordonne les pages, vérifie leur accord et le SHA-256 du rapport, décode les enregistrements et restitue le binaire depuis le JSON. Les pages et remises originales restent privées. Le condensat détecte la corruption. Il ne signe ni l'identité du PC ni le démarrage.

The owner validated STANDARD and QR on each PC with the image above. Private hashes and byte comparison link each duplicate to the supplied film. Reassembly checked order, identical duplicates, whole-report SHA-256, typed records and a lossless JSON round trip. Raw material stays private. The hash detects corruption. It provides no machine or boot authentication.

| Film | Pages uniques / unique | Détections / detections | Octets / bytes | SHA-256 NVPCID01 |
|---|---:|---:|---:|---|
| MSI 5684 | 30/30 | 150, 5 par page / each | 13 992 | `0d5dfb3bb4ef28eae2f892b6ead2730150ff10f18d6109cf4d318c06d17857ce` |
| Dynabook 5687 | 37/37 | 180, 4–5 par page / each | 17 422 | `3a4b2af821ed42a294320aab62c331093696513f4ff45edba4028cf0d8809f57` |

| Machine | Fonctions / functions | DWORD natifs / native words | Retraits vérifiés / verified unmaps | DRHD admises / admitted |
|---|---:|---:|---:|---|
| MSI GE62 6QC | 16/16 | 285 | 996 | 0/2 · FED90000, FED91000 |
| Dynabook TECRA A50-J | 21/21 | 393 | 1 011 | 0/4 · FED84000, FED85000, FED90000, FED91000 |

Aucun budget épuisé, retrait incertain ou pilote actif. Le nombre de retraits mesure des mappings CPU temporaires. Les flux n'établissent aucune absence d'E/S firmware ou de DMA. Contrôles individuels du support et du retour Windows non communiqués. No exhausted budget, uncertain removal or active driver. Counts refer to temporary CPU mappings. Firmware I/O and DMA remain unmeasured. Per-boot media checks and Windows return were not reported.

## PCIe et VT-d

Le [projecteur](../../../boot/preparation-a8/projeter_groupe.py) rapproche les deux instants sans combler les trous. Sur MSI, la commande de 16.0 passe de 6 à 0. Sur Dynabook, 07.0 et 07.1 passent de 7 à 3, 16.0 de 2 à 0 et 15.0/15.2 de 6 à 4. Sur ces deux dernières fonctions les deux demi-registres de BAR0 perdent aussi leur base après EFI. MSE est alors nul. Garder les exclusions des anciennes plages et vérifier les titres avant réemploi. Dix différences au total, sans attribution de leur auteur. Le signal EFI antérieur du SPI reste distinct du verdict du parcours natif.

Le rejeu sur 37 fonctions ne sert que les offsets enregistrés. Les répétitions stables, les titres minimaux dérivés des descripteurs pour les trois BAR et la matérialisation des ponts dans le banc sont des hypothèses de simulation explicites. Observation locale possible sur 36 fonctions. Aucun nouveau VER, CAP, ECAP ou état de domaine physique n'en découle. La simulation positive à quatre unités emploie des valeurs injectées.

Sur Dynabook, les données confirment le passage du premier DPC 9A23 et du VC de 58:00.0 à +150, suivant +260. Le seul veto local restant dans le film est 00:07.1, 8086:9A25 rév. 01, Flags 0142. Les deux ports annoncent +A00=0001001D et +A04=00000020, journal de taille zéro, sans FLIT. Le [correctif Linux initial](https://github.com/torvalds/linux/commit/5459c0b7046752e519a646e1c2404852bb628459) nomme 12 identités. La [table Linux consultée](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/pci/quirks.c#L6508-L6550) en nomme 19. EFI et le noyau partagent ce périmètre vérifié automatiquement. La version précédente limitait le traitement à 9A23.

Le profil permet seulement de borner le suffixe entier [A00,1000) du port racine Intel, classe 060400 révision 01, PCIe v2, DPC v1 terminal de cette forme exacte, stable, sans chevauchement. Conserver zéro, sans lire le journal ou acquitter le statut. Toute autre disposition reste soumise aux contrôles ordinaires ou au refus. Le bit 13 ne prolonge la taille que dans le contexte FLIT applicable. Aucune généralisation aux autres révisions sur la seule identité. Le différentiel simulé sur 9A25 donne, dans l'ordre, absence de contrôle du corps sur main, refus à partir de 61d670d5, refus dans d1ec5e0b, puis observation locale. Les lectures de +A04 valent respectivement 0, 1, 2 et 4. Ce changement reste à éprouver physiquement.

## PCIe and VT-d

The projector compares two snapshots. MSI 16.0 command changes from 6 to 0. Dynabook 07.0 and 07.1 change from 7 to 3, 16.0 from 2 to 0 and 15.0/15.2 from 6 to 4. Both halves of BAR0 on the latter two functions lose their base with MSE clear. Keep old exclusions and recheck ownership before reuse. The ten differences do not identify who changed the registers. The earlier EFI SPI indication is separate from the native walk.

Replay serves only recorded offsets. Stable repeated reads, minimal titles derived from the three EFI BAR records and simulated bridge state are explicit test assumptions. Local observation succeeds on 36 of 37 functions. No new physical VER, CAP, ECAP or domain state follows. The positive four-unit fixture injects registers.

The Dynabook records confirm 9A23 and VC at 58:00.0 (+150, next +260). The remaining local veto is 00:07.1, 8086:9A25 revision 01, Flags 0142. Both ports report +A00=0001001D and +A04=00000020, zero log length, no FLIT. The initial upstream patch above lists 12 IDs. The pinned Linux table lists 19. Both NovaOS filters are checked against that set. The previous exception covered 9A23 alone.

Only the exact stable, non-overlapping terminal v1 DPC layout on an Intel PCIe v2 root port, class 060400 revision 01, permits reserving the entire opaque suffix [A00,1000). Preserve zero. Never read logs or acknowledge status. All other layouts still require the ordinary proofs. Bit 13 extends the length only in the applicable FLIT context. Identity alone grants nothing. Simulated 9A25 comparison finds no body validation on main, a veto in 61d670d5 and d1ec5e0b, then local observation. There were 0, 1, 2 and 4 reads of +A04 respectively. Physical confirmation is pending.

## NVIDIA et séparation / NVIDIA and separation

MSI 01:00.0, 10DE:139B A2. +600=9001000B et +604=02410001 délimitent [600,624), suivant 900. Les [masques GM107 corrigés](../v025-dpc-vsec/references.md) décrivent la sauvegarde et la restauration. À +61C, le bit 7 des deux octets bas 1F et 10 est **nul**. Seul +610 appartient aux deux ensembles du corps. Même là, rien ne garantit la lecture passive ou l'absence de décodage supplémentaire. Les définitions XVE1 décrivent une autre banque à 8A000. Les implémentations Nouveau Linux et NetBSD sélectionnent les opérations PCI et BAR en contexte pilote. Aucune des sources étudiées ne prouve l'innocuité de +608…+620. Le veto reste obligatoire. Aucun accès au corps, à un miroir ou à un pointeur privé.

Le contrôle des fenêtres ordinaires est indépendant du VSEC. Le pont 01.0 de la racine couvre [DE000000,DF100000) et [C0000000,D2000000) en mémoire. Les trois BAR mémoire du GPU y tiennent. Le pont 1C.3 couvre [DF100000,DF200000) avec ALX 03:00.0 dans [DF100000,DF140000). Les intervalles sont adjacents et excluent FED91000. La commande GPU 0006 permet cependant mémoire et maîtrise du bus. Une DRHD par défaut peut héberger plusieurs domaines. Cette observation ne démontre ni la fermeture des routes latérales ou privées, ni l'ensemble des alias Requester ID, ni la séparation des traductions et IRQ héritées. Même l'unité graphique intégrée dédiée ne confine pas le GPU discret par elle-même.

Deux voies de levée existent. Obtenir un contrat GM107 sur les effets, plages et alias, ou prouver indépendamment la fermeture de toutes les routes, y compris P2P/ACS, décodages spéciaux du pont hôte, alias, domaines, RMRR, sources IRQ et titres des tables. Aucun nouveau découplage d'admission n'est justifié par ces seules fenêtres. Une nouvelle photo des mêmes en-têtes ne résoudra pas cette question.

MSI 01:00.0, 10DE:139B A2. The two headers above bound [600,624), next 900. The corrected GM107 masks describe save and restore. Bit 7 for +61C is clear in both low bytes 1F and 10. Only +610 belongs to both body sets. Neither property proves safe passive reads or absence of extra decoding. XVE1 is another bank at 8A000. Linux and NetBSD Nouveau select PCI and BAR operations under driver ownership. None of the examined sources establishes safe semantics for +608…+620. Keep the veto and never probe the body, a mirror or a private pointer.

The independent ordinary-window check places all three GPU memory BARs inside [DE000000,DF100000) and [C0000000,D2000000) on root port 01.0. Port 1C.3 covers [DF100000,DF200000), including ALX 03:00.0 at [DF100000,DF140000). These adjacent ranges exclude FED91000. GPU command 0006 still permits memory decode and bus mastering. Separate domains can share a default DRHD. Those facts cannot exclude lateral or private paths, prove complete requester alias coverage or establish inherited translation and IRQ isolation. The integrated graphics unit alone cannot contain the discrete GPU.

Require either a GM107 contract for effects, ranges and aliases, or independent closure of all paths including peer traffic and ACS, host-specific forwarding, aliases, domains, RMRRs, interrupt sources and table ownership. Numeric separation alone cannot split admission. Another photograph of the same headers would not supply this evidence.
