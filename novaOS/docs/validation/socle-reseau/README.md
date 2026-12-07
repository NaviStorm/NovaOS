# Qualification du socle réseau · Network stack qualification

[Rapport français](../../architecture-ethernet/socle-reseau.md) · [English report](../../architecture-ethernet/socle-reseau.en.md) · [Mesures / Measurements](resultats.json) · [PCAP et traces / Captures and traces](preuves.tar.gz) · [SHA-256](SHA256SUMS)

## Relecture hors ligne · Offline verification

Depuis la racine du monorepo, Python 3.11 ou supérieur suffit pour vérifier les empreintes des archives, des 129 membres et les 15 captures. Le lecteur de la double pile reconstruit les résolutions, les défis et les réponses depuis les octets PCAP. Il vérifie les adresses, les sommes, la correspondance entre sollicitations et annonces et l’utilisation du cache indépendamment du codec Rust et du générateur Python du pair.

From the repository root, Python 3.11 or later can verify the manifests, 129 members and 15 packet captures. The dual-stack reader reconstructs neighbour discovery and Echo exchanges from the captured bytes. It checks addresses, checksums, replies and cache use independently of both the Rust codec and the Python peer implementation.

```sh
python3 -B novaOS/tests/ethernet_v1/preuves_socle.py
python3 -B novaOS/scripts/controle_api_publiques.py
```

L’archive range les cas simples sous `<profil>/<architecture>/` et le cas double sous `duo/q35/`. Chaque répertoire conserve le PCAP, les compteurs, la sortie série et la trace QEMU. Les journaux Darwin sont sous `hotes/`. Les empreintes ELF figurent dans chaque rapport de construction. Les binaires complets contiennent des informations de débogage dépendantes du chemin de construction. Le rapport brut nomme le HEAD précédant la livraison et signale les sources modifiées. Le constructeur double consigne l’arbre source effectivement extrait.

Simple profiles use `<profile>/<architecture>/`, and the dual-domain run uses `duo/q35/`. Each contains its PCAP, counters, serial log and QEMU trace. Darwin logs are under `hotes/`. Build reports identify executable hashes. Full ELF files contain path-dependent debug information. Raw reports identify the pre-delivery HEAD and flag working-tree changes. The dual-domain builder records the extracted source tree.

## Reproduction dans le laboratoire · Reproducing the guest runs

Utiliser le banc VirtIO-net historique et ses modèles, le chargeur et le lecteur P9 qualifiés. Le lanceur prend le verrou partagé et prépare des disques fictifs. La réserve de travail est de 30 Gio. Le commit de livraison est la référence à extraire pour le profil double.

Use the qualified VirtIO-net models, boot tools and P9 reader from the historical lab. The launcher acquires the shared lock and creates disposable media. Keep at least 30 GiB free. Use the delivery commit as the source revision when building the dual-domain profile.

```sh
out=$(mktemp -d ../OS-build/socle-reseau.XXXXXXXX)
out=$(cd "$out" && pwd -P)
lab=$(cd ../OS-worktrees && pwd -P)
export NOVAOS_TMPDIR="$lab/tmp" PYTHONDONTWRITEBYTECODE=1
export PATH="$lab/tmp/ovmf-net-outils-20261125/venv12/bin:$PATH"
bench=novaOS/tests/ethernet_v1
compiler=$(rustup which --toolchain stable rustc)
for suite in socle ipv4; do
  for isa in aarch64 x86_64; do
    "$compiler" --edition=2024 --test --target "$isa-apple-darwin" "$bench/$suite.rs" -o "$out/$suite-$isa" || exit 1
    case "$isa" in aarch64) host=arm64 ;; x86_64) host=x86_64 ;; esac
    /usr/bin/arch "-$host" "$out/$suite-$isa" > "$out/$suite-$isa.log" || exit 1
  done
done
for isa in q35 arm; do
  for profile in reseau reseau-data reseau-revocation ipv4 ipv4-data ipv4-revocation historique-88b5; do
    python3 -B "$bench/qualifier_ipv4.py" "$out/final" --cas "$profile" --arch "$isa" || exit 1
  done
done
python -B "$bench/port_construire_q35.py" "$out/duo" --socle --revision HEAD &&
python -B "$bench/port_q35_stockage.py" reseau "$out/duo/reseau.elf" "$out/duo/observation" \
  "$lab/pilote-virtio-net" "$lab/archives-virtio-net" \
  "$lab/archives-ethernet-phase3/reproduction-8bd3f9c/limine-enroll" \
  "$lab/pilote-virtio-net/novaFS/target/aarch64-apple-darwin/release/novafs" &&
python3 -B "$bench/preuves_socle.py" --campagne "$out" --preuves "$out/preuves"
```

Les défis du pair et les durées varient à chaque démarrage. Le contrôle porte sur les octets reçus et les invariants de chaque exécution. Pour conserver les preuves, relire le dossier produit puis nettoyer les fichiers du rejeu selon les consignes du dépôt.

Peer challenges and timings vary per boot. Verification checks the actual bytes and invariants from that run. Read back the resulting evidence before cleaning replay outputs under the repository retention rules.
