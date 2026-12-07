"""Conserver et relire les preuves des deux domaines et du diagnostic passif."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from zipfile import Path as ZipPath, ZipFile

from archives import FICHIERS, empreinte, json_bytes, membre, trace_publique
from multidomaines import verifier as domaines
from qualifier import exiger, trames, verifier as refus

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "boot/preparation-a8"))
from pixels_regression import comparer

ORIGINAL = "8c09b326b45951f539619b4d0f33e5e8fdbafa1cca9b173468f9df7e4a7725e0"
IMAGE = "239b18206df16ce8d28be6ec25880f18054e60ada630a4356be977b9c23d3ff9"
CAS = {
    "valide1": ("multi-msi", 1), "valide2": ("multi-msix", 2),
    "valide4": ("x2multi-msi", 4), "valide6": ("multi-msi", 6),
    "valide8": ("x2multi-msix", 8), "validesmt": ("x2multi-msix", 4),
    "valideconcurrent": ("multi-contention", 8), "validefaute": ("multi-faute", 4),
    "valideperdu": ("multi-piloteperdu", 2),
    "refusxhci": ("xhci", 1), "refusnvme": ("nvme", 1), "refussata": ("sata", 1),
}
PASSIFS = {"mono": 1, "discontinu": 6, "nouveau-irq0": 8, "efi-inactif": 1}
PASSIF_FICHIERS = ("resultat.json", "controle.json", "ecran.ppm", "intel.pcap", "inconnu.pcap")
AVIS_SMT = (b"qemu-system-x86_64: warning: This family of AMD CPU doesn't support hyperthreading(2). "
            b"Please configure -smp options properly or try enabling topoext feature.\n")
LOGS = {"historique.txt": "relecture.txt"}
for arch in ("aarch64", "x86_64"):
    LOGS.update({
        f"{arch}/resolveur.txt": f"tests-{arch}.txt",
        f"{arch}/pci.txt": f"rejeu-final/{arch}/resultat.txt",
        f"{arch}/courtier.txt": f"courtier-final/{arch}.txt",
        f"{arch}/pilotes.txt": f"pilotes-final/{arch}/validation.txt",
        f"{arch}/remise.txt": f"annexe-{arch}.log",
        f"{arch}/registres.txt": f"registres-{arch}.log",
    })


def provenance(racine):
    reference = (racine / "valide1/stage/NOVAOS.ELF").read_bytes()
    for cas in CAS:
        exiger((racine / cas / "stage/NOVAOS.ELF").read_bytes() == reference,
               "Noyaux de laboratoire différents")
    acteur, = {p.read_bytes() for p in (racine / "cargo").glob(
        "x86_64-unknown-none/release/build/novaos-*/out/82574-natif.elf") if p.read_bytes() in reference}
    passif = {}
    for nom in ("BOOTX64.EFI", "NOVAOS.ELF", "limine.conf", "TIERS.TXT"):
        data = (racine / "final/stage" / nom).read_bytes()
        exiger(data == (racine / "reproduction/stage" / nom).read_bytes(), "Reconstruction passive")
        passif[nom] = dict(octets=len(data), sha256=empreinte(data))
    return dict(base="5a4de24dd634a7e47a978326b56dcf638f96635f",
                noyau=empreinte(reference), octets=len(reference), acteur=empreinte(acteur),
                octets_acteur=len(acteur), feature="vtd-natif-q35", elements_passifs=passif,
                image_passive=IMAGE, octets_image=4005560320,
                noyau_arm=empreinte((racine / "cargo-arm/aarch64-unknown-none-softfloat/release/novaos").read_bytes()),
                rustc=subprocess.check_output(["rustup", "run", "stable", "rustc", "--version"], text=True).strip(),
                qemu=subprocess.check_output(["qemu-system-x86_64", "--version"], text=True).splitlines()[0])


def creer(racine, destination):
    sources = {"controle-ovmf.json": racine / "retrait.json"}
    sources.update({"hotes/" + n: racine / rel for n, rel in LOGS.items()})
    for cas in CAS:
        for fichier in FICHIERS:
            sources[f"q35/{cas}/{fichier}"] = racine / cas / fichier
    for cas in PASSIFS:
        run = racine / "inactif" / f"passif-{cas}-b"
        for fichier in PASSIF_FICHIERS:
            source = run.with_name(run.name + "-controle.json") if fichier == "controle.json" else run / fichier
            sources[f"passif/{cas}/{fichier}"] = source
    data = {"construction.json": json_bytes(provenance(racine))}
    for nom, source in sources.items():
        raw = source.read_bytes()
        if nom == "q35/validesmt/qemu.log" and AVIS_SMT in raw.splitlines(keepends=True):
            data[nom] = b"".join(l if l == AVIS_SMT else trace_publique(l)
                                 for l in raw.splitlines(keepends=True))
        else:
            data[nom] = trace_publique(raw) if nom.endswith("qemu.log") else raw
    with ZipFile(destination, "x") as z:
        for nom, brut in sorted(data.items()):
            membre(z, nom, brut)


def chaine(d):
    exiger(d["original"] == ORIGINAL and d["copie_supprimee"] and d["verrou_libere"], "Cycle OVMF")
    exiger(set(d["bases"]) == {"PK", "KEK", "db", "dbx", "SecureBootEnable", "CustomMode"}, "Bases OVMF")
    precedent = ORIGINAL
    ouvertures = {}
    for c in d["controles"]:
        exiger(c["bases_verifiees"] and c["avant"] == precedent and c["essai"] not in ouvertures
               and all({"certdb":"04000000", "VendorKeysNv":"01"}.get(k) == v
                       for k, v in c["initialisations"].items()), "Chaîne du magasin")
        precedent = c["apres"]
        ouvertures[c["essai"]] = c["avant"], c["apres"]
    return ouvertures


def verifier_banque(nom, o, recu, ouvertures):
    for k in ("avant", "apres"):
        exiger(o[k]["bases"] == recu["bases"] and all(
            {"certdb":"04000000", "VendorKeysNv":"01"}.get(n) == v for n, v in o[k]["exceptions"].items()),
            "Confiance modifiée durant la VM")
    exiger(tuple(o[k]["fichier"] for k in ("avant","apres")) == ouvertures[nom], "Provenance du magasin")


def verifier_passif(run, cas, police, *, image=IMAGE, vcpu=None, lignes_qmp_alignees=False):
    r = json.loads((run / "resultat.json").read_bytes())
    exiger(r["image"] == image and r["cas"] == cas and
           any("VERDICT PASSIF OK" in s for s in r["journal"]), "Candidat passif")
    ecran = (run / "ecran.ppm").read_bytes()
    pixels = comparer(ecran, r["journal"], police, lignes_qmp_alignees=lignes_qmp_alignees)
    exiger(not pixels["divergents"] and all(not trames((run / f).read_bytes())
           for f in ("intel.pcap", "inconnu.pcap")), "Écran ou réseau passif")
    if cas == "efi-inactif":
        exiger(r["halt"] and r["gestionnaire"]["cpl"] == r["pilote"]["cpl"] == 3 and
               r["surveillance_set_variable"]["appels"] == 0 and r["pci_inchange"], "Trajet EFI")
        exiger(all(r["sata"][k] == r["sata"]["efi"] for k in
                   ("exit_boot_services", "noyau", "pilote", "arret")), "E/S SATA après entrée EFI")
        deux = ["pci_cfg_write qemu-xhci 00:02.0 @0x4 <- 0x7"] * 2
        traces = r["traces_cumulatives"]
        exiger(traces["efi"] == traces["appel_ebs"] == [] and
               traces["retour_ebs"] == traces["noyau"] == traces["arret"] == deux, "Transition PCI")
    else:
        n = PASSIFS[cas] if vcpu is None else vcpu
        exiger(empreinte(ecran) == r["ppm"] and r["cpu_hlt"] == [True] * n and
               len(set(r["apic"])) == n and r["cpl"] == 3 and
               r["sata_arret"] == r["sata_entree_tache"], "Terminal passif")
        mesures = r["confinement"]["observations_pcie"]
        exiger(len(mesures) == 4 and mesures == [s for s in r["journal"] if s.startswith("A8 Heritage ")],
               "Concordance PCI")
        if cas == "discontinu":
            exiger(r["apic"] == [0,1,2,4,5,6], "APIC non contigus")
        if cas == "nouveau-irq0":
            exiger(r["imr_au_gestionnaire"] & 1 and r["cpu_demande_x2apic"], "IRQ0 masquée")
    return dict(cas=cas, **pixels)


def relire(archive, police):
    attendus = {"controle-ovmf.json", "construction.json"} | {"hotes/" + n for n in LOGS}
    attendus.update(f"q35/{c}/{f}" for c in CAS for f in FICHIERS)
    attendus.update(f"passif/{c}/{f}" for c in PASSIFS for f in PASSIF_FICHIERS)
    with ZipFile(archive) as z:
        exiger(sorted(z.namelist()) == sorted(attendus) and z.testzip() is None, "Inventaire ou CRC")
        recu = json.loads(z.read("controle-ovmf.json"))
        ouvertures = chaine(recu)
        info = json.loads(z.read("construction.json"))
        exiger(info["image_passive"] == IMAGE, "Provenance de l'image passive")
        bilan = []
        for cas, (mode, n) in CAS.items():
            run = ZipPath(z, f"q35/{cas}/")
            d = json.loads((run / "controle.json").read_bytes())
            o = d["ovmf"]
            verifier_banque(cas, o, recu, ouvertures)
            exiger(d["profil"] == mode and d["noyau"] == info["noyau"], "Profil de qualification")
            if cas.startswith("refus"):
                bilan.append(dict(cas=cas, **refus(run)))
                continue
            domaines(run)
            exiger(o["cpu"] == n and len(set(map(tuple, o["topologie"]))) == n, "Topologie CPU")
            if cas == "validesmt":
                exiger(o["topologie"] == [[0,0,0],[0,0,1],[0,1,0],[0,1,1]], "Topologie SMT")
            if cas == "valide6":
                exiger(o["apics"] == [0,1,2,4,5,6], "APIC non contigus")
            exiger(o["sha256_donnees"] == "aa954821e15cc4b0164ce7e05fb0976151bd59b6a4bfd94fe3b7ab8718f53670",
                   "Intégrité du volume voisin")
            lectures = o["compteurs_fin"]["donnees"]["rd_operations"] - o["compteurs_entree"]["donnees"]["rd_operations"]
            bilan.append(dict(cas=cas, vcpu=n, lectures=lectures, trames=len(o["pair"]),
                              wait=o["jalons"][-1]["tables"]["wait"], restitutions=len(o.get("reemplois", []))))
        for cas in PASSIFS:
            run = ZipPath(z, f"passif/{cas}/")
            ctrl = json.loads((run / "controle.json").read_bytes())
            exiger("liberation" in ctrl["verrou"] and recu["archive_originale"] in ctrl["originaux"],
                   "Provenance du profil passif")
            verifier_banque(f"passif-{cas}-b", ctrl["banque"], recu, ouvertures)
            bilan.append(verifier_passif(run, cas, police))
        return bilan


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("police", type=Path)
    cli.add_argument("--depuis", type=Path)
    a = cli.parse_args()
    if a.depuis:
        creer(a.depuis, a.archive)
    for resultat in relire(a.archive, a.police):
        print(json.dumps(resultat, ensure_ascii=False))
