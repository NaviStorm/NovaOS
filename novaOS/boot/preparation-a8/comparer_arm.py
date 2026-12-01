"""Compare le noyau GICv2 courant et le parent avec la même chaîne et les mêmes chemins."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

NOVA = Path(__file__).resolve().parents[2]
REPO = NOVA.parent
sys.path.insert(0, str(NOVA / "tests/ethernet_pci"))
from contexte_temp import repertoire

REFERENCE = "75cc2affab051b9571fdf198ea7219a0fe4214c4"
CIBLE = "aarch64-unknown-none-softfloat"


def comparer_chargement(ancien, nouveau):
    """Localise chaque octet différent des PT_LOAD, y compris les données."""

    def segments(elf):
        if elf[:6] != b"\x7fELF\x02\x01" or struct.unpack_from("<H", elf, 18)[0] != 183:
            raise ValueError("Format AArch64 attendu")
        offset = struct.unpack_from("<Q", elf, 32)[0]
        taille, nombre = struct.unpack_from("<HH", elf, 54)
        if taille != 56 or not nombre or offset + taille * nombre > len(elf):
            raise ValueError("En-têtes de programme invalides")
        return [
            s
            for i in range(nombre)
            if (s := struct.unpack_from("<II6Q", elf, offset + i * taille))[0] == 1
        ]

    ph = segments(ancien)
    if not ph or ph != segments(nouveau) or ancien[16:32] != nouveau[16:32]:
        raise ValueError("Disposition ou point d'entrée différents")
    nom = "kernel/src/boot.rs"
    original = subprocess.check_output(
        ["git", "show", REFERENCE + ":novaOS/" + nom], cwd=REPO
    ).splitlines()
    actuel = (NOVA / nom).read_bytes().splitlines()
    emplacements = []
    mesures = []
    for _, droits, off, va, _, taille, _, _ in ph:
        avant, apres = ancien[off : off + taille], nouveau[off : off + taille]
        if len(avant) != taille or len(apres) != taille:
            raise ValueError("Segment tronqué")
        mesures.append(
            dict(
                droits=droits,
                virtuel=va,
                octets=taille,
                ancien=sha256(avant).hexdigest(),
                courant=sha256(apres).hexdigest(),
            )
        )
        if avant == apres:
            continue
        if droits != 4:
            raise ValueError("Segment exécutable ou inscriptible différent")
        for i in sorted(
            {i & ~7 for i, (a, b) in enumerate(zip(avant, apres)) if a != b}
        ):
            if i < 16 or i + 8 > taille:
                raise ValueError("Donnée inconnue en lecture seule")
            ptr, n, a, col = struct.unpack_from("<QQII", avant, i - 16)
            p, m, b, col2 = struct.unpack_from("<QQII", apres, i - 16)
            if (
                (ptr, n, col) != (p, m, col2)
                or not va <= ptr <= va + taille - n
                or n != len(nom)
            ):
                raise ValueError("Différence hors d'un emplacement source vérifiable")
            if (
                avant[ptr - va : ptr - va + n] != nom.encode()
                or apres[ptr - va : ptr - va + n] != nom.encode()
            ):
                raise ValueError("Source inconnue")
            if not (
                0 < a <= len(original)
                and 0 < b <= len(actuel)
                and 0 < col <= len(original[a - 1])
            ):
                raise ValueError("Position du diagnostic invalide")
            assertion = (
                b"assert!(!RETIRED.load(core::sync::atomic::Ordering::Acquire));"
            )
            if (
                original[a - 1] != actuel[b - 1]
                or actuel[b - 1][col - 1 :] != assertion
            ):
                raise ValueError("Assertion différente")
            emplacements.append(
                dict(fichier=nom, avant=a, apres=b, colonne=col, offset_fichier=off + i)
            )
    return dict(segments=mesures, positions_diagnostics=emplacements)


def comparer(sortie, dependances):
    racine = repertoire(sortie, neuf=True)
    src = racine / "sources"
    fichiers = set()
    for nom in dependances.read_text().split()[1:]:
        p = Path(nom).resolve()
        if p.is_file() and REPO in p.parents:
            fichiers.add(p.relative_to(REPO).as_posix())
    fichiers.update(
        (
            "novaOS/Cargo.toml",
            "novaOS/Cargo.lock",
            "novaOS/.cargo/config.toml",
            "novaOS/kernel/Cargo.toml",
            "novaOS/kernel/build.rs",
            "novaOS/kernel/linker.ld",
            "novaOS/libs/nova-system/Cargo.toml",
            "novaOS/libs/nova-system/src/lib.rs",
            "novaOS/boot/diagnostic-5u/Cargo.toml",
            "novaOS/boot/diagnostic-5u/lib.rs",
        )
    )
    # build.rs compile et incorpore aussi des ELF utilisateurs. Le fichier .d
    # du noyau final n'énumère pas les sources lues par ces sous-compilations.
    composants = [
        "novaOS/user",
        "novaOS/libs",
        "novaOS/abi",
        "novaFS/src",
        "novaFS/Cargo.toml",
        "components",
        "novaOS/tests/ethernet_v1",
        "novaOS/tests/ethernet_pci",
    ]
    inventaire = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", "-z", REFERENCE, "--", *composants],
        cwd=REPO,
    )
    fichiers.update(p.decode() for p in inventaire.split(b"\0") if p)
    if "novaOS/kernel/src/arch/aarch64/gicv2.rs" not in fichiers:
        raise ValueError("Dépendances du noyau GICv2 requises")
    for f in sorted(fichiers):
        p = src / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(
            subprocess.check_output(["git", "show", REFERENCE + ":" + f], cwd=REPO)
        )
    rust = subprocess.check_output(
        ["rustup", "which", "--toolchain", "stable", "rustc"], text=True
    ).strip()
    changements, empreintes = [], {}
    for profil in ("reference", "courant"):
        if profil == "courant":
            for f in sorted(fichiers):
                data = (REPO / f).read_bytes()
                if (src / f).read_bytes() != data:
                    (src / f).write_bytes(data)
                    changements.append(f)
        cible = racine / profil
        flags = [
            "-C",
            "no-redzone=yes",
            "-C",
            "relocation-model=static",
            "-C",
            "link-arg=-zmax-page-size=4096",
            "--remap-path-prefix",
            str(src) + "=/nova",
            "--remap-path-prefix",
            str(cible) + "=/build",
        ]
        env = {
            **os.environ,
            "RUSTC": rust,
            "CARGO_TARGET_DIR": str(cible),
            "CARGO_ENCODED_RUSTFLAGS": "\x1f".join(flags),
        }
        with (racine / (profil + ".log")).open("x") as log:
            subprocess.run(
                [
                    "rustup",
                    "run",
                    "stable",
                    "cargo",
                    "build",
                    "--offline",
                    "--locked",
                    "--release",
                    "-p",
                    "novaos",
                    "--target",
                    CIBLE,
                ],
                cwd=src / "novaOS",
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        empreintes[profil] = sha256(
            (cible / CIBLE / "release/novaos").read_bytes()
        ).hexdigest()
    resultat = dict(
        base=REFERENCE,
        elf=empreintes,
        differences_sources=changements,
        nombre_sources=len(fichiers),
        identiques=empreintes["reference"] == empreintes["courant"],
    )
    resultat["chargement"] = comparer_chargement(
        *[
            (racine / profil / CIBLE / "release/novaos").read_bytes()
            for profil in ("reference", "courant")
        ]
    )
    (racine / "resultat.json").write_text(json.dumps(resultat, indent=2) + "\n")
    return True


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    p.add_argument("dependances", type=Path)
    a = p.parse_args()
    sys.exit(0 if comparer(a.sortie, a.dependances) else 1)
