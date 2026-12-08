# Clavier et session interactive · NovaOS v0.25.0, phase 6D

[English](clavier-6d.en.md) · [Qualification et mesures](validation/clavier-6d/rapport.md) · [Contrat des événements](https://github.com/NaviStorm/NovaOS/blob/ee372d682aa18fe2322f0659c8d142e2ecc3adb9/novaOS/abi/input.rs) · [Fiche de composition](api-publiques/fiches/input/compose/fr.toml)

## Du port USB au caractère

Le profil de laboratoire présente à une session un clavier USB HID Boot. Le courtier attribue une interface et son endpoint Interrupt IN. Le pilote utilisateur reçoit des rapports bornés sur un canal privé. Il décode la page Keyboard/Keypad, produit les transitions physiques et maintient l’état des touches. La session choisit la disposition et compose le texte. Deux sessions peuvent donc interpréter la même position physique différemment. Sur un clavier US, la position de la touche A produit `a` en QWERTY et `q` en AZERTY.

Chaque instance possède ses touches enfoncées, ses modificateurs, sa répétition et son incarnation. Chaque session garde ses propres accents et majuscules. Une affectation future de plusieurs claviers peut créer d’autres routes et déléguer leurs endpoints à un propriétaire de focus. Le banc 6D admet un clavier sur son contrôleur réservé. L’apparition d’un second périphérique sur ce bus arrête cette admission.

Le premier acteur en Ring 3 ou EL0 reçoit uniquement les rapports de sa route et le droit SEND sur les événements. Le client reçoit RECEIVE sur sa racine et OUTPUT sur le terminal local. Un troisième processus de qualification tente de lire avec la valeur numérique exacte du handle d’autrui. Le noyau vérifie le titulaire avant la lecture. Le framebuffer déjà fourni par Limine reçoit uniquement les caractères rendus par le client désigné. Si cette sortie manque, le terminal série reste disponible.

## Événements et composition

| Tag IPC DATA | Charge utile | Effet pour le lecteur |
|---|---|---|
| 1 | Huit octets. Version 1, transition, usage HID, modificateurs, incarnation u32 little-endian | Vérifier avec `Event::decode`, puis `Route::accept`. Transitions 0 relâchement, 1 appui, 2 répétition. |
| 3 | Incarnation u32 little-endian, quatre octets | Accepter une seule fois avec `Route::detach`. Purger la composition de cette route. |
| 2 | Vide | Terminer la session et libérer le canal. |

Le handle IPC et les droits détenus font autorité. L’incarnation, strictement croissante dans une route, permet de refuser les données anciennes. Un message détaché ne confère aucun droit. L’interface emploie les sélecteurs IPC existants. Les rapports USB et les trames série des bancs sont privés. [Fiche FR](api-publiques/fiches/input/events/fr.toml) · [Exemple Rust](api-publiques/fiches/input/events/exemple.rs)

Le pilote accepte les rapports Boot de huit octets, dont six positions non-modificateurs prévues par HID. Il vérifie l’interface de classe clavier, le descripteur HID, le sens, le type et la taille de l’endpoint. Un rapport malformé termine la route. Un rapport de débordement suspend la répétition et préserve les touches connues jusqu’au prochain rapport valide. Le détachement logiciel publie les relâchements encore dus. Un débranchement matériel incertain ferme la route et met ses ressources en quarantaine. La répétition commence après 500 ms et vise un intervalle de 40 ms, avec une seule émission par réveil tardif.

Les dispositions couvrent lettres, rangée numérique, ponctuation, majuscules, Maj, AltGr français, accents morts circonflexe et tréma, tabulation, effacement et nouvelle ligne. Les raccourcis Ctrl et Super restent des événements physiques. Les couches d’accessibilité, les méthodes de saisie, les tableaux HID arbitraires et le changement de focus graphique seront à qualifier séparément. Le témoin x86 i8042 réutilise les mêmes événements et le même composeur avec des scancodes Set 2. [Spécification HID 1.11, annexe B](https://www.usb.org/sites/default/files/hid1_11.pdf)

## Bail matériel QEMU

Le superviseur de laboratoire possède le canal de contrôle QEMU et les buffers à attribuer. Il découvre le contrôleur et son port, vérifie la topologie, les droits directionnels et l’absence de propriétaire concurrent. Il accepte les demandes de descripteurs appareil/configuration, SET_CONFIGURATION et SET_PROTOCOL Boot pour l’admission. L’interface utilisateur ne permet ni commande USB libre ni fourniture d’un TRB, d’une adresse physique, d’une longueur arbitraire ou d’un endpoint OUT.

Sur Q35, la racine VT-d vide est installée avant la première instruction du vCPU, dans une VM dont le remappeur est initialement libre. La relecture complète des tables et la trace du firmware précèdent la reprise des registres xHCI. Le reset du contrôleur réservé se déroule bus mastering désactivé. Après ExitBootServices, le noyau demande un bail par une boîte privée associée à son identité de démarrage. Le superviseur vérifie le symbole dans l’ELF effectivement chargé. Le noyau vérifie l’époque, le RID, le port, le slot, l’interface, le descripteur et les mappings avant de soumettre une lecture de huit octets. Un reçu 6C NOVALOGS ne participe à aucune de ces étapes.

La restitution exige une complétion attribuée à la demande en vol, l’arrêt de l’endpoint, la désactivation du slot, l’arrêt du contrôleur et les invalidations ciblées. Le noyau Q35 relit le cookie WAIT, les indices de file et l’absence des mappings. La perte du port, un délai dépassé ou un reçu incohérent conduit à la quarantaine. Les pages du banc restent réservées jusqu’à la destruction de la VM. Les droits PCI, MMIO et DMA demeurent dans la médiation de laboratoire. [Preuves et limites par architecture](validation/clavier-6d/rapport.md)

Sur ArmVirt, le banc place la racine PCIe du clavier derrière son propre SMMUv3. Avant la première instruction du vCPU, il impose l’abandon des transactions sans traduction sur cette racine. Le profil nominal réserve un port vide pendant le firmware et crée le contrôleur après ExitBootServices. Le noyau relit la configuration PCIe, la table des StreamID et les trois niveaux de traduction avant attribution. Il publie lui-même les TRB Interrupt IN et lit les complétions. Au retrait, il vérifie les six commandes d’invalidation et de synchronisation consommées, les index matériels et le retrait des traductions. Le contre-exemple du contrôleur déjà présent pendant le firmware est conservé.

Les deux noyaux exigent le type de bail privé `N6DHID01` et la concordance de l’époque. L’autorité de ce profil est le canal de supervision privé de cette VM et la mailbox noyau hors DMA. Le pilote n’a accès qu’à ses rapports et à son canal d’événements. Les clés et signatures de NOVALOGS restent propres au protocole de stockage. Une machine physique nécessiterait sa propre démonstration de propriété avant tout transfert.

## Essai en laboratoire

Depuis le worktree dédié, employer un dossier temporaire privé sur un volume disposant de 30 Gio de réserve. Le script utilise la chaîne Rust stable déjà installée, les cibles nues du projet, les firmwares QEMU habituels, Python 3.11 ou ultérieur, Limine et xorriso. Pour le chemin Q35 natif, indiquer le dossier `build` du modèle 5J vérifié. Les essais acquièrent le verrou QEMU partagé. Tous les supports du banc sont des fichiers ordinaires.

```sh
export NOVA_WORKTREES="$(dirname "$PWD")"
export NOVAOS_TMPDIR="$(mktemp -d "$NOVA_WORKTREES/tmp/clavier-6d.XXXXXXXX")"
export NOVA_BASE5J="$NOVA_WORKTREES/diagnostic-uefi-phase5j/novaOS/build"
sh novaOS/tests/input_6d/campagne.sh build
sh novaOS/tests/input_6d/campagne.sh interactive fr
```

Au prompt, saisir successivement `a`, `shift+q` et `alt_r+e`, une commande par ligne. Le clavier virtuel émet les événements USB et la session affiche **qA€**. Saisir `:fin` pour demander le retrait contrôlé. La commande `interactive us` sélectionne QWERTY. L’opérateur peut aussi ouvrir le témoin Q35 graphique avec `sh novaOS/tests/input_6d/campagne.sh graphical fr`, donner le focus à la fenêtre QEMU, taper puis appuyer sur Échap. Ce dernier parcours utilise i8042. Fermer la fenêtre après l’arrêt local.

Le parcours USB graphique AArch64 s’ouvre avec `sh novaOS/tests/input_6d/campagne.sh window fr` (ou `us`). Attendre `INPUT6D READY`, saisir dans la fenêtre QEMU, relâcher les touches puis appuyer sur Entrée dans le terminal de lancement pour retirer le bail. Échap ferme précocement la session et entraîne la quarantaine. Le témoin `window-test` utilise le même chemin en mode sans fenêtre et lit les pixels par QMP.

Les commandes `host`, `controllers`, `guests`, `native`, `arm`, `wrap` et `regression` exécutent les vérifications décrites dans le rapport. Après la campagne, conserver les seules preuves nécessaires dans un répertoire durable, puis supprimer uniquement le temporaire de cette campagne. La version officielle et les politiques STANDARD et RENFORCÉ conservent leur périmètre.
