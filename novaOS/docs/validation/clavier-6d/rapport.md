# NovaOS v0.25.0 · Qualification du clavier 6D

[English report](report.en.md) · [Essayer le clavier](../../clavier-6d.md) · [Reproduire les essais](reproduction.md) · [Résultats individuels](resultats.json) · [Mesures agrégées](mesures.json)

Le 29 novembre 2026, un clavier USB HID émulé a permis de saisir du texte dans une session NovaOS sur Q35 x86_64 et ArmVirt AArch64. Dans chacun des deux essais natifs, le clavier, le contrôleur xHCI, le remappeur, le noyau, le pilote utilisateur et le client se trouvent dans **la même VM**. Le noyau soumet les TRB Interrupt IN et traite les complétions. Le pilote en Ring 3 ou EL0 décode les rapports. Le client qui détient le focus compose le texte. La commande de démonstration française a produit **qA€** et fermé le bail avec confirmation matérielle émulée.

La base est `e1b799332863f0d058bebcebbe6aa5203e82b86d`. Les deux fonctionnalités Cargo sont expérimentales. Le registre natif provient de `e64ab1282ad2d4ba2f9cc7bc56794dd290f93ae1`. Ses références à des documents absents de la base 6C pointent vers leur révision Git d’origine. Deux entrées documentées dans les deux langues, `input.events` et `input.compose`, portent le registre de 196 à 198 lignes et 17 domaines. Le registre ABI conserve 48 sélecteurs. Les 6D et 6C s’exécutent dans des profils séparés.

## Preuves d’autorité

| Condition | Vérification | Résultat dans le laboratoire |
|---|---|---|
| Propriétaire du contrôleur | Topologie QMP, classe PCI, RID/StreamID, port et slot exclusifs, descripteur d’interface HID Boot, endpoint Interrupt IN | Admission d’un clavier sur le contrôleur dédié. L’ambiguïté clavier + stockage est refusée avant soumission. |
| Origine du bail | Après ExitBootServices, défi lié à l’époque dans une page noyau hors domaine DMA. Le superviseur retrouve le symbole dans l’ELF chargé. Le noyau vérifie version, type `N6DHID01`, époque, emplacement et droits | Refus d’époque ancienne, d’interface étrangère, d’endpoint OUT, de mapping incohérent et du discriminant issu d’un vrai reçu NOVALOGS. Zéro soumission du noyau dans ces cinq cas sur chaque ISA. L’authenticité repose sur le canal QMP/qtest privé du banc. |
| Confinement | Relecture des tables entières avant attribution et après retrait, contrôle des feuilles pendant l’activité, observation indépendante des traductions | Dix pages de 4 Kio attribuées. Le contrôleur lit DCBAA, commande, ERST, contexte d’entrée et anneaux de transfert. Il écrit événements, descripteurs lus et rapports. Seul son contexte de sortie est en lecture/écriture. Les tables IOMMU et la RAM utilisateur sont hors de la portée de ces mappings. |
| Révocation | Une seule demande IN en vol, complétion liée au TRB, au slot et à l’endpoint, Stop Endpoint, Disable Slot, contrôleur arrêté | Q35 vérifie l’invalidation du contexte du RID, celle de l’IOTLB du domaine et le descripteur WAIT, sa destination, son cookie matériel et les deux index. ARM vérifie CFGI_STE, TLBI_S12_VMALL, CMD_SYNC et leur consommation. Les deux noyaux relisent la disparition des mappings. La banque reste réservée à la VM. |
| Incertitude | Déconnexion et reconnexion, retrait sans complétion, perte d’une permission pendant IN, reçu final contradictoire | Quarantaine. Un clavier reconnecté ne peut pas reprendre l’ancien bail. Les quatre DMA du firmware ARM observés sur un contrôleur hérité ont été bloqués avant attribution. La voie nominale ARM utilise un port réservé vide jusqu’après le firmware. |
| Confidentialité des événements | Tentative de lecture par une sonde sans autorité, avec la valeur exacte du handle du client, puis tentative de lecture terminal | Refus dans les vrais processus utilisateurs. Le pilote possède RECEIVE sur son entrée brute et SEND sur le flux d’événements. Le client possède RECEIVE sur ce flux et OUTPUT sur son terminal. Deux racines IPC en tout, une par titulaire productif, aucun dépôt PUT de 4 Kio. |
| Intégrité des supports | Compteurs QMP indépendants de lectures, écritures, FLUSH et UNMAP et comparaison octet par octet ou SHA-256 d’un disque synthétique | Delta nul entre la demande du noyau et son arrêt pour xHCI natif. Sur Q35, l’autre support synthétique reste à zéro. Les scénarios sous firmware standard prennent leur origine à READY. Les lectures antérieures du firmware restent visibles dans les niveaux initiaux. |

## Matrice de qualification

| Essai exécuté | Portée et résultat |
|---|---|
| Hôtes Darwin | 12 tests Rust réussis sur ARM64 natif et 12 sur x86_64 sous Rosetta. Appui, relâchement, modificateurs, répétition, débordement, deux états clavier indépendants, détachement, générations et composition. Deux exemples compilés et exécutés sur chaque hôte. Neuf contrôles du registre ABI réussis. |
| Q35 VT-d | 14 scénarios autonomes dont les deux dispositions, les refus d’admission, la déconnexion, le retour d’un autre périphérique, l’arrêt précoce du client et l’absence de complétion. Deux contrôleurs émulés (`qemu-xhci`, `nec-usb-xhci`) testés séparément avec sept refus chacun, six rapports HID attendus et retrait vérifié. |
| ArmVirt SMMUv3 | 14 scénarios dont onze cas du courtier noyau, admissions et refus compris, deux témoins utilisant un relais utilisateur/série piloté depuis le banc et le contre-exemple du contrôleur hérité. Le dossier JSON identifie chaque chemin. |
| Firmware standard | 14 démarrages à un vCPU et quatre à quatre vCPU. Sources HID synthétiques, relais USB à deux VM et transports i8042 Q35 identifiés par scénario. Contrôle indépendant de 256 pixels du caractère sur les cas positifs. |
| Écran sur le trajet USB natif | Sur ARM, QMP lit le rendu du périphérique vidéo. Sur Q35 PIO, le témoin observe le descripteur Limine à `nova_start` et contrôle les 256 pixels du glyphe dans la surface de 800 × 600 transmise au noyau. La capture de la carte VGA séparée montre un écran de 640 × 480 sans ce caractère. Le témoin `window-test` exerce le parcours de la fenêtre ARM en mode sans fenêtre. L’utilisation de l’interface Cocoa par une personne reste à observer. |
| Anneaux et répétition | Le lien du dernier TRB était auparavant publié lors du réemploi du premier slot. Le contrôleur pouvait alors rester sur le cycle précédent au 256ᵉ transfert. Le courtier publie le lien avec le dernier TRB de données du tour. Essai ciblé à 522 transferts, puis 770 par démarrage dans les six séries de mesure. La répétition logicielle HID est vérifiée sur touche maintenue et cesse après relâchement. |
| Conservation de 6B.1 | Noyau reconstruit sans le profil clavier, quatre vCPU, R00. Trois tests du calcul par hôte. Contre-lecture des 15 scénarios archivés et des six régressions SMP, avec vérification des empreintes historiques. |
| Conservation de 6C | Noyau reconstruit sans le profil clavier, R00 et `SansBail` en l’absence d’autorité NOVALOGS. Neuf tests Rust et deux tests de bornage par hôte. Contre-lecture de 28 démarrages historiques avec la clé publique. Un nouveau démarrage de l’image de référence 6C a aussi produit quatre écritures, 3 584 octets et quatre FLUSH dans sa réservation. Les deux disques internes émulés sont restés à zéro, les canaris sont intacts. [Preuve 6C relisible hors VM](temoin-novalogs.zip) |

Le témoin interactif prend ses compteurs à l’instant de la demande de retrait, vCPU suspendu. Une mesure précédente utilisait la valeur recueillie avant une attente de 30 ms et pouvait attribuer au retrait une complétion antérieure. Les trois essais interactifs consécutifs ont ensuite produit **qA€**, avec dix transitions commandées et retrait confirmé. Les mesures isolées ci-dessous vérifient à chaque démarrage au plus une complétion entre retrait et drainage.

## Mesures

Chaque ligne regroupe trois démarrages à un vCPU sous QEMU 11.1.3 TCG. Chaque démarrage comprend 384 appuis sur la même touche en AZERTY, appariés à leurs relâchements. Horloge monotone de l’hôte, depuis l’injection QMP jusqu’au caractère attendu sur la sortie série de la session. Les tableaux contiennent les échantillons individuels. Le percentile utilise le rang entier supérieur. Le temps CPU agrège les threads de QEMU pendant la série, avec les sondes actives. [Traces VT-d](x86_64-dma.json.gz) · [Traces SMMUv3](aarch64-dma.json.gz)

| Invité | Appuis | p50 | p99 | Maximum | CPU QEMU / durée de mesure |
|---|---:|---:|---:|---:|---:|
| Q35 x86_64 | 1 152 | 7,14 ms | 9,13 ms | 13,10 ms | 3,38 s / 18,44 s |
| ArmVirt AArch64 | 1 152 | 9,03 ms | 10,69 ms | 15,37 ms | 4,77 s / 18,46 s |

Sur 20 000 paires appui/relâchement, le décodage et la composition seuls donnent p50/p99 de 83/84 ns sur ARM64 natif et 42/84 ns sous Rosetta. La granularité de l’horloge affecte ces très courtes durées. La latence QEMU inclut le contrôleur, la médiation, les attentes en ticks de 4 ms, l’IPC et la série. Le délai de rafraîchissement de l’écran et la latence d’un clavier physique restent à mesurer séparément.

| Ressource | Coût observé ou réservation |
|---|---|
| État Rust local | 32 octets par clavier HID, 8 octets par composeur et 40 octets pour le décodeur Set 2. Aucune allocation dans le décodage d’un rapport. |
| Pages de processus à l’admission | Pilote 4 pages de contenu + 64 de pile, soit 272 Kio. Client 3 + 64, soit 268 Kio. Total productif 540 Kio. La sonde de qualification ajoute 268 Kio. Ces compteurs excluent les tables de pages et les structures du noyau. |
| Banque de médiation dédiée | Réservation entière de 2 Mio par VM. Q35 utilise 72 Kio de pages pour les tables, les commandes, le WAIT et les dix pages USB. ARM utilise 312 Kio avec la table linéaire de 4 096 StreamID du profil observé. La mailbox noyau isolée occupe une page de 4 Kio supplémentaire. |
| ELF des acteurs | Pilote/session x86_64 de 13 512 / 9 320 octets. AArch64 de 13 080 / 9 192 octets. Tailles des segments chargeables et empreintes des noyaux, des acteurs et des ISO dans les résultats. |

## Limites et décision MOE

Le profil admet un clavier HID Boot USB 2 directement raccordé. Le bail exclut hubs partagés, interfaces composites, endpoint OUT, commande HID libre, LED de verrouillage et commande de stockage. La limite de six touches non-modificateurs est celle du format Boot. Les huit octets de rapport sont une condition de ce profil. La limite de 122 octets du descripteur transmis découle de l’enveloppe IPC de 128 octets. Les claviers utilisant HID Report Protocol et la découverte de focus entre plusieurs périphériques nécessiteront une autre qualification. Les traces portent sur des stimuli synthétiques connus.

**A8 demeure fermé.** Une candidature physique doit établir la propriété post-UEFI du contrôleur et de chaque interface, la provenance des anneaux et buffers, l’exclusion des autres demandeurs et du stockage, la cohérence des caches, la preuve de drainage et d’invalidation, et l’autorité de focus entre sessions. La voie ARM qualifiée bénéficie d’un port ajouté par le superviseur après le firmware. La voie Q35 bénéficie d’un démarrage PIO et d’un domaine vide établi avant le premier vCPU. La phase 6D ne confère aucun droit physique. Le shell reste au stade ultérieur prévu.
