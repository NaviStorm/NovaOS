# Reproduction · Replay

[Rapport](README.md) · [Report](README.en.md)

Les captures et tests simulés sont des preuves de laboratoire. Le candidat privé reste passif. Le profil Ethernet actif est un binaire Q35 distinct avec liaison AF_UNIX privée sans pont, TAP ou accès IP extérieur. Arrêter sur refus de confinement.

Captures and simulations are laboratory evidence. The private candidate stays passive. Active Ethernet uses a separate Q35 binary and a private AF_UNIX link without bridge, TAP or external IP access. Stop on confinement refusal.

## Relecture sans VM · Offline verification

Depuis la racine du dépôt, utiliser Python 3.12 du banc (`LAB`), ImageMagick et la référence historique font8x8. Conserver les preuves voisines. La commande finale doit accepter le réseau du candidat, y compris les deux charges et la relecture distincte des 930 trames historiques. Définir `IMAGE=../OS-archives/v025-dpc-vsec/novaos-passif.img` avant le bloc pour vérifier aussi le fichier privé. Les collectes privées ne sont pas nécessaires à cette relecture publique.

From the repository root use the lab Python 3.12 interpreter (`LAB`), ImageMagick and the historical font8x8 reference. Keep the adjacent evidence directories. The final gate requires both current network loads and separate replay of the historical 930 frames. Optionally set `IMAGE=../OS-archives/v025-dpc-vsec/novaos-passif.img` before running the block to check the private file. Public replay needs no private inventories.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
A="$PWD/novaOS/boot/preparation-a8"
T="$PWD/novaOS/tests/vtd_natif"
D=novaOS/docs/validation/v025-dpc-vsec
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
if (q["image"] != "fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441" or
        q["stage"] != q["reconstruction"] or not c["comparaison_octet_par_octet"] or
        set(c["passif"]) != {"q35","reconstruction","archive"} or
        any(v != {"octets":4005560320,"sha256":q["image"]} for v in c["passif"].values())):
    raise SystemExit("Construction différente / build mismatch")
pix = subprocess.check_output(["magick", d/"hhdm-corrigee.png", "-depth", "8", "rgb:-"])
fond = bytes((5, 12, 22))
if (len(pix) != 1920*1080*3 or pix.count(fond) != 2044363 or
        sum(pix[i:i+3] == bytes([255])*3 for i in range(0, len(pix), 3)) != 29237 or
        any(pix[i-9:i] != fond*3 for i in range(5760, len(pix)+1, 5760)) or
        pix[-18*5760:].count(fond) != 34369):
    raise SystemExit("Marge, pied ou palette / margin, footer or palette")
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
for nom in ("v025-pcie-vc", "v025-dpc-vsec"):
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
```

La relecture impose le SHA de ce candidat. Elle régénère en mémoire la table des versions à partir du TSV et vérifie sa conformité. Le manifeste de construction consigne les deux comparaisons par octets effectuées avant nettoyage. La relecture publique vérifie ce relevé et les composants enregistrés. Seule la reconstruction permet de refaire les comparaisons intégrales. Les deux dernières lignes par dossier détaillent les écarts de trames.

Le premier bloc vérifie aussi les témoins de retrait MSI-X et les mutations de la trace. La police 9 × 18 reste une référence historique et un dessin utilisé à d'autres résolutions. Le contrôle de la matrice native Full HD figure dans le manifeste des sources, les journaux des deux hôtes et la relecture des pixels. Les résultats publiés sont liés au code de cette livraison. Utiliser cette révision pour les relire après une évolution du lecteur.

Replay pins this candidate digest. It regenerates the version table from TSV in memory and checks equality. The build manifest records both byte comparisons performed before cleanup. Public replay checks the record and the component manifests. Repeat the build to repeat the full comparisons. The last two lines per directory explain frame count differences.

The first block also verifies MSI-X teardown controls and trace mutations. The 9 × 18 font remains a historical reference and is used at other resolutions. The native Full HD bitmap is checked through the source manifest, both host logs and pixel replay. Published results refer to this revision. Use it for replay if the reader subsequently changes.

## Reconstruction sous Darwin · Darwin rebuild

Utiliser la révision contenant ce rapport et les sources identifiées dans [construction.json](construction.json). Les deux entrées et tous les correctifs partagent le même candidat passif. Le contrôle de reproductibilité reconstruit séparément le chargeur et le noyau. Les témoins de défaut HHDM et les produits actifs sont distincts. Les archives des campagnes précédentes restent requises pour la relecture. Conserver les variables et outils ci-dessus. La deuxième partie crée des sorties neuves sous OS-build. Archiver et vérifier les preuves, les deux comparaisons et la seule image passive à conserver avant nettoyage.

Use the revision containing this report and the source identified in [construction.json](construction.json). Both entries and all fixes share one passive candidate. The reproducibility check rebuilds loader and kernel separately. HHDM fault controls and active products are distinct. Keep earlier evidence for replay. Retain the shell variables and tools above. Part two creates fresh outputs under OS-build. Archive and verify the evidence, both comparisons and the single retained passive image before cleanup.

Reprendre dans le même shell les [prérequis](../v025-attribution-native/reproduire.md) du banc local. Rust stable 1.99.1 avec les cibles Darwin, noyau et UEFI, Rosetta, outils Apple et LLVM, QEMU 11.1.4, magasins inactifs de référence et témoin Occupied. Définir `ARCHIVE_LIMINE` vers 10.8.5, `LAB` avec virt-firmware et `ARM_FAT_PYTHON` avec pyfatfs. Les objets Git historiques sont nécessaires aux différentiels et à la sonde des acteurs. Seule la régénération des projections par `projeter_pci.py` requiert les collectes privées. Sans elles, les tests compilés utilisent les fixtures publiques. Signaler le contrôle de provenance manquant et ne pas valider une reconstruction intégrale.

Continue in the same shell with the [local prerequisites](../v025-attribution-native/reproduire.md). Use stable Rust 1.99.1 including Darwin, kernel and UEFI targets, Rosetta, Apple and LLVM tools, QEMU 11.1.4, inactive reference stores and the Occupied control. Set `ARCHIVE_LIMINE` to 10.8.5, `LAB` with virt-firmware and `ARM_FAT_PYTHON` with pyfatfs. Differential readers and the actor probe need historical Git objects. Only projection regeneration by `projeter_pci.py` requires private collections. Compiled tests use the public fixtures. Without the private check, report incomplete provenance and rebuild.

Répertoires neufs, 30 Gio libres au minimum. Respecter les contrôles macOS. Chaque banc utilise le verrou partagé et sa seule copie inactive. Ne jamais démarrer deux campagnes ensemble. Le profil actif est exclusivement virtuel sur lien AF_UNIX privé. Arrêter sur refus, garder le motif, contrôler magasins et verrou, retirer les copies. Les temps, identifiants réseau, adresses et captures peuvent varier.

Use fresh directories and retain at least 30 GiB free. Respect macOS controls. Each bench uses the shared lock and a single inactive copy. Run campaigns sequentially. The active profile is virtual only over private AF_UNIX. Stop on denial, preserve the reason, check stores and lock and remove copies. Timings, network identifiers, addresses and captures may vary.

```sh
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1
export ARM_FAT_PYTHON
: "${ARM_FAT_PYTHON:?}" "${LAB:?}" "${ARCHIVE_LIMINE:?}"
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
export RUSTC="$(rustup which --toolchain stable rustc)"
P="$(cd ../OS-build && pwd -P)"
df -k "$P"
# Marge de reconstruction au-dessus de 30 Gio / rebuild headroom above 30 GiB
test "$(df -k "$P" | tail -1 | awk '{print $4}')" -gt 44040192
mkdir -p "$P/novalogs-usb-physique"
Q="$P/novalogs-usb-physique/dpc-vsec"
B="$P/vtd-remise-materielle"
test ! -e "$Q" && test ! -e "$B" && test ! -e "$P/novalogs-usb-physique/comparaison-finale" || exit 1
R="$P/dpc-vsec"
test ! -e "$R" || exit 1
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
"$LAB" -B - "$Q/reproduction/stage" "$Q/reconstruite.img" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, 'novaOS/boot/novalogs')
from q35 import construire
print(construire(Path(sys.argv[2]), Path(sys.argv[1]), 4_005_560_320))
PY
cmp "$Q/reconstruite.img" "$Q"/photo-*/novaos-vtd.img
printf '%s  %s\n' 'fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441' "$Q/reconstruite.img" | shasum -a 256 -c -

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
"$LAB" -B "$T/verifier_bar.py" "$B/preuves" "$police" --image "$Q/reconstruite.img" --rassembler "$R" "$B" --exiger-reseau
```

À la clôture, vérifier les originaux et les retraits y compris après erreur. Relire les archives, leurs SHA-256 et l'image privée avant de retirer les seuls intermédiaires sans dépendance. Les preuves publiques de la présente livraison sont déjà figées. Ne pas les écraser lors d'un rejeu.

At close, verify originals and removals even on error. Read back archives, digests and the private image before removing only unneeded intermediates. Keep the published evidence intact during replay.


Les quatre empreintes de la reconstruction de contrôle sont produites par `shasum -a 256 BOOTX64.EFI NOVAOS.ELF TIERS.TXT limine.conf` dans le répertoire stage. Elles sont comparées au manifeste. Pour l'essai MSI-X ciblé corrigé, appliquer aussi la fonction `verifier` de `drainage_msix.py` à l'objet ovmf du contrôle et à la trace QEMU. La vérification finale du lot complet l'impose automatiquement.

Generate the four control rebuild digests using the command above in stage. They must match the manifest. For a focused fixed MSI-X trial also apply the indicated verifier to the control's ovmf object and QEMU trace. The full final gate enforces it automatically.

## Localiser un refus de retrait · Locating teardown failures

Pour un diagnostic ciblé autorisé, dans un banc Ethernet neuf préparé avec le même chargeur et le noyau de laboratoire ci-dessus, remplacer la commande de campagne par `"$LAB" -B "$T/lot_ethernet.py" "$B" --retrait-msix` et s'arrêter après vérification du retrait du magasin. Le répertoire de campagne attendu est fixe. Archiver et dégager les sorties du banc précédent avant toute nouvelle campagne. Ne jamais concaténer des campagnes ni substituer cet essai à `--double`. Le [contre-exemple](../v025-bar-inactives/retrait-msix.md) inclut les traces instrumentées sur l'ancien ELF et sur le correctif. Le premier arrêt dépend de l'ordonnancement et ne se reproduit pas nécessairement. Pour reconstituer le binaire antérieur, la seule différence du courtier est le fichier `kernel/src/hardware/physical_dma/port_82574.rs` de la base 7519a841. Ne jamais remplacer ce fichier dans une copie de travail portant des modifications. Préférer la relecture hors VM.

For an authorised targeted diagnosis on a fresh Ethernet bench with the same loader and laboratory kernel as above, replace the campaign command with the single-profile command above and stop after verifying store removal. The bench directory is fixed. Archive and clear prior bench outputs before another campaign. Never splice campaigns or substitute this run for `--double`. The linked counterexample includes instrumented observations with the old ELF and the fix. The initial stop depends on scheduling and may not recur. For the earlier binary the broker difference is the indicated file at baseline 7519a841. Never overwrite a modified checkout. Prefer offline replay.


## Collecte groupée · Combined collection

La relecture rejoue les mots des photos sur les trois révisions via les journaux des deux ISA. La reconstruction exécute réellement les trois lecteurs. Les 15 pages de chacun des trois flux Q35 sont réassemblées et contrôlées. Les neuf identités et classes natives sont rapprochées de la vue EFI extraite du même flux. Ce rapprochement contrôle la cohérence des deux relevés. Il ne mesure pas une troisième vue matérielle. Les tests de l'annexe couvrent aussi le repli atomique, les ordres impossibles et les contradictions. La procédure de [campagne](campagne.md) concerne seulement de futurs essais autorisés.

Offline replay checks the differential logs for both ISAs. Rebuilding executes the three readers. All 15 pages of each of three Q35 streams are reassembled and checked. Nine native identities and classes are matched against the EFI view recovered from the same stream. This cross-check measures agreement between observations. No third hardware reading is implied. Appendix tests cover atomic fallback, impossible ordering and contradictions. The [operator sheet](campagne.md) applies only to future authorized tests.
