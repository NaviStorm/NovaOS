# SPDX-License-Identifier: MIT
"""Relecture hors VM. Une archive passive ne peut jamais valider le réseau actif."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from qualifier import exiger
from verifier_attribution import verifier_passif
from verifier_ecam import relire as reseau

NOVA = Path(__file__).resolve().parents[2]
A = NOVA / "boot/preparation-a8"
FIXTURES = A / "rejeu_bar"
HISTORIQUE = NOVA / "docs/validation/v025-geometrie-ecam"
sys.path.insert(0, str(A))
from verifier_hhdm import verifier as hhdm
from verifier_lot_ethernet import relire as ecrans


def h(p):
    with p.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def sources():
    return {str(p.relative_to(NOVA)): h(p) for p in (
        FIXTURES / "msi.pci", FIXTURES / "dynabook.pci", HISTORIQUE / "ethernet.zip",
        A / "comparer_bar.py", A / "ressources_natives.rs", FIXTURES / "populations.rs",
        FIXTURES / "refus.rs", Path(__file__).with_name("modele_flux.rs"),
        Path(__file__).with_name("modele_flux.py"), Path(__file__).with_name("liaison_longue.py"))}


def inventaire():
    lignes = ["# Observations par fonction · Observations by function", "",
              "Mots de 32 bits disponibles depuis +00 dans le QR antérieur, sur les 16 premiers. "
              "Les titres mémoire EFI donnent l’indice de requête, la base et la longueur en hexadécimal. "
              "Un tiret indique une donnée absente de la collecte. Les ressources Windows restent séparées.",
              "", "Count of available 32-bit words from +00 in the earlier QR, out of the first 16. "
              "EFI memory records list the query index, base and length in hex. "
              "A dash means no record in the collection. Windows resources are kept separate.", ""]
    for nom, n in (("msi",16), ("dynabook",21)):
        lignes.extend(["## "+nom.upper(), "",
                       "| BDF | VID:DID | Classe + rév. / Class + rev. | QR | EFI | Windows MMIO / ports |",
                       "|---|---|---|---:|---|---|"])
        table = {}
        for ligne in (FIXTURES/(nom+".pci")).read_text().splitlines():
            k, bdf, *v = ligne.split()
            if k=="pci":
                exiger(bdf not in table, "BDF double")
                table[bdf] = [v[0][4:]+":"+v[0][:4], v[1], 0, [], 0, 0]
            elif k=="qr":
                table[bdf][2] = len(v)
            elif k=="efi":
                table[bdf][3].append(f"{v[0]}={v[1]}+{v[2]}")
            elif k.startswith("windows-"):
                table[bdf][4+int(k=="windows-Port")] += 1
        exiger(len(table)==n, "Population PCI")
        for bdf, (ident, classe, qr, efi, mem, io) in sorted(table.items()):
            titres = ", ".join(efi) or "–"
            lignes.append(f"| {bdf} | {ident} | {classe} | {qr} | {titres} | {mem} / {io} |")
        lignes.append("")
    return "\n".join(lignes)


def preparer(r, b, d):
    # Publier les résultats utiles. Aucun chemin local ou environnement de construction.
    rapport = dict(sources=sources(), differentiel=(r/"bar.log").read_text().splitlines(),
                   projections=(r/"projections.log").read_text().splitlines(),
                   oracles=(b/"oracles.log").read_text().splitlines(), hotes={})
    for arch in ("aarch64", "x86_64"):
        a = rapport["hotes"][arch] = {}
        for cle, p in (("services", b/"services"/(arch+".log")),
                       ("pilotes", b/"pilotes"/arch/"validation.txt"),
                       ("tcp", b/"tcp"/("tests-"+arch+".log"))):
            a[cle] = [s for s in p.read_text().splitlines() if s.startswith(("test ", "running "))]
        a["dmar"] = (b/"collectes"/arch/"resultat.txt").read_text().splitlines()
        a["modele"] = [json.loads(s) for s in (r/f"flux-{arch}.jsonl").read_text().splitlines()]
    with (d/"population.md").open("x") as f:
        f.write(inventaire())
    with (d/"hotes-bar.json").open("x") as f:
        json.dump(rapport, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def verifier_hotes(d):
    j = json.loads((d/"hotes-bar.json").read_bytes())
    exiger(j["sources"] == sources(), "Origine des deux projections, témoins et code de rejeu")
    exiger(j["projections"] == [f"{p}.pci {h(FIXTURES/(p+'.pci'))}" for p in ("msi","dynabook")],
           "Projection privée non concordante")
    v = j["differentiel"]
    exiger(len(v)==14 and v[0]=="274f685d355df05b049acda218f7fb688557c4cf" and v[7]=="candidat",
           "Comparaison parent/candidat")
    for i, (mot, cause) in enumerate((("+10=00000006","type memoire BAR reserve 11"),
                                      ("+24=00000004","BAR64 sans mot haut dans entete"),
                                      ("+18=00100002","BAR sous 1 Mio hors plage"))):
        for n, multi in enumerate(("false","true")):
            k = 1 + i + 3*n
            prefix = f"synthetique multi={multi} {mot} page_1="
            exiger(v[k]==prefix+"true type BAR ambigu" and
                   v[k+7]==prefix+multi+" "+(cause if n else "OK"), "Cas différentiel BAR")
    exiger(j["oracles"][-1]=="OK" and any(s.startswith("Ran ") for s in j["oracles"]), "Oracles")
    for arch in ("aarch64","x86_64"):
        a = j["hotes"][arch]
        for cle in ("services","pilotes","tcp"):
            bilans = [s for s in a[cle] if s.startswith("test result:")]
            exiger(len(bilans)==(5 if cle=="services" else 1) and
                   all(re.match(r"test result: ok\. [1-9]\d* passed; 0 failed;", s) for s in bilans),
                   f"Suite {cle} {arch}")
        exiger(any("production_double_privee_et_perte_de_preuve ... ok" in s for s in a["pilotes"])
               and any("ecoute_partagee_quota_expiration_reprise_et_revocation ... ok" in s
                       for s in a["tcp"]), "Producteurs et écoute")
        essais = a["modele"]
        exiger(len({e["graine"] for e in essais})==len(essais)==3, "Charges distinctes")
        for e in essais:
            exiger(e["tours"]==[96,240,72,64,128] and len(set(e["pertes_simulees"]))==4
                   and e["ms_ra_tcp_simulees"]>=120000 and e["doublons_en_transit"]>0,
                   "Flux en mémoire")
    exiger(j["hotes"]["aarch64"]["modele"]==j["hotes"]["x86_64"]["modele"], "Différence ISA")


def verifier(d, police, image=None, exiger_reseau=False):
    q = json.loads((d/"qualification.json").read_bytes())
    exiger(q["taille"]==4_005_560_320 and q["stage"]==q["reconstruction"]
           and q["copie_supprimee"], "Image, reconstruction ou retrait")
    if image is not None:
        exiger(image.is_file() and image.stat().st_size==q["taille"] and h(image)==q["image"],
               "Image privée")
    exiger((d/"population.md").read_text()==inventaire(), "Tableau de provenance PCI")
    verifier_hotes(d)
    verifier_passif(d)
    ecrans(d, police)
    hhdm(d, police)
    for nom, cas in q["cas"].items():
        if nom == "ancien_fragment":
            continue
        exiger("A8 ECAM natif 9 fonctions | ponts 0 MSI 2 MSI-X 3 | slots simples 6" in cas["serie"]
               and "A8 Retraits verifies RO/NX/UC 738 | retrait incertain 0" in cas["serie"]
               and "A8 Pilotes actifs 0 | DMA non attribue" in cas["serie"]
               and cas["serie"][-1]=="A8 VERDICT PASSIF OK | arret local | A8 ferme", nom)
    with ZipFile(d/"traces.zip") as z:
        exiger(b"48 selecteurs" in z.read("hotes/abi.log"), "ABI")
        for arch in ("arm64","x86_64"):
            journal = z.read(f"hotes/releve-{arch}.log").decode()
            for ligne in ("PCIEXBAR=c0000000 MCFG=0..88 DRHD=4 retraits=2362",
                          "fonctions=16 QR_complets=10 tailles_EFI=12 ressources_Windows_separees=30 exclusions=22 retraits=5951",
                          "fonctions=21 QR_complets=16 tailles_EFI=14 ressources_Windows_separees=25 exclusions=28 retraits=12643"):
                exiger(journal.count("simulation "+ligne)==1, "Population "+arch)
            exiger(journal.count("SPI=0 pointeurs_suivis=0")==2 and
                   re.findall(r"simulation DRHD ([0-9a-f]+) .* VER=10 CAP=1234 ECAP=a GSTS=0 FSTS=0",journal)
                   ==["fed91000","fed90000","fed91000","fed90000","fed84000","fed85000"],
                   "Ordre et lectures simulées")
    print("Passif, acteurs CPU et rejeux hôtes vérifiés")
    actif = d/"ethernet.zip"
    if q["campagne_ethernet"]=="non_executee":
        exiger(not actif.exists(), "Archive active ambiguë")
        exiger(not exiger_reseau, "Qualification Ethernet active du candidat manquante")
        print("Ethernet actif non exécuté sur ce candidat. Les 930 trames sont historiques.")
        return
    exiger(q["campagne_ethernet"]=="jointe" and actif.is_file(), "Statut actif incomplet")
    with ZipFile(actif) as z:
        for profil in ("suite","prolonge"):
            o = json.loads(z.read(profil+"/controle.json"))["ovmf"]
            exiger(o.get("confinement_ip") and o["liaison_locale"]=="AF_UNIX sous verrou NovaOS",
                   "Confinement supplémentaire du laboratoire")
    reseau(d)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dossier", type=Path)
    p.add_argument("police", type=Path)
    p.add_argument("--image", type=Path)
    p.add_argument("--exiger-reseau", action="store_true")
    p.add_argument("--rassembler", nargs=2, type=Path, metavar=("REJEU","BANC"))
    a = p.parse_args()
    if a.rassembler:
        preparer(*a.rassembler, a.dossier)
    verifier(a.dossier, a.police, a.image, a.exiger_reseau)
