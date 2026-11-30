# Reproduction · Reproduction

[Rapport français](../../architecture-ethernet/ipv4-icmp.md) · [English report](../../architecture-ethernet/ipv4-icmp.en.md) · [Mesures / Measurements](resultats.json) · [Empreintes / Checksums](SHA256SUMS)

## Vérifier les résultats hors ligne · Verify recorded results offline

Depuis la racine du dépôt, les commandes vérifient l’archive, tous ses membres, les trames et leur rapprochement avec le journal du pair. Le lecteur PCAP utilise une implémentation de checksum indépendante. Les deux témoins historiques incluent chacun quatre demandes IPv4 valides.

From the repository root, these commands verify the archive, its members, the frames and the peer event ledger. The PCAP reader uses an independent checksum implementation. Each historical witness contains four valid IPv4 requests.

```sh
proofs=novaOS/docs/validation/ipv4-icmp
tmp=$(mktemp -d)
(cd "$proofs" && shasum -a 256 -c SHA256SUMS) &&
tar -xzf "$proofs/preuves.tar.gz" -C "$tmp" &&
(cd "$tmp" && shasum -a 256 -c SHA256SUMS) &&
python3 -B novaOS/tests/ethernet_v1/relire_ipv4.py "$tmp"/*/*/pair.pcap.gz
```

Chaque dossier contient le rapport brut, la sortie série, la trace QEMU et la capture du pair. Les dossiers IP contiennent également le journal des empreintes de trame. Le JSON de synthèse emploie les directions explicites. Dans les rapports bruts hérités du banc Ethernet, `trames_par_sens` compte les émissions de l’invité et `rx_sans_tx` les injections du pair. Le compteur de filtrage du générateur historique est distinct des compteurs du décodeur invité. Les binaires exacts de qualification sont conservés dans l’archive locale du projet.

Each directory contains the raw report, serial output, QEMU trace and peer capture. IP directories also contain the per-frame hash ledger. The summary JSON names both directions explicitly. In raw reports inherited from the Ethernet harness, `trames_par_sens` counts guest transmissions and `rx_sans_tx` counts peer injections. The historical generator’s filter counter is separate from the guest decoder counters. Exact qualification binaries are kept in the project's local archive.

## Reconstruire et exécuter · Build and run

Prérequis du banc Ethernet v1 existant sur le Mac de développement : Rust stable avec les cibles nues des deux ISA, outils de démarrage et modèles VirtIO-net audités. Les répertoires frères ci-dessous sont ceux de la méthode de développement. Python 3.11 ou ultérieur est nécessaire au lanceur. `resultats.json` et les manifestes de construction identifient les sources d’exécution, les modèles et les ELF observés. Les sources invitées ont été compilées dans la branche de chantier issue de `995aad4d`. Dans les rapports bruts, cette référence est le HEAD précédant le commit de livraison. Le constructeur double enregistre l’arbre Git utilisé pour son extraction. Les empreintes des ELF peuvent dépendre des chemins présents dans les informations de débogage.

The existing Ethernet v1 harness on the development Mac requires stable Rust with both bare-metal targets, the audited VirtIO-net models and their boot tools. The sibling directories below follow the repository layout. The launcher requires Python 3.11 or newer. The summary and build manifests identify the runtime sources, models and observed ELF images. Guest sources were built in the working branch based on `995aad4d`. In raw reports this reference is the HEAD preceding the delivery commit. The dual-domain builder records the Git tree used for extraction. Debug paths can affect full ELF hashes.

```sh
out=$(mktemp -d ../OS-build/ipv4-icmp.XXXXXXXX)
out=$(cd "$out" && pwd -P)
lab=$(cd ../OS-worktrees && pwd -P)
export NOVAOS_TMPDIR="$lab/tmp"
export PYTHONDONTWRITEBYTECODE=1
export PATH="$lab/tmp/ovmf-net-outils-20261125/venv12/bin:$PATH"
bench=novaOS/tests/ethernet_v1

compiler=$(rustup which --toolchain stable rustc)
"$compiler" --edition=2024 --test --target aarch64-apple-darwin "$bench/ipv4.rs" -o "$out/test-arm" &&
/usr/bin/arch -arm64 "$out/test-arm" &&
"$compiler" --edition=2024 --test --target x86_64-apple-darwin "$bench/ipv4.rs" -o "$out/test-x86" &&
/usr/bin/arch -x86_64 "$out/test-x86"
for isa in q35 arm; do
  for profile in ipv4 ipv4-data ipv4-revocation historique-88b5; do
    python3 -B "$bench/qualifier_ipv4.py" "$out" --arch "$isa" --cas "$profile" || exit 1
  done
done
python -B "$bench/port_construire_q35.py" "$out/duo" --ipv4 --revision HEAD &&
python -B "$bench/port_q35_stockage.py" ipv4 "$out/duo/ipv4.elf" "$out/duo/observation" \
  "$lab/pilote-virtio-net" "$lab/archives-virtio-net" \
  "$lab/archives-ethernet-phase3/reproduction-8bd3f9c/limine-enroll" \
  "$lab/pilote-virtio-net/novaFS/target/aarch64-apple-darwin/release/novafs" &&
python3 -B "$bench/relire_ipv4.py" "$out/duo/observation/pair.pcap.gz" &&
python3 -B novaOS/scripts/controle_api_publiques.py
```

Le banc prend et libère le verrou partagé pour chaque démarrage. Les constructions utilisent OS-build et les supports de test sont des fichiers temporaires. Conserver les preuves vérifiées puis retirer les répertoires privés créés pour le rejeu selon les consignes du dépôt.

The harness acquires and releases the shared lock for each boot. Builds use OS-build and test media are temporary files. Preserve the verified evidence, then dispose of the private replay directories according to the repository instructions.
