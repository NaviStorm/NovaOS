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

**Banc autorisé.** L’OVMF Q35 QEMU 11.1.3, le magasin original 5O archivé, le QMP/GDB local, le verrou commun et l’environnement Python 5E existant sont nécessaires. Les scripts épinglent le PE et l’archive 5O avant création de la copie. La seule entrée ajoutée est l’empreinte Authenticode de ce PE. Ils relisent les quatre variables protégées à la sortie, vérifient les témoins, puis détruisent leurs magasins temporaires. Relever les compteurs dès l’entrée EFI et garder les lectures préalables et le repli dans le bilan. Les essais suivants n’utilisent ni un pilote réseau physique ni le lanceur UDP historique. [Qualification](../../boot/preparation-a8/qualification.py) · [Deuxième capacité](../../boot/preparation-a8/geometrie_q35.py) · [Diff du magasin](../validation/preparation-a8/variables.json)

**Authorized lab.** QEMU uses local GDB/QMP, a read-only USB image, an internal SATA witness, isolated Ethernet hubs and disposable copies of the reference store. Rejection tests cover the original store, an altered PE, an altered configuration and an embedded driver. Never admit a newly built PE with a different digest under this authorization. Reproduce earlier networking results by reading their archived captures. The independent UDP Q35 launcher initializes additional variables and is outside this procedure.

```sh
py5e=../OS-worktrees/diagnostic-uefi-phase5e/novaOS/build/phase5e-tools/venv/bin/python
python3 -B "$d/qualification.py" "$py5e" "$r/live" "$r/commun.img" "$r/mesures"
python3 -B "$d/geometrie_q35.py" "$py5e" "$r/live" "$r/capacite.img" "$r/commun.img" "$r/geometrie"
```

Après relecture des mesures et empreintes, vérifier l’arrêt des processus et la libération du verrou. Nettoyer uniquement les fichiers temporaires de cette exécution. Le magasin 5O compressé reste un intrant historique. After verification, retain the minimum evidence, confirm VM shutdown and lock release and remove only this run’s temporary files. Preserve the reference store.
