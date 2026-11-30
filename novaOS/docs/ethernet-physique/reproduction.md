# Reproduction hors matériel · Reproduction without physical hardware

**Relecture hors ligne / Offline verification.** Exécuter depuis la racine du dépôt. Le vérificateur utilise des fichiers ordinaires et tcpdump en lecture de capture. It decompresses the image into a temporary regular file, checks both GPTs, FAT32 contents, embedded packages, PCAPs, QMP counters and Secure Boot results. No VM or physical device is needed for replay.

```sh
python3 -B novaOS/tests/ethernet_pci/preuves.py
(cd novaOS/docs/validation/ethernet-physique && shasum -a 256 -c SHA256SUMS)
python3 -B novaOS/tests/ethernet_pci/identifiants.py /Volumes/LinuxSources/linux --check
python3 -B novaOS/scripts/generate_abi.py --check
env PATH=/usr/bin:/bin:/opt/homebrew/bin /opt/homebrew/bin/python3 -B novaOS/tests/abi_registre.py
```

**Reconstruction et bancs / Builds and guest tests.** Le répertoire frère OS-build et le verrou commun sous OS-worktrees doivent être disponibles. Réserver 30 Gio libres en plus du pic de construction. Les outils doivent déjà être installés. These commands create disposable regular files under OS-build. The 5E Python environment is only needed for the OVMF store comparison and modification. The final candidate is pinned by its PE hash. Each VM uses an isolated peer or a disconnected hub.

```sh
set -eu
base=$(cd ../OS-build && pwd -P)
r=$(mktemp -d "$base/ethernet-physique.XXXXXXXX")
s=novaOS/tests/ethernet_pci
net=novaOS/tests/ethernet_v1
python3 -B "$s/construire.py" "$r/media"
python3 -B "$s/construire.py" "$r/media-bis"
cmp "$r/media/novaos-ethernet-x86_64.img" "$r/media-bis/novaos-ethernet-x86_64.img"
python3 -B "$s/hotes.py" "$r/hotes" --media "$r/media"
python3 -B "$s/invite.py" "$r/media" "$r/acteurs"
python3 -B "$s/qemu_82574.py" "$r/froid" --libs "$r/hotes/aarch64"
python3 -B "$s/integrer_82574.py" "$r/media" "$r/controleur"
python3 -B "$s/live.py" "$r/media" "$r/demarrage-final"
python3 -B "$s/live.py" "$r/media" "$r/deux-familles" --deux-familles
python3 -B "$s/refus.py" "$r/media" "$r/refus-final"
py5e=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
"$py5e" -B "$s/secure_boot.py" "$r/media" "$r/admission"
python3 -B "$net/reproduire_auto.py" "$r/regression"
for architecture in q35 arm; do
    for profil in tcp6 historique-88b5; do
        python3 -B "$net/qualifier_ipv4.py" "$r/regression/invites" --arch "$architecture" --cas "$profil"
    done
done
python3 -B "$net/preuves_auto.py" --campagne "$r/regression" --preuves "$r/preuves-reseau" --tcpdump
python3 -B "$s/preuves.py" --campagne "$r" --preuves "$r/preuves-publiques"
```

Conserver le rapport et les preuves minimales vérifiées puis supprimer uniquement les intermédiaires propres à cette exécution après libération des processus et du verrou. Keep the image, results, hashes and independent witnesses needed for the test. Once verified, remove the disposable campaign directory after checking for live consumers. The project’s historical images, tools and the original 5O store are independent inputs. [Rapport FR](../validation/ethernet-physique/README.md) · [English report](../validation/ethernet-physique/README.en.md)
