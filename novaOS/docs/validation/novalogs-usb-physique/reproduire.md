# Reproduction sur fichiers ordinaires · Reproduction on regular files

## Preuves archivées · Archived evidence

Depuis la racine du dépôt, ces commandes relisent l'archive Q35 avec Python standard, les quatre journaux série, les traces émises par QEMU, les compteurs QMP et les contrôles de la banque. Elles rejouent les huit tranches du dépôt **historique** avec le lecteur v2 existant, vérifient les 18 empreintes historiques, puis contrevérifient le format généré et les sélecteurs ABI. Le fichier d'ouverture consigne séparément l'erreur antérieure au démarrage invité. [Refus d'ouverture](ouverture.json)

Run from the repository root. Standard Python reads all four serial logs, QEMU traces, QMP block counters and bank checks. A separate replay passes the eight **historical** chunks to the unchanged macOS v2 reader. The commands also verify the 18 historical digests, the generated layout and the ABI selectors. The pre-boot file-open failure is recorded separately.

```sh
set -eu
P=novaOS/boot/novalogs
D=novaOS/docs/validation/novalogs-usb-physique
H=novaOS/docs/validation/novalogs-export-natif
(cd "$D" && shasum -a 256 -c SHA256SUMS)
(cd "$H" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/usb/preuves.py" "$D/q35.zip" --fichiers-historiques "$H/preuves-natives-v2.zip"
python3 -B "$P/usb/profil.py" --check
python3 -B novaOS/scripts/generate_abi.py --check
env PATH=/opt/homebrew/opt/openssl@3/bin:/usr/bin:/bin /usr/bin/python3 -B novaOS/boot/live-6c/contrelecture_6c.py verifier novaOS/docs/validation/live-noyau-6c/qualification-native.zip
```

## Q35 passif · Passive Q35

Utiliser le banc Darwin ARM64 existant, QEMU 11.1.4, rustc 1.99.1, ses cibles, LLVM, Limine 10.8.5 et les dépendances verrouillées hors ligne. Le constructeur contrôle le SHA-256 de l'archive source Limine. Le banc utilise le code OVMF d'empreinte `32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a` et la banque inactive d'empreinte `8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0`. La racine de construction et le répertoire d'essai doivent être neufs, privés et sur le volume autorisé. Le banc prend le verrou partagé, vérifie les quatre bases à chaque démarrage, supprime sa copie et contrôle les originaux. Les fichiers d'entrée comportent uniquement des données de laboratoire. [Construction historique et dépendances](../../../boot/live-5z/README.md)

Use the existing Darwin ARM64 lab setup, pinned Limine source archive, Rust and LLVM toolchains, offline dependencies and inactive OVMF store. The runner checks the source, firmware and original store digests. Start in an empty private build directory. The runner acquires the shared lock, checks the four trust databases on every boot, removes its working copy and verifies the originals. No lab signer is required.

```sh
umask 077
A=novaOS/boot/preparation-a8
B=../OS-build/novalogs-usb-physique
Q="$B/essai"
LAB=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
: "${LIMINE_ARCHIVE:?archive source Limine 10.8.5 existante}"
df -k .
mkdir -m 700 "$B" "$Q"
sh "$A/chargeur.sh" "$LIMINE_ARCHIVE" "$B/limine" --novalogs-usb
python3 -B "$A/candidat.py" "$Q/diagnostic" "$B/limine" --novalogs-usb
"$LAB" -B "$P/usb/q35_natif.py" "$Q"
set -- "$Q"/qualification-*
test "$#" -eq 1
RESULTATS=$1
python3 -B "$P/usb/preuves.py" "$Q/preuve-locale.zip" --depuis "$RESULTATS"
python3 -B "$P/test_image.py" "$RESULTATS/diagnostic.img"
```

Empreintes du profil réellement exécuté, reconstruit dans un second répertoire privé avec la même chaîne d'outils. Both builds produced byte-identical EFI, kernel, configuration, licence notices and complete lab media.

| Artefact / Artifact | Octets / Bytes | SHA-256 |
|---|---:|---|
| BOOTX64.EFI | 327680 | `eccd419eb33a45ef58678c060c1e747cd3ca7346c1bf5fe5c394b7b14bb144af` |
| NOVAOS.ELF | 6297384 | `b73334210ffa2552315189d820b733c6c0147eed00feb2118accb882d2fa03f0` |
| limine.conf | 319 | `94fe97b9d11a8baf564e719a61cf8910949d51a393460bd9be7601dc95cf12cf` |
| TIERS.TXT | 142672 | `761c68d05daaeb98fa8eda7cb8f77f19a62210eeee63238fc008a2d29702a822` |
| Image Q35 / Q35 medium | 71303168 | `d62a4f3a63687d196addbd89def422618df3661027880600395bdf455aa61848` |

## Tests hôtes · Host tests

Les deux hôtes utilisent le même code. Le test Rust sur le fichier réellement démarré reçoit une description EFI synthétique explicite. Les tests C exercent dix configurations du lecteur de registres. Les tests historiques du gardien utilisent des sockets Unix locales. Les cibles bare-metal compilent la bibliothèque portable. La variante invitée mesurée utilise Q35.

Both Darwin instruction sets run the same tests. The Rust file test supplies a synthetic EFI descriptor against the regular file that was booted. The C tests exercise ten register reader configurations. The historical guardian tests use local Unix sockets. Both bare-metal builds cover the portable library. The measured guest is Q35.

```sh
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export NOVA_IMAGE_Q35="$(cd "$RESULTATS" && pwd -P)/diagnostic.img"
for target in aarch64-apple-darwin x86_64-apple-darwin
do
    rustup run stable cargo test --offline --locked --manifest-path "$P/Cargo.toml" --target "$target" --target-dir "$B/tests-$target" -- --skip trace_de_publication
    rustup run stable cargo test --offline --locked --manifest-path "$P/Cargo.toml" --target "$target" --target-dir "$B/tests-$target" --test origine_usb image_de_la_campagne -- --ignored --nocapture
done
for target in x86_64-unknown-none aarch64-unknown-none-softfloat
do
    rustup run stable cargo build --release --offline --locked --lib --manifest-path "$P/Cargo.toml" --target "$target" --target-dir "$B/lib-$target"
done
xcrun clang -arch arm64 -std=c11 -Wall -Wextra -Werror -fsanitize=address,undefined "$P/usb/test_observation.c" -o "$B/xhci-arm"
/usr/bin/arch -arm64 "$B/xhci-arm"
xcrun clang -arch x86_64 -std=c11 -Wall -Wextra -Werror "$P/usb/test_observation.c" -o "$B/xhci-x86"
/usr/bin/arch -x86_64 "$B/xhci-x86"
for isa in arm64 x86_64
do
    /usr/bin/arch -"$isa" /usr/bin/python3 -B "$P/test_integrite.py"
done
```

Par architecture Darwin, cinq tests Rust de provenance/disposition et trois tests Rust historiques ont réussi, ainsi que les dix cas C et les dix-sept tests Python du gardien. Le test historique ignoré `trace_de_publication` produit des données pour un autre banc. Les 28 démarrages 6C et les fichiers historiques v2 ont été contrôlés séparément. Les six corruptions de métadonnées ont été exercées sur fichier ordinaire. Ne fournir au lecteur privé d’inventaires que les ZIP déjà approuvés. Garder sa sortie hors des preuves publiques. [Vérificateur des inventaires](../../../boot/novalogs/usb/inventaires.py)

Per Darwin architecture, five Rust origin/layout tests, three historical Rust tests, ten C cases and seventeen Python guardian tests passed. The ignored historical producer trace is an input to a different bench. The 28 archived 6C boots and historical v2 logical files were checked separately. Six metadata corruptions were exercised on the regular lab file. Keep the optional local hardware inventory projection private.

## Sources de conception · Design sources

- UEFI 2.10. Loaded Image, Device Path, LocateDevicePath et la fin des Boot Services permettent de décrire le chargement. Le contrôle ultérieur d'une incarnation USB requiert une observation continue. EFI describes the boot handle and path. Continuous media ownership requires additional evidence after handoff. [Boot services](https://uefi.org/specs/UEFI/2.10/07_Services_Boot_Services.html) · [Device paths](https://uefi.org/specs/UEFI/2.10/10_Protocols_Device_Path_Protocol.html)
- xHCI 1.2c, §4.22 et §7.1. Les sémaphores BIOS/OS et les bits SMI décrivent la remise de contrôle. Les anneaux, leurs propriétaires DMA et le drainage doivent être vérifiés séparément. Legacy ownership and SMI state are distinct from DMA ownership and queue drain. [Intel xHCI](https://www.intel.com/content/www/us/en/content-details/868295/extensible-host-controller-interface-for-universal-serial-bus-xhci-requirements-specification-r1-2c.html)
- USB Mass Storage Bulk-Only Transport 1.0, CBW, données et CSW. Établir le LUN, le sens, le tag, le statut et les résidus. The SCSI command status and a successful flush bound the durability statement to the device's reported completion. [USB-IF BOT](https://www.usb.org/document-library/mass-storage-bulk-only-10) · [T10 SBC-3 working draft](https://www.t10.org/ftp/t10/document.05/05-344r0.pdf)
- Intel VT-d. La déclaration DMAR, les autorisations réelles de traduction, la gestion des interruptions et les invalidations sont des observations distinctes. DMAR declarations alone do not establish active permissions or revocation. [Intel VT-d](https://www.intel.com/content/www/us/en/content-details/774206/intel-virtualization-technology-for-directed-i-o-architecture-specification.html)
- Linux 7.4.0-rc2, GPL-2.0, révision `97d73c8251226cf27cc6656b4c542869bb8c69fa`. Consultation en lecture seule sous `/Volumes/LinuxSources/linux`. Références techniques sans import de code. Read-only implementation references: `drivers/usb/host/pci-quirks.c:1159` (`quirk_usb_handoff_xhci`), `drivers/usb/host/xhci.c:121` (`xhci_halt`) et `:182` (`xhci_reset`), `drivers/usb/host/xhci-mem.c:1928` (`xhci_mem_cleanup`), `drivers/usb/storage/transport.c:1112` (`usb_stor_Bulk_transport`), `drivers/iommu/iommu.c:2384` (`iommu_attach_group`). Linux can halt and reset a host under its own device policy. NovaOS requires proof of scope and of the effects on neighbouring devices before such intervention.

Conserver l'archive vérifiée et ses empreintes, libérer le verrou et retirer les intermédiaires propres à cette campagne après contrôle des dépendances. Keep the verified evidence, release the lock, check for dependants and remove only this campaign's build outputs.
