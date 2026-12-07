# Reproduction sur fichiers ordinaires / Reproduction on regular files

## Vérifier les résultats publiés / Verify the published results

Depuis la racine du dépôt. Python standard suffit à la contrelecture native courante. Le vérificateur de signatures historique utilise l’environnement Python déjà qualifié du banc. Le rejeu complet construit et efface un seul fichier disque privé de 68 Mio dans `OS-build`. Il vérifie l’empreinte de l’image entière avant de lancer le vérificateur historique. Ni VM ni clé privée nécessaire.

Run from the repository root. The current native verifier needs only standard Python. The unchanged historical signature verifier uses the existing lab Python environment. Full replay stages one private 68 MiB regular disk file in `OS-build`, verifies its full digest, runs the original verifier and removes the file. The replay uses the public key.

```sh
set -eu
P=novaOS/boot/novalogs
D=novaOS/docs/validation/mmio-vtd-remise-usb
H=novaOS/docs/validation/novalogs-export-natif
LAB=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
(cd "$D" && shasum -a 256 -c SHA256SUMS)
(cd "$H" && shasum -a 256 -c SHA256SUMS)
python3 -B "$P/usb/preuves.py" "$D/q35.zip" --remise
python3 -B "$P/usb/test_preuves.py"
python3 -B "$P/usb/preuves.py" novaOS/docs/validation/novalogs-usb-physique/q35.zip --fichiers-historiques "$H/preuves-natives-v2.zip"
"$LAB" -B "$P/usb/rejouer_v2.py"
env PATH=/opt/homebrew/opt/openssl@3/bin:/usr/bin:/bin /usr/bin/python3 -B novaOS/boot/live-6c/contrelecture_6c.py verifier novaOS/docs/validation/live-noyau-6c/qualification-native.zip
python3 -B "$P/usb/profil.py" --check
python3 -B novaOS/scripts/generate_abi.py --check
```

Le ZIP Q35 contient les huit journaux série, les traces brutes dédupliquées par SHA-256, les compteurs d’entrée et de sortie, les valeurs QMP du pont, l’historique des magasins et les empreintes des disques. Pour chaque démarrage, `trace_intervalle` donne les deux positions en **octets** dans la trace. L’observateur arrête les vCPU aux deux points. Les lectures MMIO détaillées sont activées au premier point. Les commandes et les écritures sont suivies avant et après. Le retrait QMP a lieu pendant l’arrêt au premier point. Les interventions du banc portent sur la présence du média et la lecture externe des témoins. Le noyau ne reçoit ni les valeurs QMP ni un reçu du banc.

The archive contains serial logs, raw traces keyed by SHA-256, entry and terminal counters, bridge configuration, per-boot trust-store checks and disk hashes. Both offsets in `trace_intervalle` are **byte offsets**. vCPUs are stopped at both breakpoints. Detailed MMIO read tracing starts at kernel entry. Command and write observations also cover firmware boot. Hotplug faults occur while the guest is stopped at entry. Guest admission consumes neither QMP data nor a lab receipt.

## Reproduire les démarrages / Run the guest matrix

QEMU 11.1.4, Limine 10.8.5, rustc 1.99.1, OVMF x86_64 du banc, Secure Boot inactif. Utiliser uniquement des fichiers ordinaires, un répertoire privé neuf, le verrou commun et les originaux en lecture seule. La campagne contrôle PK, KEK, db et dbx à chaque utilisation de la copie puis revérifie les originaux après retrait de cette copie. L’option `--pont-seul` permet d’isoler le cas du pont. Pour retrouver le contre-exemple antérieur, ses journaux ciblés, sa configuration et ses empreintes sont conservés dans le fichier de comparaison.

Use the existing pinned lab environment and offline dependencies. The script creates disposable media, acquires the shared lock and uses one inactive OVMF store per campaign. It checks all four trust databases before and after each boot, removes the temporary store and rechecks the originals. The source tarball must match the digest in the loader build script. The Q35-only test uses no external network. The optional bridge-only run can be compared with the recorded before/after evidence. [Bridge regression](pont-avant.json)

```sh
set -eu
umask 077
A=novaOS/boot/preparation-a8
P=novaOS/boot/novalogs
B=../OS-build/novalogs-usb-physique
LAB=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
: "${LIMINE_ARCHIVE:?archive source Limine 10.8.5}"
test "$(df -k . | tail -1 | awk '{print $4}')" -gt 33554432
mkdir -p "$B"
Q=$(mktemp -d "$B/remise-XXXXXXXX")
sh "$A/chargeur.sh" "$LIMINE_ARCHIVE" "$Q/limine" --novalogs-usb
python3 -B "$A/candidat.py" "$Q/diagnostic" "$Q/limine" --novalogs-usb
"$LAB" -B "$P/usb/q35_natif.py" "$Q" --remise
set -- "$Q"/qualification-*
test "$#" -eq 1
RESULTATS=$1
python3 -B "$P/usb/preuves.py" "$Q/verification.zip" --depuis "$RESULTATS" --remise
python3 -B "$P/test_image.py" "$RESULTATS/diagnostic.img"
```

## Essais hôtes / Host checks

Les deux ISA Darwin exécutent le même lecteur, contre le fichier ordinaire démarré par Q35. Donner le chemin absolu canonique du fichier. Le précontrôle refuse un alias textuel contenant `..` avant toute lecture. L’essai des métadonnées utilise une vue privée du fichier. L’historique `trace_de_publication` est une entrée pour un autre banc. Les preuves correspondantes sont relues à partir de leur dépôt archivé. Le test `hotes.py` relit des captures des domaines et des interruptions ainsi que des fixtures de topologie. Les cibles bare-metal compilent la bibliothèque portable.

Both host ISAs read the same booted regular file. Its safety check rejects a non-canonical path before opening it. Metadata corruption tests operate on a private view. The ignored historical producer trace is an input to a different bench. Its signed recordings are verified separately. Host broker tests exercise archived domain and interrupt snapshots and hardware topology fixtures. The two bare-metal builds cover the portable library. [Host measurements and individual checks](mesures.json)

```sh
set -eu
T="$Q/tests"
mkdir "$T"
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export NOVA_IMAGE_Q35="$(cd "$RESULTATS" && pwd -P)/diagnostic.img"
for target in aarch64 x86_64; do
    isa=$target
    if test "$target" = aarch64; then isa=arm64; fi
    triple="$target-apple-darwin"
    /usr/bin/clang -arch "$isa" -std=c11 -O1 -fshort-wchar -Wno-unused-function \
        -I"$Q/limine/picoefi/inc" -I"$Q/limine/common/protos" "$P/usb/test_producteur.c" -o "$T/pi-$isa"
    "$T/pi-$isa"
    /usr/bin/clang -arch "$isa" -std=c11 -O1 "$P/usb/test_observation.c" -o "$T/efi-$isa"
    "$T/efi-$isa"
    for suite in "$P/usb/registres_tests.rs" "$A/mmio_tests.rs"; do
        nom=$(basename "$suite" .rs)
        "$RUSTC" --edition 2024 --target "$triple" --test "$suite" -o "$T/$nom-$isa"
        "$T/$nom-$isa"
    done
    rustup run stable cargo test --offline --locked --manifest-path "$P/Cargo.toml" --target "$triple" --target-dir "$T/cargo-$target"
    rustup run stable cargo test --offline --locked --manifest-path "$P/Cargo.toml" --target "$triple" --target-dir "$T/cargo-$target" \
        --test origine_usb image_de_la_campagne -- --ignored --nocapture
    /usr/bin/arch -"$isa" /usr/bin/python3 -B "$P/test_integrite.py"
done
for target in x86_64-unknown-none aarch64-unknown-none-softfloat; do
    rustup run stable cargo build --release --offline --locked --lib --manifest-path "$P/Cargo.toml" --target "$target" --target-dir "$T/lib-$target"
done
python3 -B "$A/hotes.py" "$Q/courtier"
```

La comparaison historique de sources utilise en entrée les deux fichiers de 68 Mio, leurs répertoires de construction (stage, cargo, paquets), et deux témoins d’arbre complet. Révision du dépôt `1589ea903fdec7956c46e34623ef1ab607980abc`. Conserver la chaîne d’outils et les chemins canoniques des sources lors d’une reconstruction à partir des sources. Le second témoin utilise exactement le même chemin que l’extraction à sous-arbres liés. La commande compare les fichiers logiques des ESP, les octets hors ESP, les ELF utilisateurs et les deux condensats embarqués. La procédure publique de rejeu ci-dessus n’exige aucun de ces anciens chemins.

The source-build comparison takes both 68 MiB regular files, their build directories (stage, cargo, paquets), and two full-tree control builds. Preserve toolchain and canonical checkout paths when reproducing the source-build experiment. Place the second full-tree control at the exact linked-projection source path for the same-path comparison. The portable archived-component replay above has no dependency on those historical paths. The original signed evidence remains separate from the current native qualification. [Results with four build contexts](reconstruction.json)

```sh
python3 -B "$P/usb/reconstruction.py" "$IMAGE_ORIGINALE" "$IMAGE_PROJETEE" \
    "$BUILD_ORIGINAL" "$BUILD_PROJETE" --temoins "$TEMOIN_DEPLACE" "$TEMOIN_MEME_CHEMIN"
```

La sonde utilise le désassemblage du noyau non dépouillé pour arrêter le BSP immédiatement après la lecture de IA32_PAT puis à l’entrée du lecteur xHCI. `query-pci`, `info registers`, `info mtree -f` et les mots de RAM lus avec `xp` sont des mesures externes, absentes du contrat transmis à NovaOS. Le test de contrelecture altère les droits de deux feuilles, le type PAT, la présence du mapping final, puis la concordance entre série et registres. Le pic résident des deux processus de test GPT/FAT se mesure avec `/usr/bin/time -l` sur l’exécutable Rust affiché par Cargo, d’abord avec `--list`, puis avec `--ignored --nocapture image_de_la_campagne` et la même variable NOVA_IMAGE_Q35.

The observer resolves the actual RDMSR and reader instructions in the unstripped ELF. QMP supplies PCI geometry, CPU register state and raw RAM entries to the observer only. The offline checks reject changes to the PTE permissions, PAT, terminal mapping, port state and IRQ state. On Darwin, run `/usr/bin/time -l` on the test binary printed by Cargo, first with `--list`, then with `--ignored --nocapture image_de_la_campagne` and the same NOVA_IMAGE_Q35. [QEMU monitor](https://www.qemu.org/docs/master/system/monitor.html) · [Intel paging and PAT](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-3a-part-1-manual.pdf)

## References

- Intel VT-d et architecture xHCI. La base déclarée dans DMAR, le domaine actif et l’achèvement d’une invalidation sont des preuves distinctes. Les états du sémaphore BIOS/OS, de CRCR, de PORTSC et de l’interrupteur décrivent des préconditions de remise. A halted xHCI or a configured DCBAAP cannot establish DMA ownership or drain. [Intel VT-d](https://www.intel.com/content/www/us/en/content-details/774206/intel-virtualization-technology-for-directed-i-o-architecture-specification.html) · [Intel xHCI 1.2c](https://www.intel.com/content/www/us/en/content-details/868295/extensible-host-controller-interface-for-universal-serial-bus-xhci-requirements-specification-r1-2c.html)
- UEFI PI 1.8 et EDK II stable202411, BSD-2-Clause-Patent. GCD identifie une allocation, le pont hôte en est le producteur. Les méthodes PCI I/O restent réservées à la phase firmware. EDK II's allocator, root bridge and xHCI teardown explain the provenance and the controller state that must be rechecked after EBS. [DXE services](https://uefi.org/specs/PI/1.8/V2_Services_DXE_Services.html) · [Host bridge allocator](https://github.com/tianocore/edk2/blob/edk2-stable202411/MdeModulePkg/Bus/Pci/PciHostBridgeDxe/PciHostBridge.c) · [xHCI DXE](https://github.com/tianocore/edk2/blob/edk2-stable202411/MdeModulePkg/Bus/Pci/XhciDxe/Xhci.c)
- QEMU, modèle Q35 et IOMMU Intel. Le pont hôte émule PCIEXBAR. L’implémentation IOMMU place sa région MMIO dans le modèle et la table ACPI la déclare. Ces choix du modèle ne constituent pas une deuxième ressource remise à l’invité. QMP and trace events are independent observations. Guest admission never imports the emulator's memory map. [Q35 chipset](https://qemu.googlesource.com/qemu/+/refs/heads/master/hw/pci-host/q35.c) · [Intel IOMMU model](https://qemu.googlesource.com/qemu/+/dd4bc5f1cfe92531d654c71e7703b3895afb05df/hw/i386/intel_iommu.c)
- Linux 7.4-rc2, GPL-2.0, révision `97d73c8251226cf27cc6656b4c542869bb8c69fa` consultée localement en lecture seule. `drivers/iommu/intel/dmar.c`, lignes 881 et 1039, distingue validation d’une unité et mapping. `drivers/usb/host/pci-quirks.c`, fonction `quirk_usb_handoff_xhci` ligne 1159, illustre le traitement du sémaphore et des SMI. FreeBSD releng/14.3 requests memory through the parent bus. OpenBSD acpidmar 1.21 uses bus-space. Their allocation policies are specific to their kernels. NovaOS uses its own checks and original implementation. [FreeBSD intel_drv.c](https://github.com/freebsd/freebsd-src/blob/releng/14.3/sys/x86/iommu/intel_drv.c#L189) · [OpenBSD acpidmar 1.21](https://cvsweb.openbsd.org/src/sys/dev/acpi/acpidmar.c?rev=1.21) · [Referenced files and licences](../vtd-mmio-physique/comparaison.md)
- Intel Tiger Lake, BSD-2-Clause-Patent. La bibliothèque lit avec des opérations de 32 bits les bases basses des quatre moteurs iTBT. L’en-tête les nomme explicitement LOW. Cette source seule ne garantit pas la valeur des bits hauts de l’adresse physique de chaque unité. The common profile cannot infer complete iTBT apertures from those low words alone. [Register definitions](https://github.com/slimbootloader/slimbootloader/blob/3b1bb15e4370490ccb50f11a8217189c2963ab8a/Silicon/TigerlakePkg/Include/Register/VtdRegs.h) · [Intel implementation](https://github.com/slimbootloader/slimbootloader/blob/3b1bb15e4370490ccb50f11a8217189c2963ab8a/Silicon/TigerlakePkg/Library/VTdLib/VTdLib.c)
