# SPDX-License-Identifier: MIT
"""Rassembler dans une sortie neuve après les vérificateurs de campagne.
Assemble into a fresh directory after running the campaign verifiers.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def lire(p):
    return json.loads(p.read_bytes())


def sauver(p, valeur):
    p.write_text(json.dumps(valeur, sort_keys=True, indent=2, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for nom in ("r", "b", "q", "sortie"):
        parser.add_argument(nom, type=Path)
    args = parser.parse_args()
    r, b, q, d = args.r, args.b, args.q, args.sortie
    # The published revision adds evidence only. Refuse to attach the tested
    # source ID to an unrelated checkout or edited tracked implementation.
    sources = "275fc5f5723aadcae652faca5c4be4727775643b"
    subprocess.run(["git", "diff", "--exit-code", "--quiet", sources, "--",
                    "novaOS", ":(exclude)novaOS/docs"], check=True)
    d.mkdir()
    for nom in ("acteurs.json comparaison.json qualification.json hotes-bar.json "
                "capacites.md population.md ethernet.zip traces.zip huit.png mono.png "
                "six.png qr.png qr_brut.png qr_fragment.png qr_haut.png standard.png "
                "standard_fragment.png standard_haut.png hhdm-ancienne.png "
                "hhdm-compacte.png hhdm-corrigee.png").split():
        shutil.copyfile(b / "preuves" / nom, d / nom)
    for src, dst in (("titre-arm64", "delegation"), ("unites-aarch64", "unites"),
                     ("horloge", "horloge"), ("pile", "pile")):
        shutil.copyfile(r / (src + ".txt"), d / (dst + ".txt"))
    shutil.copyfile(q / "hotes/abi.log", d / "abi.txt")
    for essai in ("protection", "reessai"):
        preuve = (r / f"{essai}-arm64.log").read_bytes()
        if not preuve or preuve != (r / f"{essai}-x86_64.log").read_bytes():
            raise ValueError(essai)
        (d / f"{essai}.txt").write_bytes(preuve)
    tests = []
    for arch, cpu in (("aarch64", "arm64"), ("x86_64", "x86_64")):
        tests.append(arch)
        for src in (r / f"vtd-{arch}.log", b / "pilotes" / arch / "validation.txt",
                    q / "hotes" / f"parcours_natif-{cpu}.log"):
            tests.extend(s for s in src.read_text().splitlines() if s.startswith(("test ", "running ")))
        for src, dst in ((f"titre-{cpu}", "delegation"), (f"unites-{arch}", "unites")):
            if digest(r / (src + ".txt")) != digest(d / (dst + ".txt")):
                raise ValueError(src)
    (d / "tests-hotes.txt").write_text("\n".join(tests) + "\n")
    texte = (r / "verification.log").read_text()
    if not texte.rstrip().endswith("Qualification Ethernet active Q35 vérifiée"):
        raise ValueError("qualification")
    bilan, _ = json.JSONDecoder().raw_decode(texte[texte.rindex("\n{\n")+1:])
    sauver(d / "mesures-reseau.json", bilan)
    (d / "verification.txt").write_text(texte)
    qual = lire(d / "qualification.json")
    image, = q.glob("photo-*/novaos-vtd.img")
    if (image.stat().st_size != qual["taille"] or digest(image) != qual["image"]
            or digest(q / "reconstruite.img") != qual["image"]):
        raise ValueError("image")
    subprocess.run(["cmp", image, q / "reconstruite.img"], check=True)
    actif = {f.parent.name: lire(f)["noyau"] for f in b.glob("*/controle.json")
             if "noyau" in lire(f)}
    sauver(d / "construction.json", dict(
        base="e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9",
        sources=sources, code="36aa71af2bae70c97cb6ed1babb51514ac9b7829",
        abi=digest(Path("novaOS/abi/syscalls.toml")),
        actif_campagne=digest(r / "actif.elf"),
        actif_reconstruit=digest(r / "controle-actif.elf"),
        actif_par_essai=actif, comparaison_integrale=True,
        image=qual["image"], taille=qual["taille"], pilotes=lire(d / "acteurs.json")["pilotes"]))


if __name__ == "__main__":
    main()
