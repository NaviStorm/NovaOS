"""Conserver les témoins publiables et relire le rendu sans QEMU ni magasin UEFI."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from zipfile import Path as ZipPath, ZipFile

from archives import empreinte, json_bytes, membre
from archives_mmio import CAS, OCTETS, digest, verifier_registres
from archives_multi import chaine, verifier_banque, verifier_passif
from pixels_regression import comparer
from qualifier import exiger, trames

BASE = "54de8e43ee099cc20fdbe6fc5f7854439fec94b6"
PERIPHERIQUE = "bochs-display"
ECART = "mmio-final-mono-v1366x768"


def noms(modes):
    for cas in CAS:
        yield f"mmio-final-{cas}-bar", cas, "final", None
    yield "mmio-temoin-quad-bar", "quad", "temoin", None
    for w, h in sorted(set(map(tuple, modes)) | {(3840, 2160)}):
        yield f"mmio-final-mono-v{w}x{h}", "mono", "final", [w, h]
    yield "mmio-final-mono-bochs1366", "mono", "final", [1366, 768]


def ajouter(z, nom, raw):
    if not nom.endswith((".ppm", ".pcap")):
        exiger(not re.search(rb"/Users/|/Volumes/|-----BEGIN [^-]*PRIVATE KEY|github_pat_|ghp_", raw),
               "Chemin privé ou secret dans " + nom)
    membre(z, nom, raw)


def creer(b, destination):
    profil = b / "inactif"
    sv = lambda f: json.loads(f.read_bytes())
    modes = sv(profil/"mmio-final-mono-bar/resultat.json")["gop"]["modes"]
    images = {}
    for nom in ("final", "temoin", "reproduction"):
        path = b/(nom+".img")
        exiger(path.stat().st_size == OCTETS, "Capacité")
        images[nom] = digest(path)
    exiger(images["final"] == images["reproduction"] != images["temoin"], "Reconstruction")
    stage = {f.name: digest(f) for f in (b/"final/stage").iterdir() if f.is_file()}
    exiger(all(digest(b/"reproduction/stage"/n) == sha for n,sha in stage.items()), "Composants")
    pe = digest(b/"limine-qualifie/bin/BOOTX64.EFI")
    exiger(pe == digest(b/"limine-repro-bar/bin/BOOTX64.EFI"), "Reconstruction PE")
    info = dict(base=BASE, octets=OCTETS, images=images, stage=stage, modes=modes,
                compact=digest(b/"compact.img"), pe_avant_configuration=pe,
                noyau_arm=digest(b/"cargo-arm/aarch64-unknown-none-softfloat/release/novaos"),
                qemu=subprocess.check_output(["qemu-system-x86_64","--version"],text=True).splitlines()[0],
                rustc=subprocess.check_output(["rustup","run","stable","rustc","--version"],text=True).strip())
    with ZipFile(destination, "x") as z:
        ajouter(z, "construction.json", json_bytes(info))
        for nom in ("retrait.json", "flatview.json", "hotes-final.txt", "abi.txt"):
            ajouter(z, nom, (b/nom).read_bytes())
        for cpu in ("arm64", "x86_64"):
            for suite in ("rendu","mmio","remise"):
                nom = f"{suite}-{cpu}.txt"
                # Cargo imprime le chemin absolu dans la ligne de lancement.
                lignes = (b/nom).read_text().splitlines()
                ajouter(z, "hotes/"+nom, ("\n".join(l for l in lignes if "/Users/" not in l)+"\n").encode())
        for nom, cas, typ, demande in noms(modes):
            run = profil/nom
            serie = (run/"serie.log").read_text().splitlines()
            journal = [l for l in serie if l.startswith("A8 ")]
            ram, = [l for l in serie if l.startswith("Console RAM UTF-8 ")]
            media = images[typ]
            if demande:
                mode = b/"modes"/("%dx%d" % tuple(demande))
                exiger(digest(mode/"NOVAOS.ELF") == stage["NOVAOS.ELF"], "ELF de la variante")
                media = digest(mode.with_suffix(".img"))
            resume = dict(journal=journal, ram=ram, image=media, demande=demande)
            ajouter(z, nom+"/serie.json", json_bytes(resume))
            ajouter(z, nom+"/controle.json", (profil/(nom+"-controle.json")).read_bytes())
            for f in ("intel.pcap","inconnu.pcap","ecran.ppm"):
                ajouter(z, nom+"/"+f, (run/f).read_bytes())
            if nom != ECART:
                ajouter(z, nom+"/resultat.json", (run/"resultat.json").read_bytes())


def relire(archive, police):
    with ZipFile(archive) as z:
        exiger(z.testzip() is None and len(z.namelist()) == len(set(z.namelist())), "CRC ou doublon")
        doc = lambda n: json.loads(z.read(n))
        info, retrait, flat = (doc(n) for n in ("construction.json","retrait.json","flatview.json"))
        ouvertures = chaine(retrait)
        exiger(info["base"] == BASE and info["octets"] == OCTETS
               and info["images"]["final"] == info["images"]["reproduction"] != info["images"]["temoin"]
               and not flat["cpu_demarre"] and flat["verrou_libere"], "Origine")
        essais = {}
        for nom, cas, typ, demande in noms(info["modes"]):
            run = ZipPath(z, nom+"/")
            c = doc(nom+"/controle.json")
            verifier_banque(nom, c["banque"], retrait, ouvertures)
            exiger("liberation" in c["verrou"] and retrait["archive_originale"] in c["originaux"], "Original ou verrou")
            s = doc(nom+"/serie.json")
            if not demande:
                exiger(s["image"] == info["images"][typ], "Candidat")
            if nom == ECART:
                e = comparer((run/"ecran.ppm").read_bytes(), s["journal"], police)
                exiger(e["largeur"] == 1360 and e["hauteur"] == 768 and e["divergents"] > 0
                       and any(l.startswith("A8 Surface 1366x768 |") for l in s["journal"])
                       and all(not trames((run/f).read_bytes()) for f in ("intel.pcap","inconnu.pcap")),
                       "Contre-exemple vidéo")
            else:
                r = doc(nom+"/resultat.json")
                exiger([l for l in r["journal"] if l.startswith("A8 ")] == s["journal"], "Journal affiché")
                e = verifier_passif(run, cas, police, image=s["image"], vcpu=CAS[cas],
                                    lignes_qmp_alignees=nom.endswith("bochs1366"))
                if cas != "efi-inactif":
                    verifier_registres(r, typ == "temoin", flat["fenetre"])
                    g = r["gop"]
                    wh = [g["largeur"], g["hauteur"]]
                    exiger(wh == [e["largeur"],e["hauteur"]] and g["pitch"] >= 4*wh[0]
                           and g["controleur"] == (PERIPHERIQUE if nom.endswith("bochs1366") else "VGA"),
                           "GOP et scanout")
                    if g["natif"] in g["modes"]:
                        exiger(wh == g["natif"], "EDID prioritaire")
                    elif demande in g["modes"]:
                        exiger(wh == demande, "Mode explicite")
                    else:
                        exiger(wh[0]*wh[1] == max(w*h for w,h in g["modes"]), "Aire maximale")
            exiger(re.fullmatch(r"Console RAM UTF-8 (\d+)/(\d+) octets", s["ram"]), "Mémoire")
            essais[nom] = dict(e, memoire=s["ram"])
        return dict(image=info["images"]["final"], ouvertures=len(ouvertures), essais=essais)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("police",type=Path)
    cli.add_argument("--depuis",type=Path)
    a = cli.parse_args()
    if a.depuis:
        creer(a.depuis,a.archive)
    print(json.dumps(relire(a.archive,a.police),ensure_ascii=False,indent=2))
