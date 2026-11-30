# Relecture et reproduction / Verification and reproduction

### Relecture hors ligne / Offline verification

Depuis la racine du dépôt, ces commandes relisent les preuves déjà publiables. Aucun accord de modification de magasin ni lancement QEMU n’est requis. Run from the repository root. These checks use existing evidence and do not start a VM or create a firmware store.

```sh
d=novaOS/boot/preparation-a8
p=novaOS/docs/validation/a8-diagnostic-final
py5e=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
(cd "$p" && shasum -a 256 -c SHA256SUMS)
python3 -B "$d/relire_final.py"
"$py5e" -B -m unittest discover -s "$d" -p 'test_*.py'
python3 -B "$d/preuves.py" --police "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
python3 -B novaOS/tests/ethernet_pci/preuves.py
env PATH=/usr/bin:/bin:/opt/homebrew/bin /opt/homebrew/bin/python3 -B novaOS/tests/abi_registre.py
```

Le manifeste couvre aussi les journaux série, les compteurs QMP et les deux captures Ethernet du profil passif. Les deux écritures sont vérifiables dans le journal du modèle PCI. Les pixels ont été comparés octet par octet au PPM historique, conservé une seule fois. La relecture du socle ArmVirt décode les trames enregistrées par le pair indépendant. The manifest includes serial output, QMP counters and device traces. The pixel digest refers to the identical archived PPM. The ArmVirt reader independently decodes peer packets.

### Nouveau démarrage / Fresh run

**Un nouveau démarrage avec banque inscriptible nécessite une nouvelle décision explicite.** La copie du présent mandat a été supprimée. Le lanceur ne fabrique pas ses propres autorisations. Réserver au moins 30 Gio libres sur le volume de travail, utiliser uniquement l’image ordinaire vérifiée et le verrou commun. Garder l’original 5O compressé en lecture seule. La ROM QEMU attendue est identifiée dans le résultat nominal. En cas d’écart sur une base, arrêter la série immédiatement, conserver les empreintes et le journal d’erreur. Une répétition consomme un nouvel accord.

**A fresh writable-bank run requires new express approval.** The previous bank has been deleted. Keep a minimum of 30 GiB free, the original 5O archive read-only and the QEMU lock in use. The operator supplies decisions separately. A database mismatch stops the series immediately. Preserve the comparison and failure report. Each attempt consumes its own approval.

```sh
set -eu
d=novaOS/boot/preparation-a8
py5e=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
image=$(cd ../OS-archives/preparation-a8 && pwd -P)/novaos-a8-labo-4005560320.img
base=$(cd ../OS-build && pwd -P)
df -k "$base"
umask 077
r=$(mktemp -d "$base/diagnostic-final.XXXXXXXX")
mkdir "$r/stage"
"$py5e" -B -c 'import sys; from pathlib import Path; sys.path.insert(0,sys.argv[1]); from attribution_xhci import extraire; p=Path(sys.argv[3])/"BOOTX64.EFI"; p.open("xb").write(extraire(Path(sys.argv[2])))' "$d" "$image" "$r/stage"
"$py5e" -B "$d/modules_ovmf.py" /opt/homebrew/share/qemu/edk2-x86_64-secure-code.fd "$r/dxe" > "$r/modules.json"
NOVAOS_ACCORD_OVMF="$ACCORD_ADMISSION" "$py5e" -B "$d/magasin.py" copie-unique "$r/stage" "$r" > "$r/admission.json"
NOVAOS_ACCORD_OVMF="$ACCORD_NOMINAL" "$py5e" -B "$d/attribution_xhci.py" "$image" "$r/admission.fd" "$r/nominal" --variables-ordinaires > "$r/nominal.json"
NOVAOS_ACCORD_OVMF="$ACCORD_REFUS" "$py5e" -B "$d/attribution_xhci.py" "$image" "$r/admission.fd" "$r/refus" --variables-ordinaires --refus-pe > "$r/refus.json"
```

Chaque décision est représentée hors Git par un fichier JSON privé, sous un répertoire privé du titulaire. Les champs sont `version` (1), `profil`, `destination` absolue, `variables`, `entrees` et `expire_unix`. Pour `diagnostic-a8`, la destination est l’unique `admission.fd`, les variables sont `["db"]`, les entrées sont les SHA-256 `archive`, `pe` et `authenticode`. Pour `variables-ordinaires-a8`, les variables sont `[]` et les entrées sont `fichier` (SHA-256 actuel de cette même banque), `firmware`, `image` et `essai` (chemin absolu du répertoire réservé au démarrage). Émettre l’accord du refus après lecture du résultat nominal. Le lancement ferme QEMU avant le contrôle final et restaure le mode du fichier. Ne poursuivre qu’avec les six variables protégées conformes, le verrou libéré et l’original intact. Après relecture des mesures et vérification de l’absence de lecteur, supprimer uniquement la banque de cet essai, puis ses intermédiaires après archivage des preuves.

Each approval is a private JSON file held outside Git in a private directory. The fields above bind the action, its exact destination and inputs, allowed databases, and expiry. The ordinary-variable approval has an empty trust-database list and binds the current bank digest and new run directory. Issue the negative-run approval only after checking the nominal result. QEMU exits before the final policy check. Stop on any mismatch. After checking both sets of results, confirming lock release, the original digest and zero open readers, delete the single run-specific bank. Retain the minimum evidence and remove remaining temporary files.
