# Relecture, reconstruction et décision opérateur / Replay, rebuild and operator decision

## Vérifier la livraison / Verify the release

Depuis la racine du dépôt, sur le banc Darwin du projet, Python 3.11+ et la police du noyau déjà disponible dans le cache Cargo. Ces contrôles hors VM comparent les pixels, le trafic, les registres, les contrôles du magasin et les vrais octets de la console. The following offline checks validate the evidence, negative cases and full reconstruction. The output must be a **new ordinary file** on a filesystem with sufficient free space.

```sh
set -eu
D=novaOS/docs/validation/vtd-mmio-physique
P=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$T/archives_mmio.py" "$D/preuves.zip" "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
python3 -B -m unittest discover -s "$T" -p 'test_*.py'
C=../OS-build/mmio-verification-4005560320.img
test ! -e "$C"
python3 -B "$P/geometrie.py" --vtd-mmio --octets 4005560320 "$C"
printf '%s  %s\n' 6bdb117dafd0018bf9360e2a94dcea44380ba32ad7dfa801c38a942b1a60fd10 "$C" | shasum -a 256 -c -
```

La livraison durable est `../OS-archives/vtd-mmio-physique/novaos-passif-6bdb117dafd0-4005560320.img` (8 304 Kio alloués à la création). Elle identifie le candidat à une observation passive jusqu'à remplacement validé ou retrait explicite, après vérification de la reconstruction. The older intermediate files in that archive are identifiable by their different hashes. Use the hashed filename above.

## Reproduire les mesures / Reproduce the campaign

La campagne d'origine utilise QEMU 11.1.4, rustc 1.99.1 et Limine 10.8.5, archive source SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. Il faut deux cibles hôtes Darwin, Rosetta, les cibles NovaOS et la chaîne UEFI/LLVM déjà qualifiée. Le banc dépend du firmware et du magasin historique 5M d'origine. Employer les chemins du banc et une racine privée neuve avec 30 Gio disponibles pendant toute la campagne. Les outils Q35 prennent le verrou commun et utilisent un pair isolé. The commands below rebuild only in OS-build. The ordinary candidate contains no QMP-supplied aperture. The separate witness embeds one measured extent and checks it against QMP before each test. [Shared bench requirements](../vtd-backend-production/reproduire.md) · [OVMF standing authorization](../../../../AGENTS.md#autorisation-permanente-du-magasin-ovmf-5m-inactif)

```sh
set -eu
B="$(cd ../OS-build && pwd)/vtd-mmio-physique"
P=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
PY=../OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
test ! -e "$B"
mkdir -m 700 "$B"
df -k "$B"
export PYTHONDONTWRITEBYTECODE=1
export RUSTC="$(rustup which --toolchain stable rustc)"
: "${ARCHIVE_LIMINE:?chemin de l archive source Limine qualifiee}"
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
for n in final reproduction; do
  sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine-$n"
  python3 -B "$P/candidat.py" "$B/$n" "$B/limine-$n"
  python3 -B "$P/support_a8.py" "$B/$n/stage" "$B/$n.img" --octets 4005560320
done
cmp "$B/final.img" "$B/reproduction.img"
python3 -B "$P/support_a8.py" "$B/final/stage" "$B/compact.img" --octets 71303168
"$PY" -B "$T/mmio.py" "$B" flatview
python3 -B "$P/candidat.py" "$B/temoin" "$B/limine-final" --temoin-q35 "$B/aperture-q35.bin"
python3 -B "$P/support_a8.py" "$B/temoin/stage" "$B/temoin.img" --octets 4005560320
"$PY" -B "$T/acs_q35.py" "$B"

"$PY" -B "$T/mmio.py" "$B" copie
trap '"$PY" -B "$T/mmio.py" "$B" retirer' EXIT
for n in mono duo quad discontinu nouveau-irq0 efi-inactif; do
  "$PY" -B "$T/mmio.py" "$B" candidat "$n" --serie livraisonfinale
done
"$PY" -B "$T/mmio.py" "$B" temoin quad --serie livraisonfinale
(cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build --locked --offline \
    --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
"$PY" -B "$T/mmio.py" "$B" port --serie final
(cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build --locked --offline \
    --release --target x86_64-unknown-none -p novaos --features vtd-nsh-q35)
"$PY" -B "$T/mmio.py" "$B" nsh --serie console
trap - EXIT
"$PY" -B "$T/mmio.py" "$B" retirer
```

Le contrôle de retrait vérifie chaque ouverture, les quatre bases de confiance et les originaux. En cas d'incident, préserver les observations avant tout nouveau départ et traiter toute divergence de confiance comme bloquante. Une seule copie inactive est admise. The checked close validates each opening, removes the one writable copy and releases the shared lock. The ordinary Q35 profile cannot positively attribute its VT-d window through PI or MCHBAR. Keeping that refusal is part of the test.

```sh
for a in aarch64 x86_64; do
  for s in mmio registres remise resolution port; do
    case "$s" in
      resolution) source=novaOS/boot/diagnostic-5u/lib.rs ;;
      port) source=novaOS/tests/ethernet_v1/config_tests.rs ;;
      *) source="$P/${s}_tests.rs" ;;
    esac
    "$RUSTC" --edition=2024 --test --target "$a-apple-darwin" "$source" -o "$B/$s-$a"
    "$B/$s-$a" > "$B/$s-$a.txt"
  done
  clang_arch="$a"
  if test "$a" = aarch64; then clang_arch=arm64; fi
  /usr/bin/clang -arch "$clang_arch" -std=c11 -Wall -Wextra -Werror "$P/test_observations_pcie.c" -o "$B/efi-$a"
  "$B/efi-$a"
done
make -C novaOS abi-check > "$B/abi.txt"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo-arm" rustup run stable cargo build --locked --offline \
    --release --target aarch64-unknown-none-softfloat -p novaos)
python3 -B novaOS/tests/ethernet_pci/vtd_collectes/qualifier.py "$B/rejeu-courant"
python3 -B "$T/archives_remise.py" novaOS/docs/validation/vtd-remise-materielle/preuves.zip \
    "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs > "$B/historique.txt"
python3 -B "$P/relire_regression.py" novaOS/docs/validation/correction-regression-dynabook/preuves.tar.gz \
    "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
mkdir "$B/export"
"$PY" -B "$T/archives_mmio.py" "$B/export/preuves.zip" \
    "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs --depuis "$B"
```

Les identifiants des binaires sont déterministes avec cette chaîne d'outils. Les temps, les IRQ et les valeurs des variables ordinaires peuvent varier d'une VM à l'autre. Le lecteur compare les mesures du même démarrage et le reçu du même magasin. Preserve the final ZIP, shell transcript, checksums and compact release. Remove only this campaign's build products after verified retention.

## Fiche opérateur — décision distincte requise / Operator card — separate approval required

| Contrôle | Opération ou critère / Operation or criterion |
|---|---|
| Avant toute opération physique | Accord MOA distinct pour le diagnostic passif, machine et support identifiés, sauvegarde et récupération Windows disponibles, état Secure Boot connu et accepté. Employer l'image commune complète identifiée ci-dessus. Vérifier l'empreinte intégrale de la source et du support après écriture autorisée. An explicit passive-test mandate and full media verification are prerequisites. |
| Démarrage | Sélection USB ponctuelle, sans changer l'ordre permanent ni les clés. Utiliser le profil STANDARD passif. Observer le verdict local, l'état SMP/APIC et les lignes ECAM et DRHD. Aucun branchement au réseau ni commande de configuration. Use the one-time USB boot selection and record the screen locally. |
| Succès du nouveau mécanisme | Pour chaque RID et DRHD, relever segment/BDF, source d'attribution, état ECAM, capacités et contrôles ACS, VER/CAP/ECAP/GSTS/FSTS et présences RT/IQ/IR selon les capacités. Un refus précis est un résultat diagnostique. Seule une lecture réalisée avec sa provenance permet de déclarer l'aperture concernée lisible. Record faults, unknown lengths and optional registers separately. |
| Abandon / Stop | Source ou empreinte incertaine, arrivée inattendue sur un menu, écriture demandée, activation d'un pilote, panne du rendu, blocage ou remise contradictoire. Relever le dernier jalon si possible, terminer selon le scénario d'arrêt validé. Ne jamais lever un refus ni modifier ACS, le BIOS ou les disques. Stop on any unexpected operation, ambiguous identity or missing terminal state. |
| Retour | Relever le verdict et le nombre de pilotes actifs, éteindre selon le scénario, retirer le support puis demander volontairement Windows. Consigner séparément le résultat. Des lectures du firmware avant l'EFI ou pendant un repli restent possibles. Return to Windows does not measure storage I/O or prove DMA isolation. |

Cette fiche ne constitue pas un mandat d'essai. Le courtier et les pilotes actifs 82574L du laboratoire n'appartiennent pas au parcours du candidat passif.
