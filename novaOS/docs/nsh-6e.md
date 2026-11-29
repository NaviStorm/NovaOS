# Utiliser nsh depuis le clavier USB

[English manual](nsh-6e.en.md) · [Qualification](validation/nsh-6e/rapport.md) · [Contrat du clavier 6D](clavier-6d.md)

Le profil expérimental 6E démarre un véritable processus `nsh` en Ring 3 sur Q35 ou en EL0 sur ArmVirt. L’invite `nsh> ` accepte le clavier USB HID de la VM. Le banc acquiert le verrou QEMU et utilise des fichiers de disque fictifs. Il faut le modèle Q35 PIO et le firmware 5J qualifiés pour x86_64, ou le profil ArmVirt SMMUv3 pour AArch64. Les prérequis de construction figurent dans la [procédure du clavier](validation/clavier-6d/reproduction.md).

## Ouvrir une session de laboratoire

Depuis la racine du worktree dédié sous `OS-worktrees`, utiliser un terminal au premier plan. Le répertoire privé doit préserver 30 Gio libres. La construction est requise une fois par campagne.

```sh
export NOVAOS_TMPDIR="$(mktemp -d "$(dirname "$PWD")/tmp/nsh6e.XXXXXXXX")"
sh novaOS/tests/nsh_6e/campagne.sh build
python3 -B novaOS/tests/nsh_6e/session.py x86_64 fr console
```

Choisir `aarch64` pour ArmVirt et `us` pour QWERTY. Le programme hôte transmet les touches au clavier USB virtuel par QMP. La saisie n’entre jamais par le port série. Le terminal affiche la sortie série du shell. Sur ArmVirt, l’option `--window` donne le clavier à la fenêtre QEMU et affiche le framebuffer RAMFB. Sur Q35 PIO, utiliser la sortie du terminal hôte. Le framebuffer Limine dessiné par le noyau et la sortie de la carte VGA émulée sont distincts. Le lanceur interactif garde les frappes et les transcriptions hors des fichiers de résultats. Il restitue le statut de sortie de `nsh` au processus hôte. Une saisie collée dans le terminal n’est transmissible que si la disposition choisie peut la produire. Une séquence non représentable déclenche la cloche du terminal.

```text
nsh> echo Bonjour
Bonjour
nsh> false
nsh> echo $?
1
nsh> LANG=en
nsh> ls --version
```

## Édition et confidentialité

| Geste | Effet |
|---|---|
| Gauche, droite, début, fin | Déplacer le curseur dans la ligne. Les positions d’édition respectent les frontières des scalaires UTF-8. |
| Retour arrière, Suppr, saisie | Effacer à gauche, effacer sous le curseur ou insérer. AZERTY prend en charge notamment les accents morts et AltGr. |
| Tab, puis Tab | Compléter un nom disponible. Afficher les candidats si le préfixe reste ambigu. Les chemins exigent une capacité de volume. |
| Haut, bas | Parcourir l’historique privé. Revenir au-delà de l’entrée la plus récente restitue le brouillon et sa position. |
| Ctrl+C | Abandonner le brouillon ou interrompre l’interpréteur au prochain pas coopératif. `$?` vaut 130. |
| Ctrl+D | À l’invite vide, terminer la session. Dans une ligne, supprimer le caractère sous le curseur. En fin de ligne non vide, conserver la saisie. |
| Ctrl+L | Effacer l’écran et réafficher l’invite, la ligne et le curseur. |
| Ctrl+O sur invite vide | L’invite `[*]> ` indique une saisie masquée, continuations comprises. La complétion et le rappel sont suspendus pour cette ligne. |
| Ctrl+R | Autoriser explicitement la mémorisation de la ligne publique courante. Un argument confidentiel doit rester hors de ce mode. |
| Ctrl+] dans le terminal hôte | Demander le retrait du clavier. En mode fenêtre, utiliser Entrée dans le terminal hôte pour le retirer. |

Par défaut, l’historique du focus retient seulement les noms de commandes admises saisis seuls. Une ligne avec arguments exige Ctrl+R. Les lignes masquées et multilignes sont exclues. L’historique vit dans le processus jusqu’à sa sortie. La politique existante `NOVA_HISTORY_ENTRIES` vaut 64 par défaut et accepte zéro. L’édition de ligne hérite du contrat de 2 048 octets. Le protocole conserve ses quotas de message et le langage ses budgets d’analyse et d’exécution. La fenêtre d’édition utilise la largeur fournie par le terminal. Une commande telle que `echo` affiche intentionnellement son résultat, même si l’utilisateur a masqué la frappe. Une déconnexion ou une révocation abandonne le brouillon.

## Commandes et autorité

`help` énumère les commandes admises. L’interpréteur existant traite les variables, alias, conditions, boucles, tests, `nsh -c` et `exit`. `LANG=fr` et `LANG=en` choisissent les messages, indépendamment de la disposition. `man echo` et `man nsh` affichent les pages incorporées. `ls --help` et `ls --version` lancent l’ELF documentaire de l’utilitaire et attendent son statut. La version affichée provient du composant livré. La commande inconnue rend 127. Les opérations sur fichiers, les services de stockage et les pipelines demandant des capacités absentes sont refusés. Le bail NOVALOGS appartient au profil 6C distinct.

Le courtier 6D conserve les dix pages DMA et les contrôles de retrait. Le pilote utilisateur transforme les rapports HID en événements `input.events`. Le titulaire reçoit ces événements sur son endpoint privé. `nova_cli::focused_input` compose le texte, délivre les contrôles et rejette une autre génération. L’éditeur de ligne remet une ligne terminée à l’interpréteur. L’enfant documentaire reçoit uniquement les sorties autorisées. Le shell dispose de la présentation, du déplacement du curseur et du nettoyage de son écran. Les accès bruts au clavier, aux contrôleurs et au volume sont exclus de ce profil.

### Interface réutilisable pour une TUI

Le module Rust expérimental `nova_cli::focused_input` expose `Layout::{Fr, Us}`, `Focus`, `Decoder` et `Key`. Une TUI qui possède la racine d’entrée appelle `Focus::bootstrap(layout)`, puis `wait(ticks)`. Une TUI qui reçoit elle-même ses trames crée un `Decoder::new(layout)`, consomme `buffered()` avant chaque nouvelle trame, puis appelle `receive(kind, tag, frame)`. `closed()` signale une route définitivement retirée. `Key::Char(char)` transporte un scalaire. `Home`, `End`, `Up`, `Down`, `Left`, `Right`, `Delete`, `Erase`, `Tab` et `Enter` servent à l’édition. `Cancel`, `Eof`, `Clear`, `Private` et `Remember` demandent une action à l’application. `Ignore` permet d’écarter un événement consommé et `Invalid` de refuser une entrée.

[Contrat IPC et fiches bilingues](ipc-abi.md#terminal-interactif-6e) · [Exemples compilables](api-publiques/fiches/input) · [Mesures et limites](validation/nsh-6e/rapport.md)
