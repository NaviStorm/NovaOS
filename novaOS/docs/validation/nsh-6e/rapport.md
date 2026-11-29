# Qualification du terminal nsh USB · phase 6E

Le 29 novembre 2026, le même interpréteur utilisateur que le terminal historique a exécuté les commandes saisies depuis le clavier USB HID sur Q35 x86_64 et ArmVirt AArch64. Chaque trajet réunit le clavier, xHCI, le remappeur, le pilote utilisateur, le shell et le framebuffer dans la même VM. La base 6D est `27e7d821e580714f7bd503ef215e880979664fe5`. Le profil est activé à la construction par `nsh-hid-6e` puis sélectionné au démarrage. Les profils de production et la version officielle restent ceux de la base. [Manuel](../../nsh-6e.md) · [English report](report.en.md) · [Reproduction](reproduction.md)

## Preuves d’exécution et d’autorité

| Vérification | Observation |
|---|---|
| Exécution du shell | Quatre démarrages de provenance relient chaque support FR/US réellement ouvert à son SHA-256 et au noyau testé. Le noyau contient les octets exacts du `nsh.elf` archivé. La réponse à `echo $$` identifie le processus de session. `ls --version` crée un enfant de PID distinct avec les seuls flux OUTPUT et ERROR. Le shell attend sa sortie et lit le statut zéro. |
| Sessions | Quatre essais fonctionnels, un par couple architecture/disposition. Un processus étranger connaît la valeur numérique exacte du handle de focus. Le noyau lui refuse la réception ainsi que la lecture du terminal brut. Les cas hôtes font évoluer deux décodeurs indépendants à génération égale. Le profil utilise un seul clavier au premier plan par VM. |
| Commandes | Invite, aide, manuels, version de l’ELF, scripts imbriqués, boucle annulée, code 130, commande inconnue 127, refus de stockage 5 et statut non nul après `false`. `exit 7` conserve le statut 7 après le retrait matériel émulé. Aucune ouverture de volume dans la session HID. |
| Édition et vie privée | Insertion et suppression par scalaire, déplacement, historique, restitution du brouillon, complétion unique et ambiguë, Ctrl+C/D/L, accents et changement de langue. Une saisie masquée, sa continuation et une option invalide fictive restent absentes de la capture. Un essai de 70 lignes publiques distinctes par architecture vérifie les 64 entrées attendues et leur ordre. |
| Déconnexion et retrait | Le retrait ordonné abandonne la ligne inachevée. Après Ctrl+D ou `exit`, le noyau observe la fin du processus avant le retrait. Il cesse les soumissions et écarte au plus une complétion déjà en vol. Un arrêt avec clavier débranché ou propriétaire de bail absent mène à la quarantaine. Aucun délai ne libère les pages DMA. |
| DMA et supports | Vérification du RID/StreamID et des dix pages du bail clavier, relecture des tables et des traductions. À la restitution normale, WAIT VT-d ou CMD_SYNC SMMUv3 est consommé. Zéro lecture, écriture, FLUSH et UNMAP supplémentaires sur le disque interne synthétique entre l’attribution et la fin de session. Le canari reste identique. Q35 contrôle aussi un second support. |
| Console opérateur | Quatre sessions en pseudo-terminal exécutent le même lanceur que l’opérateur. Elles injectent une commande de test via le clavier émulé, lisent la réponse et vérifient le statut hôte après Ctrl+D ou `exit 7` sur chaque architecture. Les frappes humaines ne sont pas transcrites par ce lanceur. |
| Entrées malformées | Huit démarrages à deux vCPU sur le transport série de fixtures. Rapport court, génération obsolète, trame interrompue et détachement après saisie. La sonde étrangère reste refusée et les compteurs disque restent constants. Ces trames sont injectées séparément des essais xHCI natifs. |

Les 30 sessions USB automatiques comprennent 14 scénarios fonctionnels, de retrait et d’historique, 12 démarrages chronométrés et quatre témoins de provenance. Les quatre sessions opérateur s’y ajoutent. La phase conserve les deux racines IPC du trajet d’entrée 6D, les 48 sélecteurs publics et les droits directionnels du bail clavier. L’ELF documentaire reçoit des flux de sortie explicites et aucun endpoint de saisie ou de stockage. Le catalogue natif compte 204 entrées dans 17 domaines, avec six nouvelles fonctions documentées en français et en anglais. [Données individuelles](resultats.json) · [Preuves hôtes](hotes.json) · [Empreintes des artefacts](artefacts.json)

## Mesures

Trois démarrages à un vCPU par architecture et par méthode. Pour chaque architecture, 768 exécutions de `echo ok` mesurent l’intervalle entre l’injection QMP de la première touche et son écho série. 288 autres échantillons mesurent l’intervalle jusqu’à l’observation de son glyphe. Les percentiles utilisent le rang entier supérieur. Le temps CPU est celui de l’émulateur avec les sondes actives pendant les commandes. Le temps écoulé inclut les synchronisations du banc.

| Invité | Série p50 / p99 | Pixels p50 / p99 | CPU QEMU / durée | Pages de nsh au départ / pic |
|---|---:|---:|---:|---:|
| Q35 x86_64 | 6,90 / 9,76 ms | 5,54 / 7,27 ms | 29,00 / 112,56 s | 127 / 143 |
| ArmVirt AArch64 | 5,65 / 10,84 ms | 6,79 / 13,40 ms | 25,86 / 113,75 s | 123 / 139 |

Une page vaut 4 Kio. Le recensement couvre les pages utilisateur mappées, piles comprises. Le pic est relevé à l’admission et après chaque redimensionnement réussi du tas. Il exclut les tables du noyau et la mémoire du processus QEMU. Dans les deux invités, le pilote utilise 68 pages et la sonde étrangère 67. Les dix pages DMA attribuées au contrôleur représentent 40 Kio supplémentaires. Le banc réserve également une banque de 2 Mio. Ces dix pages se trouvent dans cette banque.

ArmVirt lit le rendu RAMFB par `screendump`. Q35 observe à `nova_start` la surface Limine puis relit ses octets via QMP. Chaque témoin compare 256 pixels du caractère produit par la commande, les 32 pixels du curseur et 2 048 pixels des candidats `head` et `help`. Le coût de capture figure dans les mesures. La latence jusqu’au rafraîchissement d’un écran physique reste inconnue. [Mesures recalculables](mesures.json) · [Traductions Q35](x86_64-dma.json.gz) · [Traductions ArmVirt](aarch64-dma.json.gz)

## Corrections et non-régressions

Le relâchement HID générait `Key::Ignore`. L’éditeur l’enregistrait comme dernière action et oubliait le premier appui sur Tab. L’essai ArmVirt a reproduit l’absence de liste. L’éditeur conserve désormais son état pendant les relâchements. Dans le banc QEMU, AltGr et les touches de navigation passent par un préfixe de scancode et une seconde complétion. L’injecteur attend ces deux complétions avant la touche suivante. La séquence de ponctuation et la double tabulation sont rejouées sur les deux architectures. [Contre-exemple avant correction](contre-exemple-tab.json)

| Domaine | Résultat et périmètre |
|---|---|
| Hôtes | Sur Darwin ARM64 natif et x86_64 sous Rosetta, 5 tests du décodeur, 12 tests clavier 6D, 3 tests de calcul APIC et 9 tests du courtier 6C par hôte. Neuf contrôles du registre ABI. Les six exemples de la nouvelle interface compilent pour les deux cibles nues. |
| Terminal historique | Douze suites QEMU sur les noyaux ordinaires. Pour chaque architecture et chaque géométrie NovaFS 512/4 096, essais historiques du terminal, de l’interpréteur et des scripts avec volumes fictifs. Ces volumes appartiennent exclusivement à ces essais. |
| 6B.1 et 6C | Nouveaux démarrages Q35 à quatre vCPU, verdict R00. Le profil 6C signale `SansBail`. Les compteurs du disque sont identiques entre le premier relevé et le verdict. Les 15 scénarios APIC, les six témoins SMP et les 28 démarrages 6C archivés ont aussi été relus. Le témoin signé positif de NOVALOGS est celui conservé par 6D, quatre écritures, 3 584 octets, quatre FLUSH. Cette phase vérifie sa preuve avec la clé publique. |
| 6D | Six nouveaux scénarios sur le candidat, admission nominale sur chaque architecture, refus du reçu NOVALOGS avec zéro soumission et quarantaine sur perte d’isolation. Les preuves et les témoins DMA archivés de la phase 6D ont également été revérifiés. |

## Limites

La source de confiance xHCI demeure le superviseur privé du banc 6D. Q35 utilise le démarrage PIO 5J, distinct d’un PC au firmware ordinaire. Le profil ArmVirt exige son contrôleur dédié après le firmware. Un clavier reconnecté exige un nouveau bail et une nouvelle session. Le mécanisme d’écran utilise la police du noyau pour l’ASCII, le latin-1 et quelques glyphes supplémentaires. Les autres scalaires utilisent le glyphe de remplacement du framebuffer. La sortie série conserve l’UTF-8. Ctrl+C annule les étapes coopératives de l’interpréteur. L’interruption asynchrone de processus arbitraires reste hors du profil. L’usage manuel de la fenêtre Cocoa et les performances physiques restent à qualifier.

A8 reste fermé. Avant un essai physique, il faut établir l’autorité qui transfère le contrôleur sans le superviseur QEMU, identifier le clavier et ses transactions héritées, garantir les mappings directionnels, prouver le drainage avant réemploi, protéger le stockage et disposer d’une autorisation matérielle distincte. [Contrat de saisie](../../ipc-abi.md#terminal-interactif-6e)

Les empreintes des archives conservées et le relevé d’espace disque figurent dans le [bilan de clôture](cloture.json).
