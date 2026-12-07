"""Archivage minimal de la campagne et relecture hors VM, sans extraction."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZIP_DEFLATED, Path as ZipPath, ZipFile, ZipInfo

from qualifier import NOMINAUX_HISTORIQUES, REFUS, exiger, verifier

PROFILS = (*NOMINAUX_HISTORIQUES, *REFUS)
FICHIERS = ("controle.json", "ethernet.pcap", "qemu.log")
LOGS = {
    "modeles.txt": "modeles-hotes.log",
    "historique.txt": "relecture-historique.txt",
}
for arch in ("aarch64", "x86_64"):
    LOGS.update({
        f"{arch}/resolveur.txt": f"tests-resolveur-{arch}.txt",
        f"{arch}/pci.txt": f"rejeu-livraison/{arch}/resultat.txt",
        f"{arch}/courtier.txt": f"hotes-courtier/{arch}.txt",
        f"{arch}/pilotes.txt": f"pilotes-hotes/{arch}/validation.txt",
    })


def json_bytes(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def empreinte(data):
    return sha256(data).hexdigest()


def trace_publique(data):
    motifs = (b"e1000e_irq_msix_notify_postponed_vec ", b"e1000e_irq_rearm_timer ",
              b"e1000e_irq_postponed_by_xitr ", b"e1000e_irq_ims_clear_set_imc ",
              b"msix_write_config dev e1000e enabled ", b"vtd_ir_remap_msi ", b"vtd_dmar_fault ", b"e1000e_irq_msi_notify ",
              b"e1000e_irq_msix_notify_vec ", b"e1000e_tx_descr ", b"e1000e_rx_descr ",
              b"qemu-system-x86_64: Interrupt Mask set, ",
              b"qemu-system-x86_64: New fault is not recorded due to compression of faults",
              b"qemu-system-x86_64: vtd_iommu_translate: detected translation failure (dev=",
              b"qemu-system-x86_64: vtd_iova_to_sspte: detected sspte permission error (iova=")
    lignes = data.splitlines(keepends=True)
    for ligne in lignes:
        exiger(ligne.startswith(motifs) or ligne.startswith(b"qemu-system-x86_64: terminating on signal 15"),
               "Trace QEMU inattendue")
    return b"".join(ligne for ligne in lignes if ligne.startswith(motifs))


def membre(zipfile, nom, data):
    if not nom.endswith(".pcap"):
        exiger(not re.search(rb"/Users/|/Volumes/|-----BEGIN [^-]*PRIVATE KEY|github_pat_|ghp_", data),
               f"Donnée privée potentielle dans {nom}")
    info = ZipInfo(nom, date_time=(1980, 1, 1, 0, 0, 0))
    info.external_attr = 0o100644 << 16
    zipfile.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def creer(racine, destination):
    reference = (racine / "cargo-portable.elf").read_bytes()
    exiger(reference == (racine / "reproduction-cargo-portable.elf").read_bytes(),
           "Les deux constructions indépendantes divergent")
    noyau = empreinte(reference)
    acteur, = {p.read_bytes() for p in (racine / "cargo").glob(
        "x86_64-unknown-none/release/build/novaos-*/out/82574-natif.elf")
        if p.read_bytes() in reference}
    out = {}
    for profil in PROFILS:
        run = racine / ("preuve" + profil.replace("-", ""))
        verifier(run)
        exiger((run / "stage/NOVAOS.ELF").read_bytes() == reference, "Noyau testé différent")
        for nom in FICHIERS:
            data = (run / nom).read_bytes()
            out[f"q35/{profil}/{nom}"] = trace_publique(data) if nom == "qemu.log" else data
    for nom, source in LOGS.items():
        out["hotes/" + nom] = (racine / source).read_bytes()
    out["controle-ovmf.json"] = (racine / "retrait.json").read_bytes()
    # L'ELF avec symboles sert au débogueur. Le support utilise l'ELF sans symboles.
    out["construction.json"] = json_bytes({
        "base_git": "6b9137432d2ba43148b45e1258833d9cb6aaba37",
        "toolchain": subprocess.check_output(["rustup", "run", "stable", "rustc", "--version"], text=True).strip(),
        "qemu": subprocess.check_output(["qemu-system-x86_64", "--version"], text=True).splitlines()[0],
        "cible": "x86_64-unknown-none", "feature": "vtd-natif-q35",
        "elf_octets": len(reference), "elf_sha256": noyau,
        "acteur_octets": len(acteur), "acteur_sha256": empreinte(acteur),
        "reconstruction_elf_identique": True,
    })
    with ZipFile(destination, "x") as z:
        for nom, data in sorted(out.items()):
            membre(z, nom, data)
    return relire(destination)


def relire(archive):
    with ZipFile(archive) as z:
        attendus = {f"q35/{mode}/{n}" for mode in PROFILS for n in FICHIERS}
        attendus.update("hotes/" + n for n in LOGS)
        attendus.update(("controle-ovmf.json", "construction.json"))
        exiger(sorted(z.namelist()) == sorted(attendus) and z.testzip() is None, "Inventaire ou CRC")
        info = json.loads(z.read("construction.json"))
        uefi = json.loads(z.read("controle-ovmf.json"))
        exiger(uefi["copie_supprimee"] and uefi["verrou_libere"], "Cycle de vie de la copie OVMF")
        epoque = uefi["original"]
        controles = {}
        for mesure in uefi["controles"]:
            exiger(mesure["bases_verifiees"] and mesure["avant"] == epoque
                   and mesure["essai"] not in controles, "Continuité des mesures OVMF")
            controles[mesure["essai"]] = (epoque, mesure["apres"])
            epoque = mesure["apres"]
        resultats = []
        for profil in PROFILS:
            dossier = ZipPath(z, f"q35/{profil}/")
            d = json.loads((dossier / "controle.json").read_bytes())
            o = d["ovmf"]
            exiger(d["noyau"] == info["elf_sha256"] and o["avant"]["bases"] == uefi["bases"]
                   and (o["avant"]["fichier"], o["apres"]["fichier"])
                   == controles["preuve" + profil.replace("-", "")], "Provenance du démarrage")
            resultats.append(verifier(dossier))
        return resultats


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--depuis", type=Path, help="répertoire privé d'une campagne complète")
    args = cli.parse_args()
    for resultat in creer(args.depuis, args.archive) if args.depuis else relire(args.archive):
        print(json.dumps(resultat, sort_keys=True))
