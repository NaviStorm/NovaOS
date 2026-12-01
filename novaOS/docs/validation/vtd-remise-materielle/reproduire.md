# Vérification, reproduction et prochain relevé / Verification, reproduction and next observation

## Candidat commun / Common candidate

| Objet / Artifact | Octets / Bytes | SHA-256 |
|---|---:|---|
| Image complète / Full image | 4 005 560 320 | `10d55bfeaf0c55da56a8704b335757e7a875cb8889f167eccc65c0383e5853d7` |
| Premier EFI / First EFI | 307 200 | `cf4ea7775ee4559ea6a90362ab00b382243830e6617d64b7c02edece2440375b` |
| Noyau passif / Passive kernel | 6 284 968 | `1e1f23e72978249df7f95d24159e3f8f73f964b2c018d1c15149be315d64e783` |
| Image de distribution décompressée / Uncompressed compact image | 71 303 168 | `de07cca0fa64e9c280825916820cfe6d03d2f8f89a50e5b0c65c6e98395fa467` |

Deux compilations indépendantes et la reconstruction depuis le fichier compact donnent exactement les mêmes 4 005 560 320 octets. L’image durable, en fichier ordinaire clairsemé, occupe 9 024 Kio alloués à la création dans `../OS-archives/vtd-remise-materielle/novaos-passif-4005560320.img`. Son rôle est d’identifier la prochaine observation passive des deux PC. Elle pourra être retirée après remplacement ou décision de retrait et vérification d’une reconstruction. Les images historiques restent disponibles.

Two independent source builds and reconstruction from the compact release agree byte for byte. The sparse regular file above identifies the next passive candidate. It occupied 9,024 KiB at creation and can be retired after replacement or withdrawal and a verified reconstruction. Historical releases retain their own identities.

### Contrôles hors VM / Offline verification

Depuis la racine du dépôt, sur le banc Darwin du projet avec Python 3.11 ou ultérieur. Les deux premières commandes Python vérifient les preuves et les rejets. La dernière reconstruit uniquement un fichier ordinaire neuf, y compris les deux FAT32 et la GPT secondaire. From the repository root on the Darwin bench, these checks verify observations, negative cases and the exact reconstruction. The destination must be a new regular file.

```sh
set -eu
D=novaOS/docs/validation/vtd-remise-materielle
P=novaOS/boot/preparation-a8
T=novaOS/tests/vtd_natif
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$T/archives_remise.py" "$D/preuves.zip" "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
python3 -B -m unittest discover -s "$T" -p 'test_*.py'
C=../OS-build/candidat-remise-reconstruit.img
test ! -e "$C"
python3 -B "$P/geometrie.py" --vtd-remise --octets 4005560320 "$C"
shasum -a 256 "$C"
```

Le ZIP conserve les cinq profils actifs et de refus, les six observations passives, les PCAP, les captures de pixels, les résultats hôtes, la provenance des binaires et la chaîne des 26 contrôles OVMF. Les mesures QMP sont indépendantes du lecteur invité. Les tests négatifs modifient une mesure conservée ou une trame en mémoire et exigent son rejet. Le nombre d’ouvertures comprend la mise au point et ne constitue pas un nombre de profils distincts.

The ZIP contains five active/refusal profiles, six passive observations, packet captures, screenshots, host results, binary provenance and all 26 firmware-store checks. QMP measures state independently of the guest. The negative tests mutate an in-memory observation or frame and require rejection. The store count includes development runs.

## Reproduction du banc / Rebuilding the lab

Le chargeur est Limine 10.8.5, archive source SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. Les preuves indiquent rustc 1.99.1 et QEMU 11.1.4. Utiliser un répertoire privé neuf avec 30 Gio de réserve et le verrou commun. La source Limine déjà conservée est fournie via `ARCHIVE_LIMINE`. Les scripts différencient le noyau passif et le noyau de laboratoire. Use the existing source archive and a fresh private build directory. The active lab kernel is separate from the passive delivery.

```sh
B="$(cd ../OS-build && pwd)/vtd-remise-materielle"
test ! -e "$B"
mkdir -m 700 "$B"
df -k "$B"
export RUSTC="$(rustup which --toolchain stable rustc)"
PY=../OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
sh "$T/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine"
(cd novaOS && CARGO_TARGET_DIR="$B/cargo" rustup run stable cargo build \
  --locked --offline --release --target x86_64-unknown-none -p novaos --features vtd-natif-q35)
for v in final reproduction; do
  sh "$P/chargeur.sh" "$ARCHIVE_LIMINE" "$B/limine-$v"
  python3 -B "$P/candidat.py" "$B/$v" "$B/limine-$v"
  python3 -B "$P/support_a8.py" "$B/$v/stage" "$B/$v.img" --octets 4005560320
done
cmp "$B/final.img" "$B/reproduction.img"
for couple in reseau:icmp partage:multi-icmp sataferme:sata nvmeferme:nvme usbferme:xhci; do
  "$PY" -B "$T/banc.py" "$B" "${couple%:*}" image --profil "${couple#*:}"
done
```

Une nouvelle campagne requiert son autorisation de copie et d’utilisation. Le répertoire privé `NOVAOS_ACCORD_OVMF` reçoit les accords à usage unique du banc, liés au magasin, à l’image, à l’essai et au firmware. Exécuter l’action `copie` **une fois** et présenter l’accord correspondant juste avant chaque démarrage, sous verrou. Le banc refuse les modifications non admises. En cas d’échec, conserver le contrôle de l’ouverture, arrêter les essais et vérifier la continuité avant retrait. A fresh campaign requires its own authorization. Register each short-lived permission against the current store, image, run and firmware. Create one copy only. Preserve failed-run evidence and complete the verified removal. [Contrat OVMF](../../../scripts/politique_ovmf.py) · [Dépendances du banc](../vtd-backend-production/reproduire.md)

```sh
"$PY" -B "$T/banc.py" "$B" reseau copie
for couple in reseau:icmp partage:multi-icmp sataferme:sata nvmeferme:nvme usbferme:xhci; do
  "$PY" -B "$T/banc.py" "$B" "${couple%:*}" vm --profil "${couple#*:}"
done
SHA=10d55bfeaf0c55da56a8704b335757e7a875cb8889f167eccc65c0383e5853d7
for cas in mono duo quad discontinu nouveau-irq0 efi-inactif; do
  "$PY" -B "$T/passif.py" "$B" "$cas" "$SHA" --essai "passif-$cas-final"
done
"$PY" -B "$T/banc.py" "$B" cloture retirer
```

Les commandes hôtes utilisent le résolveur, les tests de registres et de remise, le générateur ABI, les pilotes, le courtier et les collectes publiques. La comparaison aux archives Windows originales est optionnelle et locale. Le collecteur de preuves décrit les noms nécessaires au réassemblage, et vérifie les empreintes des ELF incorporés, des entrées de démarrage et des deux images passives. Host tests use the resolver, register and loader tests, ABI generator, drivers, broker and public fixtures. The original Windows ZIPs are optional private comparison inputs. The archive builder lists host log paths and checks the embedded ELFs, boot media and both passive builds. [Commandes hôtes / Host commands](../vtd-multidomaines-physiques/reproduire.md) · [Inventaire et relecture / Evidence inventory and replay](../../../tests/vtd_natif/archives_remise.py)

## Relevé proposé à l’opérateur / Proposed operator observation

**Sous réserve d’une nouvelle décision MOE**, employer ce candidat passif sur le MSI et le Dynabook, avec le support dédié vérifié intégralement, dans le profil STANDARD déjà qualifié et selon le choix Secure Boot existant. Photographier l’écran complet, relever chaque ligne DRHD dans l’ordre, en particulier `FED91000`, et les motifs PCIe des ponts, NIC, stockage et USB. Consigner BME, MSI/MSI-X, l’unité partagée, l’état HPET/PCI sur MSI et le NVMe sur Dynabook. Si un motif déborde ou si la ligne manque, consigner cette absence. Vérifier le nombre de pilotes actifs (attendu 0), le verdict et l’arrêt local. Interrompre en cas de divergence de SHA, d’activation, de mauvais support, de défaut d’affichage ou de blocage. Revenir volontairement à Windows selon la procédure passive existante. Les lectures préalables du firmware, le repli du Boot Manager et la DMA héritée restent des risques du profil STANDARD.

**Subject to a separate project decision**, use the verified passive image and dedicated medium on both machines under the established STANDARD profile and existing Secure Boot setting. Record the entire screen, the ordered DRHD lines including `FED91000`, and the PCIe results for bridges, NIC, storage and USB. Record BME, MSI/MSI-X, shared remapper, MSI’s HPET collision and Dynabook’s NVMe state. Mark clipped or missing lines explicitly. Check zero active drivers, verdict and local halt. Stop on any unexpected activation, hash mismatch, wrong device, unreadable screen or hang. Return deliberately to Windows. Pre-EFI firmware reads, boot fallback and inherited DMA remain STANDARD-profile risks.

Un motif de carte EFI absente ou trop large appelle une seconde source d’attribution bornée et vérifiable du MMIO. Un alias existant demande la preuve de ses attributs et de son titulaire avant tout changement. Des registres lisibles avec une racine/file/IRTA déjà programmée demandent une remise par leur propriétaire et la preuve de conservation des voisins. Modifier PCI COMMAND, réclamer le PHY, lancer MDIO, arrêter un moteur, réinitialiser ou programmer VT-d sont des opérations intrusives à arbitrer séparément. Émettre ou recevoir sur RJ45 exige ensuite un mandat d’activation et une preuve de drainage/retrait par famille.

An absent or overly broad EFI mapping calls for a second bounded source of MMIO attribution. An existing alias needs cache-attribute and ownership evidence. A programmed root, queue or IRTA needs the owner’s handoff and evidence that neighbouring domains survive. Writes to PCI COMMAND, PHY arbitration, MDIO, engine control, reset and VT-d programming are intrusive and require separate decisions. RJ45 traffic then requires separate activation authority and device-specific drainage and withdrawal evidence.
