# Reproduction · Replay

[Rapport](README.md) · [Report](README.en.md)

Les captures et tests simulés sont des preuves de laboratoire. Le candidat privé reste passif. Le profil Ethernet actif est un binaire Q35 distinct avec liaison AF_UNIX privée sans pont, TAP ou accès IP extérieur. Arrêter sur refus de confinement.

Captures and simulations are laboratory evidence. The private candidate stays passive. Active Ethernet uses a separate Q35 binary and a private AF_UNIX link without bridge, TAP or external IP access. Stop on confinement refusal.

## Relecture sans VM · Offline verification

Depuis la racine du dépôt, utiliser Python 3.12 du banc (`LAB`), ImageMagick et la référence historique font8x8. Conserver les preuves voisines. La commande finale doit accepter le réseau du candidat, y compris les deux charges et la relecture distincte des 930 trames historiques. Définir `IMAGE=../OS-archives/v025-collecte-groupee/novaos-passif.img` avant le bloc pour vérifier aussi le fichier privé. Les collectes privées ne sont pas nécessaires à cette relecture publique.

From the repository root use the lab Python 3.12 interpreter (`LAB`), ImageMagick and the historical font8x8 reference. Keep the adjacent evidence directories. The final gate requires both current network loads and separate replay of the historical 930 frames. Optionally set `IMAGE=../OS-archives/v025-collecte-groupee/novaos-passif.img` before running the block to check the private file. Public replay needs no private inventories.


Pour le retour macOS, renseigner aussi `ARM_FAT_PYTHON` (Python du banc avec pyfatfs, virt-firmware et vérification Ed25519), disposer de Swift/Vision, libzstd, LLVM et du cache Cargo local. Le premier bloc crée un répertoire privé neuf de lecteurs sous OS-build, à retirer après contrôle. Aucun secret ni démarrage requis. Les mesures sur les deux rapports privés se reproduisent séparément avec `mesurer_photos.py OUTILS COLLECTES SORTIE_JSON`. Les photographies simulées ne qualifient aucune caméra.

For macOS replay also set `ARM_FAT_PYTHON` to the lab Python with pyfatfs, virt-firmware and Ed25519 verification. Use Swift/Vision, the decoder's Zstandard library, LLVM and the local Cargo cache. The first block creates a fresh private reader directory in OS-build. Remove it after verification. No secret or boot required. To repeat the private report measurements run `mesurer_photos.py TOOLS COLLECTIONS OUTPUT_JSON`. Simulated photographs do not qualify a camera.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
: "${ARM_FAT_PYTHON:?}" "${LAB:?}"
A="$PWD/novaOS/boot/preparation-a8"
T="$PWD/novaOS/tests/vtd_natif"
D=novaOS/docs/validation/v025-collecte-groupee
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
if (q["image"] != "3415574ccd79241d2a7ff5a11f96271a7817b6ceee2600d14bf7eec2d72df58b" or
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
from verifier_bar import ventilation, trames, LOCAL
from collections import Counter
from zipfile import ZipFile
for nom in ("v025-dpc-vsec", "v025-collecte-groupee"):
    with ZipFile(d.parent/nom/"ethernet.zip") as z:
        brut=z.read("suite/ethernet.pcap")
        print(nom, ventilation(brut))
        c=Counter()
        avant={}
        for f in trames(brut):
            if f[6:12]!=LOCAL or f[12:14]!=b"\x08\x00" or f[23]!=6:
                continue
            t=f[14+4*(f[14]&15):]
            k=f[26:34]+t[:4]
            v=t[4:12],int.from_bytes(t[14:16],"big")
            a=avant.get(k)
            avant[k]=v
            n=int.from_bytes(f[16:18],"big")-4*((f[14]&15)+(t[12]>>4))
            c["data" if n else "ctrl" if t[13]!=16 else "window" if a and a[0]==v[0] and a[1]<v[1] else "ack"]+=1
        print("TCP4",dict(c))
PYREPLAY
P="$(cd ../OS-build && pwd -P)"
F=novaOS/boot/collecte-pci
N=novaOS/boot/novalogs
O="${OUTILS:-$P/relecture-photos}"
if test -z "${OUTILS:-}"; then sh "$F/construire-lecteurs.sh" "$O"; fi
python3 -B "$F/test_transport.py"
"$ARM_FAT_PYTHON" -B "$N/test_integrite.py"
python3 -B "$F/verifier_planche.py" "$D" "$O"
"$ARM_FAT_PYTHON" -B "$N/verifier_groupe.py" "$D" "$O" "$O/lire-qr"
python3 -B - "$D" "$O" "$F" <<'PYOPT'
from pathlib import Path
import sys, tempfile, json, zipfile
d, o, f = map(Path, sys.argv[1:])
sys.path.insert(0,str(f.resolve()))
from photos import lire
from relire import assembler
with tempfile.TemporaryDirectory(dir=o) as t:
    p=Path(t)
    images=[]
    with zipfile.ZipFile(d/"temoin-nvp1.zip") as z:
        for i in range(1,16):
            x=p/f"qr-{i:04}.png"
            x.write_bytes(z.read(x.name))
            images.append(x)
    with zipfile.ZipFile(d/"traces.zip") as z:
        assert lire(o/"lire-qr",images)==assembler(z.read("pages-qr.txt").decode().splitlines())
    print("NVP1 = NVP2")
m=json.loads((d/"controles-5m.json").read_text())
assert {k:len(v["banques"]) for k,v in m.items()}=={
    "collecte-groupee":8,"groupe-qr":2,"sans-console":2,"groupe-final":8,"gop":8}
for v in m.values():
    assert v["copie_absente"] and v["original_apres"]==json.loads((d/"qualification.json").read_text())["original"]
    for b in v["banques"].values():
        assert b["avant"]["bases"]==b["apres"]["bases"]
        assert set(b["avant"]["bases"])>={"PK","KEK","db","dbx"}
with zipfile.ZipFile(d/"preuves-natives-v2.zip") as z:
    assert json.loads(z.read("banques-v2.json"))["banques"]==m["gop"]["banques"]
for machine, cas in json.loads((d/"mesures-qr.json").read_text()).items():
    assert machine in ("5684","5687")
    for grille in ("1920x1080","1366x768","1024x768"):
        z, = (v for v in cas[grille] if v["codec"]=="zstd")
        assert z["qr"]==2 and all(e["etat"]=="OK" for e in z["essais"].values())
PYOPT
```

La relecture impose le SHA de ce candidat. Elle régénère en mémoire la table des versions à partir du TSV et vérifie sa conformité. Le manifeste de construction consigne les deux comparaisons par octets effectuées avant nettoyage. La relecture publique vérifie ce relevé et les composants enregistrés. Seule la reconstruction permet de refaire les comparaisons intégrales. La ventilation sépare les types de trames.

Le premier bloc vérifie aussi les témoins de retrait MSI-X et les mutations de la trace. La police 9 × 18 reste une référence historique et un dessin utilisé à d'autres résolutions. Le contrôle de la matrice native Full HD figure dans le manifeste des sources, les journaux des deux hôtes et la relecture des pixels. Les résultats publiés sont liés au code de cette livraison. Utiliser cette révision pour les relire après une évolution du lecteur.

Replay pins this candidate digest. It regenerates the version table from TSV in memory and checks equality. The build manifest records both byte comparisons performed before cleanup. Public replay checks the record and the component manifests. Repeat the build to repeat the full comparisons. Frame counts are broken down by type.

The first block also verifies MSI-X teardown controls and trace mutations. The 9 × 18 font remains a historical reference and is used at other resolutions. The native Full HD bitmap is checked through the source manifest, both host logs and pixel replay. Published results refer to this revision. Use it for replay if the reader subsequently changes.

## Reconstruction sous Darwin · Darwin rebuild

Utiliser la révision contenant ce rapport et les sources identifiées dans [construction.json](construction.json). Les trois entrées et tous les correctifs partagent le même candidat passif. Le contrôle de reproductibilité reconstruit séparément le chargeur et le noyau. Les témoins de défaut HHDM et les produits actifs sont distincts. Les archives des campagnes précédentes restent requises pour la relecture. Conserver les variables et outils ci-dessus. La deuxième partie crée des sorties neuves sous OS-build. Archiver et vérifier les preuves, les deux comparaisons et la seule image passive à conserver avant nettoyage.

Use the revision containing this report and the source identified in [construction.json](construction.json). All three entries and all fixes share one passive candidate. The reproducibility check rebuilds loader and kernel separately. HHDM fault controls and active products are distinct. Keep earlier evidence for replay. Retain the shell variables and tools above. Part two creates fresh outputs under OS-build. Archive and verify the evidence, both comparisons and the single retained passive image before cleanup.

Reprendre dans le même shell les [prérequis](../v025-attribution-native/reproduire.md) du banc local. Rust stable 1.99.1 avec les cibles Darwin, noyau et UEFI, Rosetta, outils Apple et LLVM, QEMU 11.1.4, magasins inactifs de référence et témoin Occupied. Définir `ARCHIVE_LIMINE` vers 10.8.5, `LAB` avec virt-firmware et `ARM_FAT_PYTHON` avec pyfatfs. Les objets Git historiques sont nécessaires aux différentiels et à la sonde des acteurs. Seule la régénération des projections par `projeter_pci.py` requiert les collectes privées. Sans elles, les tests compilés utilisent les fixtures publiques. Signaler le contrôle de provenance manquant et ne pas valider une reconstruction intégrale.

Continue in the same shell with the [local prerequisites](../v025-attribution-native/reproduire.md). Use stable Rust 1.99.1 including Darwin, kernel and UEFI targets, Rosetta, Apple and LLVM tools, QEMU 11.1.4, inactive reference stores and the Occupied control. Set `ARCHIVE_LIMINE` to 10.8.5, `LAB` with virt-firmware and `ARM_FAT_PYTHON` with pyfatfs. Differential readers and the actor probe need historical Git objects. Projection regeneration requires the private collections. The separate family check reads the pinned Linux tree. Compiled tests use the public fixtures. Without the private check, report incomplete provenance and rebuild.

Répertoires neufs, 30 Gio libres au minimum. Respecter les contrôles macOS. Chaque banc utilise le verrou partagé et sa seule copie inactive. Ne jamais démarrer deux campagnes ensemble. Le profil actif est exclusivement virtuel sur lien AF_UNIX privé. Arrêter sur refus, garder le motif, contrôler magasins et verrou, retirer les copies. Les temps, identifiants réseau, adresses et captures peuvent varier.

Use fresh directories and retain at least 30 GiB free. Respect macOS controls. Each bench uses the shared lock and a single inactive copy. Run campaigns sequentially. The active profile is virtual only over private AF_UNIX. Stop on denial, preserve the reason, check stores and lock and remove copies. Timings, network identifiers, addresses and captures may vary.


Pour les contrôles privés additionnels, lancer `python3 -B "$A/projeter_groupe.py" ../OS-archives/v025-collecte-groupee/collectes` et `python3 -B "$A/verifier_famille.py" --linux /Volumes/LinuxSources/linux`. Pour le banc de dépôt distinct, suivre [la recette USB](usb.md). Si TMPDIR est trop long pour les sockets Unix des tests, choisir un répertoire temporaire privé court.

For the additional private checks, use the two commands above. Run the separate deposit bench as described in [USB replay](usb.md). Use a short private TMPDIR if Unix socket names exceed the host limit.

```sh
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1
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
Q="$P/novalogs-usb-physique/collecte-groupee"
B="$P/vtd-remise-materielle"
test ! -e "$Q" && test ! -e "$B" && test ! -e "$P/novalogs-usb-physique/comparaison-finale" || exit 1
R="$P/collecte-groupee/essais"
test ! -e "$R" || exit 1
mkdir -p "$P/collecte-groupee"
mkdir -m 700 "$R" "$B"
sh "$A/qualifier-pci-gcd.sh" "$Q" "$ARCHIVE_LIMINE" "$LAB"
for arch in arm64 x86_64; do
  "$Q/hotes/parcours_natif-$arch" --nocapture --test-threads=1 >"$Q/hotes/releve-$arch.log"
done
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
printf '%s  %s\n' 3415574ccd79241d2a7ff5a11f96271a7817b6ceee2600d14bf7eec2d72df58b "$Q/reconstruite.img" | shasum -a 256 -c -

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

À la clôture, vérifier les originaux et les retraits y compris après erreur. Relire les archives, leurs SHA-256 et l'image privée avant de retirer les seuls intermédiaires sans dépendance. Les preuves publiques de la présente livraison sont déjà figées. Ne pas les écraser lors d'un rejeu.

At close, verify originals and removals even on error. Read back archives, digests and the private image before removing only unneeded intermediates. Keep the published evidence intact during replay.


Les quatre empreintes de la reconstruction de contrôle sont produites par `shasum -a 256 BOOTX64.EFI NOVAOS.ELF TIERS.TXT limine.conf` dans le répertoire stage. Elles sont comparées au manifeste. Pour l'essai MSI-X ciblé corrigé, appliquer aussi la fonction `verifier` de `drainage_msix.py` à l'objet ovmf du contrôle et à la trace QEMU. La vérification finale du lot complet l'impose automatiquement.

Generate the four control rebuild digests using the command above in stage. They must match the manifest. For a focused fixed MSI-X trial also apply the indicated verifier to the control's ovmf object and QEMU trace. The full final gate enforces it automatically.
