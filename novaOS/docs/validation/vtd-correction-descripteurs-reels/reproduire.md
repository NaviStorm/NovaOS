# Vérification et décision opérateur / Verification and operator decision

Depuis le dépôt sur le Mac, préparer un fichier ordinaire neuf dans OS-build. Run from the repository root with a fresh regular output file, with 30 GiB free. No physical medium is needed.

```sh
set -eu
D=novaOS/docs/validation/vtd-correction-descripteurs-reels
P=novaOS/boot/preparation-a8
C=novaOS/boot/collecte-pci
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$C/test_retour.py"
python3 -B "$C/verifier_reels.py" "$D/preuves-q35.zip"
python3 -B "$P/geometrie.py" --descripteurs-reels ../OS-build/passif-reconstitue.img --octets 4005560320
```

SHA-256 · `c1f699460c04dcf08ce728532286f43fff9b9577ec4feb8b399cee04f230bd85`. Local delivery relative to the project repository · `../OS-archives/vtd-correction-descripteurs-reels/novaos-passif-c1f699460c04-4005560320.img`.

**Reconstruction depuis les sources / source build.** Utiliser le tarball Limine 10.8.5 identifié et vérifié par chargeur.sh et les outils de la campagne précédente. The following commands build the common PE and sign its configuration digest into that PE, then construct the FAT/GPT image. This is a digest binding, not an OEM Secure Boot signature.

```sh
: "${LIMINE_ARCHIVE:?archive Limine 10.8.5}"
Q=../OS-build/reproduction-pci-reels
mkdir -m 700 "$Q"
sh "$P/chargeur.sh" "$LIMINE_ARCHIVE" "$Q/limine"
python3 -B "$P/candidat.py" "$Q/final" "$Q/limine" --choix-collecte
python3 -B "$P/support_a8.py" "$Q/final/stage" "$Q/final.img" --octets 4005560320
```

**Rejeu privé / private replay.** L’outil historique relire.py exige un flux complet et un SHA-256 valide. Pour un film partiel, utiliser prefixes.py sur les lignes décodées par lire-qr.swift, dans un nouveau dossier privé, permissions 0700, umask 077. A new complete capture may be fed to the strict decoder. Keep original films and per-machine JSON private. Use separate old and current header directories for comparison. The following reproduces the two C libraries from Git and a rebuilt loader.

```sh
umask 077
: "${PRIVE:?répertoire privé neuf / fresh private output directory}"
: "${PAGES:?fichier texte QR / decoded QR lines}"
python3 -B "$C/prefixes.py" "$PRIVE/collecte" "$PAGES"
mkdir "$PRIVE/avant"
for assoc in inventaire:nova_a8 observations_pcie:nova_observations_pcie normalisation_pci:nova_normalisation_pci ressources_mmio:nova_ressources_mmio collecte_pci:nova_collecte_pci; do
    git show "e7d50e75d5a0434773f6924a81a7537a8bdfcfad:$P/${assoc%:*}.h" > "$PRIVE/avant/${assoc#*:}.h"
done
for version in avant apres; do
    inc="$PRIVE/avant"
    if test "$version" = apres; then inc="$Q/limine/common/protos"; fi
    clang -O2 -dynamiclib -fshort-wchar -I"$Q/limine/picoefi/inc" -I"$inc" "$C/rejeu_fonctions.c" -o "$PRIVE/$version.dylib"
    python3 -B "$C/rejouer_prefixe.py" "$PRIVE/$version.dylib" "$PRIVE/collecte/pages.txt" > "$PRIVE/$version.json"
done
```

**Banc ciblé / targeted Q35 run.** Utiliser le banc privé standard vtd-mmio-physique, le verrou commun, une copie inactive 5M pour toute la campagne et le contrôle des bases. Build the candidate in the bench’s final directory; create final.img at the exact geometry above. Run mmio.py with the virtualenv containing virt-firmware. Use the existing flatview and copie actions before the tests and retirer in a shell trap after the campaign, including failure. The following argument lists select the qualified paths:

```text
candidat discontinu --serie corrige --video
candidat quad --serie corrige --video --collecte-qr --deux-racines --collecte-longue
candidat efi-inactif --serie corrige
```

**Éventuel essai passif / future passive trial.** Une autorisation physique distincte est nécessaire. Employer le support identifié, le SHA intégral relu, le profil STANDARD accepté et le câble réseau débranché. L’entrée par défaut démarre après huit secondes et livre le diagnostic sans collecte QR. Pour une nouvelle preuve complète, sélectionner la seconde entrée avec la touche 2 au menu Limine. Filmer dès avant la sélection jusqu’au retour du journal et du verdict. Les pages sont affichées environ deux secondes chacune. Comparer le total capturé, l’empreinte du flux entier et l’en-tête PCI avant tout rejeu. Sur le MSI, attendre le franchissement de la fenêtre racine vide. Sur le Dynabook, attendre le franchissement des BAR vides avec conservation des vrais BAR. Consigner le prochain refus avec BDF et cause. Une absence de preuve ECAM/PI/DRHD doit laisser le refus actif. Abandonner selon la procédure passive convenue en cas de support incertain, de pilote activé, d’écriture inattendue, de blocage ou de verdict absent. Aucune écriture native des journaux.

A separately authorised operator may use the same verified medium on either machine. Disconnect Ethernet. Let the eight-second menu expire for passive diagnosis, or press 2 for the optical capture. Record the entire numbered sequence and restored terminal screen, then verify every page and the full digest offline. Expected progress is past the empty root memory windows on MSI and past empty BAR slots on Dynabook. Record any later refusal with BDF and cause. Missing ownership must keep ECAM/DRHD access closed. Abort on uncertain media, unexpected activation or write, stalled display or missing terminal verdict.
