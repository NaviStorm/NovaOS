# NOVALOGS v2 et secours optique / NOVALOGS v2 and optical fallback

[FR](README.md) · [EN](README.en.md) · [Sources](references.md) · [Mesures Q35](preuves-natives-v2.zip) · [Pixels](secours-gop.zip) · [Retour macOS](retour-usb.txt)

## Décision

**Retenir B, le dépôt natif après ExitBootServices.** Le noyau ajoute à l'instantané EFI le bilan, les fonctions et les unités effectivement observées après la remise (types 12 à 14). Cette même suite d'octets alimente désormais les deux sorties. Le profil de laboratoire essaie le dépôt en premier, sans intervention. Il exige une annexe complète et un bail valide. Un refus conserve la voie optique. Une collecte de secours limitée à EFI doit être identifiée comme telle.

**A, écriture avant ExitBootServices**, pourrait réutiliser le handle de l'image, remonter le chemin exact au parent disque et confronter GPT primaire et secondaire, FAT, média et emplacements préalloués. Il faudrait encore prouver identité continue, contrôle des secteurs, effets du firmware, FLUSH et relecture. Simple File System peut toucher les métadonnées. Même un écrivain Block I/O contraint ne récupère ni les différences après EFI ni les vetos observés par le noyau. Les dix différences des deux films rendent cette perte concrète. Aucun chemin d'écriture EFI ajouté.

**B** réutilise le courtier, le transport BOT et les contrôles de la phase qualifiée. Sur Q35 instrumenté seulement, le laboratoire lie le défi frais après sortie EFI, la VM, le noyau, les tables, le port, le domaine, la génération, le média et les étendues réservées au reçu Ed25519 v2. La clé privée reste dans le banc. Le contrat 5Q demeure limité à sa fonction historique. Le marqueur final occupe un secteur distinct. Avant ce marqueur, toute erreur arrête le dépôt. Si son propre acquittement devient incertain, traiter le résultat comme indéterminé et vérifier à la relecture. Ne jamais recommencer aveuglément.

**Blocage physique.** Il manque une preuve locale continue depuis le support amorcé jusqu'au même port, à la même unité logique et à la même incarnation après la remise. Il faut aussi démontrer l'attribution MMIO, l'exclusivité xHCI, l'isolation des autres fonctions, les traductions et interruptions, le drainage des anneaux hérités, la stabilité de la géométrie et la persistance réelle de la clé. Le nom, le GUID, une empreinte de contenu ou le signataire Q35 ne remplissent pas ces conditions. La clé passive livrée n'incorpore aucun droit d'écriture. Aucune demande d'activation physique à ce stade.

## Decision

**Select B, native post-ExitBootServices deposit.** The kernel appends the actual post-handoff summary, functions and units (types 12–14) to the EFI snapshot. Both outputs now consume the same bytes. The laboratory profile automatically tries storage first, requiring the complete extension and a valid lease. Failure leaves optical recovery available. Treat an EFI-only fallback as partial.

**A, before ExitBootServices**, would require tracing the loaded image handle to its exact parent disk, checking both GPT copies, FAT, media and preallocated slots. Identity continuity, sector bounds, firmware effects, flush and readback would still need proof. Simple File System can update metadata. Even constrained Block I/O misses later changes and kernel vetoes. The two films show ten differences. No EFI writer was added.

**B** reuses the broker, BOT path and previous checks. Only the instrumented Q35 laboratory binds the fresh post-exit challenge, VM, kernel, tables, port, domain, generation, medium and exact extents to an Ed25519 v2 receipt. The private key stays with the harness. Historical 5Q retains its original scope. The final marker occupies a separate sector. Errors before the marker stop publication. An uncertain acknowledgement of the marker itself requires reconciliation by readback before any retry.

**Physical blocker.** Both PCs lack continuous proof that the boot medium still occupies the same port and logical unit in the same incarnation. Also require proven MMIO ownership, exclusive xHCI, peer isolation, translations and interrupts, inherited ring drain, stable geometry and actual media durability. Labels, GUIDs, content hashes and laboratory signatures cannot supply that evidence. The passive candidate has no write authority. No physical activation is requested.

## Résultats du profil distinct de laboratoire / Separate laboratory profile

Q35, disque virtuel de 68 Mio, BOOT0001. Huit démarrages indépendants, chacun avec son incarnation de support. Dans le nominal, un même démarrage va de l'entrée EFI à l'arrêt du noyau. Les 43 entrées Boot Services surveillées ne sont plus appelées après la sortie réussie. La preuve combine points d'arrêt, observations QMP, BOT, journal du gardien NBD, images entières et relecture macOS. / Eight independent boots on a 68 MiB virtual disk. One nominal boot spans EFI entry to kernel halt. None of the 43 watched Boot Services entries was called after successful exit. Breakpoints, QMP, BOT, NBD guard records, whole images and macOS replay cross-check the result.

| Ordre / order | Fichier / file | Octets utiles / payload | LBA modifiés inclus / changed inclusive |
|---:|---|---:|---|
| 1 | RAPPORT.JSON | 4 095 | 70706–70713 |
| 2 | JOURNAL.TXT | 1 700 | 70770–70773 |
| 3 | COLLECTE.BIN | 5 766 | 70898–70909 |
| 4 | MANIFEST.JSON | 164 | 72947–72950 |
| 5 | SHA256SUMS | 316 | 72951 |

- **12 041 octets utiles, 29 secteurs de 512 octets**. Huit séquences WRITE(10), SYNCHRONIZE CACHE(10) acquitté, READ(10) et comparaison. Huit synchronisations du gardien. Le marqueur est écrit en dernier. **117,631 ms** entre première écriture et dernière relecture, **165,477 ms** entre remise et arrêt, mesures ponctuelles du banc. / Eight acknowledged write, flush and readback sequences, eight guard syncs, marker last. Single-run timings from first write to last readback and from handoff to halt respectively.
- SHA-256 avant / before `b62938e66151b98235252f554a0669efbf05dfc17e3e27f5b5090daa14c3a3c7`
  SHA-256 après / after `05826f306f7128e56a460a5b24e179defdd685a443fc7a8e0e5ffbe9e6c49534`.
- La reconstruction de l'image entière à partir de ces seules écritures retrouve le second SHA. Aucun changement ailleurs, y compris GPT et NOVAOS. Compteurs internes SATA/NVMe nuls dans la fenêtre observée. Les sommes des cinq fichiers figurent dans `nominal/mesure.json`. / Replaying only those writes reproduces the final whole-image hash. No other sectors changed, including GPT and NOVAOS. Internal SATA/NVMe counters stayed zero in the measured interval. See the same file for individual hashes.
- Défi rejoué, échéance dépassée, signature altérée, autre incarnation, emplacement occupé et remplacement de média ont chacun donné zéro écriture. Un échec injecté de la première synchronisation laisse quatre secteurs écrits, aucun marqueur et un état interrompu. Les sept planches relues par Vision restituent exactement le même rapport de cette topologie déterministe (8 fonctions, 1 unité). Une altération locale du rapport est refusée. / Replay, expiry, bad signature, wrong incarnation, occupied slot and substitution produced zero writes each. First flush failure left four sectors written, no marker and an interrupted slot. All seven Vision captures match the deterministic nominal report byte for byte. Reader tampering tests reject a modified report.
- Au nominal, progression de 64 événements et des deux files de données, aucun transfert en vol, xHCI arrêté, interruptions contrôleur coupées, tables contrôlées. **BME reste positionné et les cadres restent réservés jusqu'à destruction de la VM.** Aucun réemploi ni retrait complet des traductions revendiqué. L'acquittement du disque virtuel ne qualifie pas une coupure électrique de clé physique. / Nominally both data queues advanced, with 64 events, no in-flight transfer, halted xHCI, controller interrupts off and checked translations. **BME stays set. Frames remain reserved until VM destruction.** No claim of full mapping revocation, page reuse or physical power-loss tolerance.

## Retour sur Mac / Reading on macOS

[Lecteur autonome Python 3](novalogs.pyz). Après autorisation future et dépôt réel, rebrancher le support et vérifier le point de montage. La première commande recense les emplacements. Remplacer BOOT0001 par l'emplacement valide annoncé et choisir un nouveau dossier **sur le Mac**. Le lecteur cible uniquement les fichiers préalloués, sans parcourir les disques. Aucun agent de montage automatique installé. Le rebranchement seul permettra de retrouver les fichiers dans Finder si le dépôt est admis. Actuellement, utiliser [les photos](photos.md) pour la clé passive.

After future authorisation and an actual deposit, reconnect, check the mount point and list slots with the first command. Substitute a valid reported slot and a fresh **Mac-side** directory. The reader accesses only the expected files. No background mount agent is installed. Finder will expose files on reconnection when storage is admitted. Use the [photo path](photos.md) for the current passive candidate.

```sh
set -eu
D=novaOS/docs/validation/v025-collecte-groupee
python3 "$D/novalogs.pyz" verifier /Volumes/NOVALOGS
python3 "$D/novalogs.pyz" analyser /Volumes/NOVALOGS --boot BOOT0001
python3 "$D/novalogs.pyz" extraire /Volumes/NOVALOGS --boot BOOT0001 --sortie "$HOME/Downloads/NovaOS-lecture-01"
```

## Reproduction / Replay

[Relecture publique sans clé ni VM](reproduire.md). L'archive des quatre fichiers d'étage permet de reconstruire le support virtuel vierge exact pour la comparaison intégrale. Ne pas installer cet étage sur une clé. La preuve concerne les relevés disponibles au moment du dépôt. Le résultat du dépôt lui-même est contrôlé séparément par le banc. / Public replay requires neither signer nor VM. The four stage files reconstruct the exact blank virtual medium for whole-image verification. Never install the laboratory stage on a stick. The report covers observations available at deposit time. The harness measures the deposit outcome separately.

Nouvelle exécution exclusivement dans le laboratoire autorisé. Reprendre les prérequis de reconstruction, le banc 5J/6C, le magasin 5M inactif et l'interface de signature privée existante via `CLE_RECUS_LABO`. Ne jamais enregistrer sa valeur. Respecter le verrou et contrôler les originaux, les quatre bases avant et après chaque démarrage et la destruction de la copie unique, même sur échec. Une nouvelle exécution produit d'autres défis et empreintes finales. / Fresh runs are restricted to the authorised lab. Use rebuild prerequisites, 5J/6C equipment, inactive 5M store and the existing private signing interface. Never log its value. Enforce the lock, original hashes, four trust databases around every boot and single-copy removal even on failure. Fresh challenges change final hashes.

```sh
set -eu
umask 077
: "${CLE_RECUS_LABO:?}" "${ARM_FAT_PYTHON:?}" "${ARCHIVE_LIMINE:?}"
test -x "${OUTILS:?}/lire-qr"
export PYTHONDONTWRITEBYTECODE=1 CLE_RECUS_LABO
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export RUSTC="$(rustup which --toolchain stable rustc)"
P="$(cd ../OS-build && pwd -P)"
test "$(df -k "$P" | tail -1 | awk '{print $4}')" -gt 44040192
A="$PWD/novaOS/boot/preparation-a8"
N="$PWD/novaOS/boot/novalogs"
L="$ARCHIVE_LIMINE"
R="$P/collecte-groupee/mesure-usb"
test ! -e "$R"
J="$P/novalogs-export-natif/groupe-final"
mkdir -p "$R"
mkdir -p -m 700 "$P/novalogs-export-natif"; mkdir -m 700 "$J"
sh "$A/chargeur.sh" "$L" "$J/limine" >"$R/chargeur-v2.log" 2>&1
python3 -B "$A/candidat.py" "$J/diagnostic" "$J/limine" --novalogs-q35 >"$R/compilation-v2.log" 2>&1 || { tail -20 "$R/compilation-v2.log"; exit 1; }
ls -l "$J/diagnostic/stage"
fw=../OS-worktrees/archives-live-noyau-phase6c/OVMF_CODE-labo.fd
controle(){ printf '%s  %s\n' a4132996f10655e34692e520873bd6062512e01f3664527e6c1cdb52bac10f2a "$fw"|shasum -a 256 -c -; }
controle
test ! -e ../OS-worktrees/.qualification-utilitaires-exclusive.lock
ret=0
"$ARM_FAT_PYTHON" -B "$N/q35.py" "$J" --native-v2 >"$R/q35-v2.log" 2>&1 || ret=$?
controle
test ! -e "$J/admission.fd" && test ! -e ../OS-worktrees/.qualification-utilitaires-exclusive.lock || exit 2
if test "$ret" != 0; then tail -20 "$R/q35-v2.log"|cut -c1-230; exit "$ret"; fi
"$ARM_FAT_PYTHON" -B "$N/verifier_natif.py" archiver "$J" "$J/preuves-natives-v2.zip"
"$ARM_FAT_PYTHON" -B "$N/verifier_natif.py" verifier "$J/diagnostic.img" "$J/preuves-natives-v2.zip"
"$ARM_FAT_PYTHON" -B "$N/test_image.py" "$J/diagnostic.img"
python3 -B novaOS/boot/collecte-pci/verifier_pile.py "$J/diagnostic/cargo/x86_64-unknown-none/release/novaos"
# Dossier neuf, indépendant du dépôt / Fresh, separate proof directory.
D="$R/retour-neuf"
test ! -e "$D"
mkdir -p "$D"
cp "$J/preuves-natives-v2.zip" "$D/"
python3 -B - "$J" "$D" <<'PY'
import sys,zipfile,subprocess
from pathlib import Path
j,d=map(Path,sys.argv[1:])
for nom in ['etage-laboratoire','secours-gop']:
 with zipfile.ZipFile(d/(nom+'.zip'),'x') as z:
  def put(n,b):z.writestr(zipfile.ZipInfo(n,(2000,1,1,0,0,0)),b,compress_type=zipfile.ZIP_DEFLATED)
  if nom.startswith('etage'):
   for f in sorted((j/'diagnostic/stage').iterdir()):put(f.name,f.read_bytes())
  else:
   for f in sorted(j.glob('v2-*/secours.ppm')):
    put(f.parent.name[3:]+'.png',subprocess.check_output(['magick',f,'-strip','png:-']))
   assert len(z.namelist())==7
PY
python3 -B "$N/emballer_cli.py" "$D/novalogs.pyz"
"$ARM_FAT_PYTHON" -B "$N/verifier_groupe.py" "$D" "$R" "${OUTILS:?}/lire-qr" >"$R/retour-usb.log" 2>&1
cat "$R/retour-usb.log"
```

Définir `OUTILS` vers les lecteurs construits dans la recette publique avant ce dernier bloc. Conserver les preuves et retirer uniquement les temporaires privés vérifiés. / Set `OUTILS` to the public recipe's reader directory before that block. Preserve verified evidence and remove only disposable private intermediates.
