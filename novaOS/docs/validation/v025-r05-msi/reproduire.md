# Reproduction · Replay

[Rapport](README.md) · [Report](README.en.md) · [Clôture physique et relecture des 51 QR / Physical closure and 51-symbol replay](controle-photos.md)

Les captures et tests simulés sont des preuves de laboratoire. Le candidat privé reste passif. Le profil Ethernet actif est un binaire Q35 distinct avec liaison AF_UNIX privée sans pont, TAP ou accès IP extérieur. Arrêter sur refus de confinement.

Captures and simulations are laboratory evidence. The private candidate stays passive. Active Ethernet uses a separate Q35 binary and a private AF_UNIX link without bridge, TAP or external IP access. Stop on confinement refusal.

## Relecture sans VM · Offline verification

Depuis la racine du dépôt, utiliser Python 3.12 du banc (`LAB`), ImageMagick et la référence historique font8x8. Conserver les preuves voisines. La commande finale doit accepter le réseau du candidat, y compris les deux charges et la relecture distincte des 930 trames historiques. Définir `IMAGE=../OS-archives/v025-r05-msi/novaos-passif.img` avant le bloc pour vérifier aussi le fichier privé. Les collectes privées ne sont pas nécessaires à cette relecture publique.

From the repository root use the lab Python 3.12 interpreter (`LAB`), ImageMagick and the historical font8x8 reference. Keep the adjacent evidence directories. The final gate requires both current network loads and separate replay of the historical 930 frames. Optionally set `IMAGE=../OS-archives/v025-r05-msi/novaos-passif.img` before running the block to check the private file. Public replay needs no private inventories.


Pour le retour macOS, renseigner aussi `ARM_FAT_PYTHON` (Python du banc avec pyfatfs, virt-firmware et vérification Ed25519), disposer de Swift/Vision, libzstd, LLVM et du cache Cargo local. Le premier bloc crée un répertoire privé neuf de lecteurs sous OS-build, à retirer après contrôle. Aucun secret ni démarrage requis.

For macOS replay set ARM_FAT_PYTHON to the lab interpreter with pyfatfs, virt-firmware and Ed25519 verification. Installations are assumed to be available, including Swift/Vision, libzstd, LLVM and the local Cargo cache. Supply OUTILS or use a fresh private reader directory under OS-build. Remove intermediates after verification. No signing secret or VM is required.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR="${TMPDIR_LABO:-${TMPDIR:-/tmp}}"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
: "${ARM_FAT_PYTHON:?}" "${LAB:?}"
A="$PWD/novaOS/boot/preparation-a8"
T="$PWD/novaOS/tests/vtd_natif"
D=novaOS/docs/validation/v025-r05-msi
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1 && test -r "$1" || exit 1
police=$1
(cd "$D" && shasum -a 256 -c SHA256SUMS)
"$LAB" -B "$T/verifier_ecam.py" --geometrie "$D/../v025-geometrie-ecam"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py'
make -C novaOS abi-check
(cd novaOS/kernel/src/hardware/framebuffer && "$LAB" -B - <<'PYFONT'
import fine
data = fine.construire()
assert data == (fine.RACINE/"spleen-9x18.bin").read_bytes()
assert len(data) == 195*36
assert len({data[i:i+36] for i in range(0,len(data),36)}) == 194
PYFONT
)
"$LAB" -B "$A/verifier_hhdm.py" "$D" "$police"
"$LAB" -B "$T/verifier_attribution.py" "$D"
set -- "$D" "$police" --exiger-reseau
if test -n "${IMAGE:-}"; then set -- "$@" --image "$IMAGE"; fi
"$LAB" -B - "$T/verifier_bar.py" "$@" <<'PYREPLAY'
import json, subprocess, sys
from pathlib import Path
d = Path(sys.argv[2])
q = json.loads((d/"qualification.json").read_bytes())
c = json.loads((d/"construction.json").read_bytes())
if (q["image"] != "e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5" or
        q["stage"] != q["reconstruction"] or not c["comparaison_octet_par_octet"] or
        set(c["passif"]) != {"q35","reconstruction","archive"} or
        any(v != {"octets":4005560320,"sha256":q["image"]} for v in c["passif"].values())):
    raise SystemExit("Construction différente / build mismatch")
out = subprocess.check_output([sys.executable, "-B", *sys.argv[1:]], text=True)
print(out, end="")
body, marker, end = out.rpartition("\nQualification Ethernet active Q35 vérifiée")
if not marker or end.strip():
    raise SystemExit("Verdict Ethernet manquant / missing Ethernet verdict")
actual = json.loads(body[body.rindex("\n{\n"):])
if actual != json.loads((Path(sys.argv[2])/"mesures-reseau.json").read_bytes()):
    raise SystemExit("Mesures divergentes / measurement mismatch")
sys.path.insert(0,str(Path(sys.argv[1]).parent))
from collections import Counter
from zipfile import ZipFile
from verifier_bar import trames, LOCAL
def compte(d,profil):
    with ZipFile(d/"ethernet.zip") as z:
        frames=trames(z.read(profil+"/ethernet.pcap"))
    c,prev=Counter(),{}
    for f in frames:
        if f[6:12]!=LOCAL or f[12:14] not in (b"\x08\x00",b"\x86\xdd"):
            c["other"]+=1
            continue
        v=f[14]>>4
        h=4*(f[14]&15) if v==4 else 40
        if f[23 if v==4 else 20]!=6:
            c["other"]+=1
            continue
        t=f[14+h:]
        key=f[26:34]+t[:4] if v==4 else f[22:54]+t[:4]
        a=prev.get(key)
        b=prev[key]=(t[4:12],int.from_bytes(t[14:16],"big"))
        n=int.from_bytes(f[16:18] if v==4 else f[18:20],"big")-(h if v==4 else 0)-4*(t[12]>>4)
        kind="data" if n else "ctrl" if t[13]!=16 else "window" if a and a[0]==b[0] and a[1]<b[1] else "ack"
        c[str(v)+kind]+=1
    return c
for profil in ("suite","prolonge"):
    c=compte(d,profil)
    c.subtract(compte(d.parent/"v025-confinement",profil))
    print(profil,{k:x for k,x in sorted(c.items()) if x})

PYREPLAY
P="$(cd ../OS-build && pwd -P)"
F=novaOS/boot/collecte-pci
N=novaOS/boot/novalogs
O="${OUTILS:-$P/relecture-photos}"
if test -z "${OUTILS:-}"; then sh "$F/construire-lecteurs.sh" "$O"; fi
python3 -B "$A/test_pixels_regression.py"
python3 -B "$F/test_transport.py"
"$ARM_FAT_PYTHON" -B "$N/test_integrite.py"
G="$(mktemp -d "${REJEU_PARENT:-$P}/lecture-peg.XXXXXXXX")"
python3 -B "$F/verifier_planche.py" "$D" "$O" >"$G/planches-r05-msi.txt"
cmp "$D/planches.txt" "$G/planches-r05-msi.txt"
cat "$G/planches-r05-msi.txt"
"$ARM_FAT_PYTHON" -B "$N/verifier_groupe.py" "$D" "$O" "$O/lire-qr"
python3 -B "$F/verifier_reels.py" "$D/../vtd-correction-descripteurs-reels/preuves-q35.zip"
python3 -B "$D/verifier_dossier.py"
python3 -B "$F/verifier_lecture_cpu.py" "$D/peg-simulation.bin"
python3 -B "$N/emballer_cli.py" "$G/lecteur.pyz"
cmp "$D/novalogs.pyz" "$G/lecteur.pyz"
# Même stimulus ECAM avec deux lecteurs / Same ECAM stimulus with both readers
# Nécessite les objets Git historiques et Rust / Requires historical Git objects and Rust
python3 -B "$A/comparer_ecam.py" "$G" >"$G/ecam.txt"
cmp "$D/ecam.txt" "$G/ecam.txt"
printf 'Rejeu / Replay %s\n' "$G"
# Simulation contrôlée, sans firmware / Controlled replay without firmware
rustup run stable rustc --edition 2024 --test "$A/parcours_natif_tests.rs" -o "$G/parcours"
NOVA_FIXTURE_R05="$G/fixture.rs" NOVA_ANNEXE_PEG="$G/peg.bin" "$G/parcours" --nocapture --test-threads=1 >"$G/parcours.log"
cmp "$G/peg.bin" "$D/peg-simulation.bin"
python3 -B "$D/horloge.py" "$G/fixture.rs" >"$G/horloge.txt" 2>"$G/horloge.err"
cmp "$D/horloge-finale.txt" "$G/horloge.txt"
for arch in aarch64 x86_64; do
  rustup run stable rustc --edition 2024 --target "$arch-apple-darwin" --test \
    --cfg 'feature="live-admission-a8"' "$A/suivi_inventaire_tests.rs" -o "$G/suivi-$arch"
  "$G/suivi-$arch"
done
for generation in v025-collecte-groupee v025-attribution-pi v025-confinement v025-lecture-isolee; do
    "$LAB" -B "$T/verifier_bar.py" "$D/../$generation" "$police" --exiger-reseau
done
```

Retirer le seul dossier de rejeu indiqué après contrôle. Le fichier peg-simulation.bin est produit par les deux exécutions hôtes. Pour les données physiques antérieures, voir la [recette 4f137611](../v025-confinement/reproduire.md). Aucune acquisition supplémentaire ici.

After checking results remove only the reported replay folder. Both host runs produce peg-simulation.bin. See the [4f137611 recipe](../v025-confinement/reproduire.md) for earlier physical data. No new acquisition here.

### Origine des entrées privées / Private input provenance

Contrôle facultatif si les deux rapports originaux sont disponibles. Le script refuse un autre SHA et compare les listes ordonnées complètes des deux fonctions. Il n'exporte aucun rapport. / Optional with both original private reports. The script rejects any other digest and compares both full ordered word lists without exporting reports.

```sh
python3 -B novaOS/docs/validation/v025-lecture-isolee/origine.py ../OS-archives/v025-confinement/collectes
```

## Photos privées du lot / Private photographs

Avec les sept HEIC originaux en privé, vérifier visuellement les écrans STANDARD 5711, 5718 et 5721. Les commandes suivantes relisent uniquement les quatre autres images. Les coins utilisés pour redresser la case 23 sont propres à IMG_5720. La comparaison porte sur les octets après décodage. Le texte public contient numéros, nombres de pages, tailles et empreintes des rapports. Les originaux restent privés.

With the seven private HEIC originals, inspect STANDARD screens 5711, 5718 and 5721 visually. These commands decode only the other four images. The measured corners used to rectify tile 23 are specific to IMG_5720. Comparison covers decoded bytes. Only indices, page counts, sizes and report hashes are published. Originals stay private.

```sh
python3 -B "$D/photos.py" "${PHOTOS_PRIVEES:?}" "$O/lire-qr" "$G/prive" >"$G/releves.txt"
cmp "$D/releves.txt" "$G/releves.txt"
```

## Reconstruction sous Darwin · Darwin rebuild

Repartir des sources de [construction.json](construction.json) dans la révision du présent dossier. / Use the [recorded sources](construction.json) at the revision carrying this report.

Reprendre dans le même shell les [prérequis](../v025-attribution-native/reproduire.md) du banc local. Rust stable 1.99.1 avec les cibles Darwin, noyau et UEFI, Rosetta, outils Apple et LLVM, QEMU 11.1.4, magasins inactifs de référence et témoin Occupied. Définir `ARCHIVE_LIMINE` vers 10.8.5, `LAB` avec virt-firmware et `ARM_FAT_PYTHON` avec pyfatfs. Les objets Git historiques sont nécessaires aux différentiels et à la sonde des acteurs. Seule la régénération des projections par `projeter_pci.py` requiert les collectes privées. Sans elles, les tests compilés utilisent les fixtures publiques. Signaler le contrôle de provenance manquant et ne pas valider une reconstruction intégrale.

Continue in the same shell with the [local prerequisites](../v025-attribution-native/reproduire.md). Use stable Rust 1.99.1 including Darwin, kernel and UEFI targets, Rosetta, Apple and LLVM tools, QEMU 11.1.4, inactive reference stores and the Occupied control. Set `ARCHIVE_LIMINE` to 10.8.5, `LAB` with virt-firmware and `ARM_FAT_PYTHON` with pyfatfs. Differential readers and the actor probe need historical Git objects. Only projection regeneration by `projeter_pci.py` requires private collections. Compiled tests use the public fixtures. Without the private check, report incomplete provenance and rebuild.

Répertoires neufs, 30 Gio libres au minimum. Respecter les contrôles macOS. Chaque banc utilise le verrou partagé et sa seule copie inactive. Ne jamais démarrer deux campagnes ensemble. Le profil actif est exclusivement virtuel sur lien AF_UNIX privé. Arrêter sur refus, garder le motif, contrôler magasins et verrou, retirer les copies. Les temps, identifiants réseau, adresses et captures peuvent varier.

Use fresh directories and retain at least 30 GiB free. Respect macOS controls. Each bench uses the shared lock and a single inactive copy. Run campaigns sequentially. The active profile is virtual only over private AF_UNIX. Stop on denial, preserve the reason, check stores and lock and remove copies. Timings, network identifiers, addresses and captures may vary.


```sh
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR="${TMPDIR_LABO:-${TMPDIR:-/tmp}}"
A="$PWD/novaOS/boot/preparation-a8"
T="$PWD/novaOS/tests/vtd_natif"
set -- "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
test "$#" -eq 1 && test -r "$1" || exit 1
police=$1
export ARM_FAT_PYTHON
: "${ARM_FAT_PYTHON:?}" "${LAB:?}" "${ARCHIVE_LIMINE:?}"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export RUSTC="$(rustup which --toolchain stable rustc)"
P="$(cd ../OS-build && pwd -P)"
df -k "$P"
# Marge de reconstruction au-dessus de 30 Gio / rebuild headroom above 30 GiB
test "$(df -k "$P" | tail -1 | awk '{print $4}')" -gt 44040192
mkdir -p "$P/novalogs-usb-physique"
Q="$P/novalogs-usb-physique/r05-msi"
B="$P/vtd-remise-materielle"
test ! -e "$Q" && test ! -e "$B" && test ! -e "$P/novalogs-usb-physique/comparaison-finale" || exit 1
R="$P/r05-msi/essais"
test ! -e "$R" || exit 1
mkdir -p -m 700 "$R" "$B"
sh "$A/qualifier-pci-gcd.sh" "$Q" "$ARCHIVE_LIMINE" "$LAB"
cmp "$Q/hotes/peg-arm64.bin" "$Q/hotes/peg-x86_64.bin"
cmp "$Q/hotes/peg-arm64.bin" novaOS/docs/validation/v025-r05-msi/peg-simulation.bin
for arch in arm64 x86_64; do
  "$Q/hotes/parcours_natif-$arch" --nocapture --test-threads=1 >"$Q/hotes/releve-$arch.log"
done
python3 -B "$A/comparer_ecam.py" "$R" >"$R/ecam.log"
python3 -B "$A/comparer_dpc.py" "$R" >"$R/dpc.log"
python3 -B "$A/comparer_bar.py" "$R" >"$R/bar.log"
python3 -B "$A/comparer_sriov.py" "$R" >"$R/sriov.log"
python3 -B "$A/comparer_vsec.py" "$R" >"$R/vsec.log"
python3 -B "$A/comparer_inactif.py" "$R" >"$R/inactif.log"
python3 -B "$A/comparer_vc.py" "$R" >"$R/vc.log"
python3 -B "$A/projeter_pci.py" ../OS-archives >"$R/projections.log"
sh "$A/chargeur.sh" "$ARCHIVE_LIMINE" "$Q/limine-reproduction" --novalogs-usb
python3 -B "$A/candidat.py" "$Q/reproduction" "$Q/limine-reproduction" --photo-decodeurs
diff -qr "$Q/diagnostic/stage" "$Q/reproduction/stage"
python3 -B novaOS/boot/collecte-pci/verifier_pile.py "$Q/diagnostic/cargo/x86_64-unknown-none/release/novaos"
"$LAB" -B - "$Q/reproduction/stage" "$Q/reconstruite.img" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, 'novaOS/boot/novalogs')
from q35 import construire
print(construire(Path(sys.argv[2]), Path(sys.argv[1]), 4_005_560_320))
PY
cmp "$Q/reconstruite.img" "$Q"/photo-*/novaos-vtd.img
printf '%s  %s\n' e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5 "$Q/reconstruite.img" | shasum -a 256 -c -

C="$P/novalogs-usb-physique/comparaison-finale"
"$LAB" -B novaOS/boot/novalogs/usb/contre_epreuve_hhdm.py "$C" "$Q/diagnostic" "$ARCHIVE_LIMINE"
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build --offline --locked \
  --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
"$LAB" -B "$T/acteurs_pci.py" "$B/acteurs" "$Q/diagnostic" "$B/limine"
python3 -B novaOS/tests/ethernet_pci/hotes.py "$B/pilotes"
python3 -B novaOS/tests/ethernet_pci/vtd_collectes/qualifier.py "$B/collectes"
python3 -B novaOS/tests/ethernet_v1/qualifier_auto_hote.py "$B/services"
python3 -B novaOS/tests/ethernet_v1/qualifier_tcp_hote.py "$B/tcp"
"$LAB" -B -m unittest discover -s "$T" -p 'test_*.py' >"$B/oracles.log" 2>&1
for arch in aarch64 x86_64; do
  "$RUSTC" --edition 2024 --target "$arch-apple-darwin" -O "$T/modele_flux.rs" -o "$R/flux-$arch"
  "$LAB" -B "$T/modele_flux.py" "$R/flux-$arch" >"$R/flux-$arch.jsonl"
done
cmp "$R/flux-aarch64.jsonl" "$R/flux-x86_64.jsonl"
"$LAB" -B "$T/lot_ethernet.py" "$B" --double
test -s "$B/retrait.json" && test ! -e "$B/inactif/admission.fd" || exit 1
"$LAB" -B "$A/archiver_attribution.py" "$Q" "$B" "$B/preuves" "$police"
"$LAB" -B "$A/verifier_hhdm.py" "$B/preuves" "$police" --conserver "$C"
"$LAB" -B "$T/verifier_bar.py" "$B/preuves" "$police" --image "$Q/reconstruite.img" --rassembler "$R" "$B" --exiger-reseau >"$R/verification.log"
```

## NOVALOGS · Q35 uniquement / Q35 only

Recette séparée, répertoires neufs. Utiliser uniquement avec le signataire historique approuvé, fourni au banc par la variable privée CLE_RECUS_LABO. Ne jamais afficher ni archiver sa valeur. Définir OUTILS sur les lecteurs compilés. Le premier bloc public suffit pour rejouer les preuves sans clé. Vérifier les originaux et le retrait même sur erreur.

Separate run in fresh directories, only with the approved historical signer supplied privately to the bench via CLE_RECUS_LABO. Never print or archive its value. Point OUTILS at the compiled readers. The first block replays evidence without the key. Check originals and copy removal even on failure.


```sh
set -eu
umask 077
: "${CLE_RECUS_LABO:?}" "${ARM_FAT_PYTHON:?}" "${ARCHIVE_LIMINE:?}"
test -x "${OUTILS:?}/lire-qr"
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR="${TMPDIR_LABO:-${TMPDIR:-/tmp}}" CLE_RECUS_LABO
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export RUSTC="$(rustup which --toolchain stable rustc)"
P="$(cd ../OS-build && pwd -P)"
test "$(df -k "$P" | tail -1 | awk '{print $4}')" -gt 44040192
A="$PWD/novaOS/boot/preparation-a8"
N="$PWD/novaOS/boot/novalogs"
L="$ARCHIVE_LIMINE"
R="$P/r05-msi/mesure-usb"
test ! -e "$R"
J="$P/novalogs-export-natif/r05-msi"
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


À la clôture, vérifier les originaux et les retraits y compris après erreur. Relire les archives, leurs SHA-256 et l'image privée avant de retirer les seuls intermédiaires sans dépendance. Les preuves publiques de la présente livraison sont déjà figées. Ne pas les écraser lors d'un rejeu.

At close, verify originals and removals even on error. Read back archives, digests and the private image before removing only unneeded intermediates. Keep the published evidence intact during replay.

## Différentiel R05 sous Q35 / Q35 comparison

Exécuter depuis la racine dans un shell **zsh** neuf avec les mêmes prérequis. Le banc génère la même fixture que le test sans VM. Chaque extraction reçoit exactement la même sonde dans OS-build. Aucun worktree. Les journaux série des ELF instrumentés sont propres au laboratoire. La sonde lit les valeurs de la fixture en RAM dans la durée de vie d'un mapping réel du pont Q35 déjà attribué. Elle conserve les recherches d'alias, le verrou du tas, les retraits, le TSC, les IRQ et le démarrage des AP. Elle ajoute son coût et le parcours normal de Q35. Elle ne fait partie d'aucune entrée de l'image livrée.

Run from the repository root in a fresh **zsh** shell with the same prerequisites. This regenerates the offline fixture and adds the same probe to each extracted source tree under OS-build. The instrumented serial logs are lab evidence. The probe reads fixture RAM inside a real, already attributed Q35 host bridge mapping. Alias searches, heap lock, withdrawals, TSC, interrupts and AP launch are real guest operations. Probe and normal Q35 costs are additional. The shipped menu uses only the uninstrumented build.

```zsh
set -eu
set -o pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
P="$(cd ../OS-build && pwd -P)"
A=novaOS/boot/preparation-a8
N=novaOS/boot/novalogs
D=novaOS/docs/validation/v025-r05-msi
R="$P/rejeu-r05"
test "$(df -k "$P" | tail -1 | awk '{print $4}')" -gt 44040192
mkdir -m 700 "$R"
mkdir -p "$P/novalogs-usb-physique"
sh "$A/chargeur.sh" "$ARCHIVE_LIMINE" "$R/limine" --novalogs-usb
rustup run stable rustc --edition 2024 --test "$A/parcours_natif_tests.rs" -o "$R/parcours"
NOVA_FIXTURE_R05="$R/fixture.rs" NOVA_ANNEXE_PEG="$R/peg.bin" "$R/parcours" populations_entieres
cmp "$R/peg.bin" "$D/peg-simulation.bin"
for mode in avant_sonde defaut_sonde corrige; do
  case "$mode" in
    avant_sonde) rev=ccd78628b0c2e969dd0606ac6e4ce4157172b581 ;;
    defaut_sonde) rev=5ed7763da0ae53bf3a82e5e6f6cda0a43cb09c06 ;;
    corrige) rev=4b918caca3f00981efab436a09b8ca5dd5549698 ;;
  esac
  df -k "$R"
  S="$R/$mode/OS"
  U="$R/$mode/OS-build"
  mkdir -p "$S" "$U"
  git archive "$rev" components novaFS/src novaFS/Cargo.toml novaFS/Cargo.lock novaFS/build.rs novaFS/LICENSE novaOS/{.cargo,Cargo.toml,Cargo.lock,rust-toolchain.toml,LICENSE,abi,boot,kernel,libs,licenses,scripts,tests,user,third_party,firmware} | tar -x -C "$S"
  python3 -B "$A/rejeu_bar/instrumenter_r05.py" "$S" "$R/fixture.rs"
  python3 -B "$S/$A/candidat.py" "$U/diagnostic" "$R/limine" --photo-decodeurs >"$R/$mode.log" 2>&1
done
df -k "$R"
"$LAB" -B "$N/usb/r05_q35.py" "$P/novalogs-usb-physique/r05-comparaison" \
  --cas precedent "$R/avant_sonde/OS-build/diagnostic" \
  --cas temoin "$R/defaut_sonde/OS-build/diagnostic" \
  --cas corrige "$R/corrige/OS-build/diagnostic" >"$R/ab2.log" 2>&1
```

Une seule copie inactive par campagne sous le verrou commun. Le témoin court emploie le même ELF que le témoin en défaut. Comparer les trois noyaux à 16 Gio. Si le débit de traduction du nouvel hôte ne sépare pas les deux parcours, le script conserve la série et adapte uniquement la RAM, jusqu'à deux séries supplémentaires sous le même verrou. Un échec à reproduire reste explicite. Relever la première IRQ tardive et les cas de refus. La dérogation ponctuelle de ce lot est consommée.

A single inactive copy is used under the shared lock. The low-memory control uses the same ELF as the failing control. Compare all three kernels at 16 GiB. If host translation speed does not separate the paths, the script keeps the first series and varies only RAM for up to two further series under that lock. Failure to reproduce is explicit. Record the first late IRQ and refusals. The one-off replacement approval for this delivery has been consumed.

Pour la comparaison historique facultative, extraire les deux premières révisions comme ci-dessus dans deux nouveaux dossiers privés, omettre l'instrumentation et reconstruire les deux arbres avec `candidat.py`. Donner les deux chemins de `stage/NOVAOS.ELF` dans l'ordre ancien, défaillant. Comparer les empreintes d'origine et l'étendue des différences de reconstruction. Retirer les seules sorties propres au rejeu après contrôle des preuves et des dépendances.

For optional historical comparison, extract the first two revisions as above into two fresh private directories, omit instrumentation and rebuild both trees with `candidat.py`. Supply their `stage/NOVAOS.ELF` paths in working then failing order. Compare original hashes and scope of rebuild differences. Remove only replay intermediates after checking evidence and dependencies.

```sh
"$LAB" -B "$D/comparer_images.py" ../OS-archives "${ELF_ANCIEN:?}" "${ELF_DEFAILLANT:?}"
```
