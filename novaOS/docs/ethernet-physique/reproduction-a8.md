# Reproduction sur fichiers ordinaires / Regular-file reproduction

Depuis la racine du dépôt, ces commandes relisent les preuves et reconstruisent le support dans un nouveau fichier. La dernière construction vérifie GPT et FAT32. Le contenu doit produire `134bcb6504d9fdb4bf31c9aead3d47928b5583258017d4e30d61fb6fa215c0e2` pour 4 005 560 320 octets. Aucun chemin de périphérique et aucune écriture physique. From the repository root, replay the evidence and regenerate the Kingston geometry into a new regular file. The result must match the digest above. Verify adequate free space under OS-build before proceeding.

```sh
set -eu
d=novaOS/boot/preparation-a8
p=novaOS/docs/validation/preparation-a8
b=$(cd ../OS-build && pwd -P)
df -k "$b"
r=$(mktemp -d "$b/verification-a8.XXXXXXXX")
python3 -B "$d/preuves.py" --police "$HOME"/.cargo/registry/src/*/font8x8-0.3.1/src/legacy.rs
(cd "$p" && shasum -a 256 -c SHA256SUMS)
python3 -B "$d/geometrie.py" "$r/capacite.img" --octets 4005560320
python3 -B novaOS/tests/ethernet_pci/preuves.py
```

**Construction complète.** Rust stable et la cible x86_64-unknown-none, Cargo en mode hors ligne, LLVM, les outils de construction Limine et les dépendances épinglées doivent être présents. Utiliser l’archive source amont Limine 10.8.5, SHA-256 `84e1e2789a0be980f791627da0e9b189b9ae95cf629acd1994992ba3dc275c5d`. Le constructeur applique le correctif USB existant puis l’extension d’inventaire. Le service utilisateur incorpore les manifestes et paquets signés de laboratoire. L’ESP contient les notices tierces. Conserver le même compilateur pour reproduire les binaires via la chaîne de livraison. [Source amont](https://github.com/limine-bootloader/limine/releases/tag/v10.8.5) · [Scripts et licences des familles Ethernet](sources.md)

**Full rebuild.** Supply the exact Limine source archive and existing stable Rust, LLVM and build tools. Use an empty directory under OS-build. The image includes third-party notices and laboratory package signatures. Changing the toolchain or an input may change the PE digest and invalidate the disposable admission.

```sh
export PATH="/opt/homebrew/opt/llvm/bin:$PATH"
sh "$d/chargeur.sh" "$LIMINE_ARCHIVE" "$r/limine"
python3 -B "$d/candidat.py" "$r/live" "$r/limine"
python3 -B "$d/support_a8.py" "$r/live/stage" "$r/commun.img"
python3 -B "$d/support_a8.py" "$r/live/stage" "$r/commun.img" --verifier
python3 -B "$d/hotes.py" "$r/courtier"
python3 -B novaOS/tests/ethernet_pci/hotes.py "$r/ethernet" --media "$r/live/paquets"
env PATH=/usr/bin:/bin:/opt/homebrew/bin TMPDIR="$r" /opt/homebrew/bin/python3 -B novaOS/tests/abi_registre.py
```

### Portée des anciens lanceurs / Historical launchers

Les mesures de la génération 5879dc09 restent relisibles. Les constructeurs historiques et leurs lanceurs de VM demandent désormais des accords ponctuels distincts. Ils peuvent créer plusieurs sorties et ne conviennent pas à une autorisation limitée à une banque. La procédure courante vérifie la même banque avant et après chaque démarrage, conserve le refus et impose sa suppression finale. [Procédure pour une copie unique](../validation/a8-diagnostic-final/reproduction.md)

The historical results remain available for offline verification. Historical multi-store launchers require separate approvals and fall outside a single-bank authorization. The current procedure checks the same bank before and after each boot, includes the rejected image and requires final removal. [Single-bank procedure](../validation/a8-diagnostic-final/reproduction.md)
