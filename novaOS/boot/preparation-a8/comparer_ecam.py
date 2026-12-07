# SPDX-License-Identifier: MIT
"""Contre-épreuve CPU. Compiler les deux lecteurs sur la même fixture réduite.
Aucun checkout, aucune écriture dans les sources, aucun accès matériel.
"""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = "35f5155e67b4aaf8cafcc6b280d8259fbd6787c6"
A = Path(__file__).resolve().parent
OS = A.parents[2]


def comparer(parent):
    parent = parent.resolve(strict=True)
    if not parent.is_relative_to((OS.parent/"OS-build").resolve(strict=True)):
        raise ValueError("Utiliser OS-build")
    # Figer le stimulus commun avant les extensions du banc PCI/PI.
    # Seul le harnais de mémoire doit suivre les types du lecteur candidat.
    ref = "5ad1f524c83a9cfaa519e1286aae7fc4f0242b2e"
    path = A/"parcours_natif_tests.rs"
    source = subprocess.check_output(
        ["git","show",ref+":"+str(path.relative_to(OS))],cwd=OS,text=True)
    # Deux bornes sur le même System Agent. Conserver tous les autres mots,
    # y compris l'enveloppe PI, la route racine et les quatre VT BAR simulés.
    source = source.replace("for tiger in [false, true] {",
        "for dernier in [255u8,88] { let tiger=true;")
    source = source.replace("last_bus: if tiger {88} else {255}", "last_bus: dernier")
    debut = source.index("            let h=test.pont(&fs).unwrap();")
    fin = source.index("            let conflit=[ecam+longueur-4096", debut)
    source = (source[:debut] + '''
            match test.pont(&fs) {
                Err(e)=>{
                    assert_eq!(avant,test.traces.retraits.get());
                    println!("dernier={dernier} refus={e} retraits=0");
                    continue;
                }
                Ok(_)=>println!("dernier={dernier} pont admis"),
            }
''' + source[debut:fin] + "        }\n    }\n}\n")
    marker = "fn fonction(devfn:"
    stimulus = source[source.index(marker):]
    print("Stimulus commun SHA-256", hashlib.sha256(stimulus.encode()).hexdigest())
    noms = ["apertures", "decodeurs", "ecam_passif", "photo_decodeurs", "rapport", "ressources_natives"]
    for ancien in (True,False):
        print(BASE if ancien else "candidat")
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            root = Path(temp)
            fichiers = [A/(n+".rs") for n in noms]
            fichiers.extend(OS/"novaOS/kernel/src"/n for n in
                            ("memory/mmio_passif.rs", "hardware/physical_dma/lecture.rs"))
            if not ancien:
                fichiers.extend([A/"arbre_pci.rs", A.parent/"diagnostic-5u/acs_intel.rs"])
                fichiers.append(A / "garde_tas.rs")
                fichiers.append(OS/"novaOS/kernel/src/memory/temps_passif.rs")
                # Le témoin courant compile le même lecteur borné que le Live.
                # L'ancien conserve exclusivement ses sources et son stimulus.
                fichiers.append(OS/"novaOS/kernel/src/memory/mac_passif.rs")
                fichiers.extend(OS/"novaOS/kernel/src/memory"/nom for nom in
                                ("delegation_mac.rs", "sortie_boot.rs", "pmr_passives.rs"))
                fichiers.extend(OS/"novaOS/user/ethernet-pci"/n for n in
                                ("lecture_bornee.rs","selection.rs","identifiants.rs"))
                fichiers.extend([A/"geometrie_ecam.rs",A/"lecture_cpu.rs",A/"sriov_passif.rs",A/"constructeur.rs",A/"bar_passif.rs",A/"canaux.rs",A/"extensions.rs"])
            for p in fichiers:
                rel = p.relative_to(OS)
                dest = root/rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(subprocess.check_output(["git","show",BASE+":"+str(rel)],cwd=OS)
                                 if ancien else p.read_bytes())
            test = root/A.relative_to(OS)/"temoin.rs"
            code = source
            if not ancien:
                current = path.read_text()
                scaffold = current[:current.index(marker)].replace("mod annexe_optique;", "")
                code = scaffold + stimulus
            test.write_text(code)
            subprocess.run(["rustup","run","stable","rustc","--edition","2024","-Awarnings",
                            "--test",test,"-o",root/"temoin"],check=True)
            out = subprocess.check_output([root/"temoin","--nocapture"],text=True)
            lignes = [x for x in out.splitlines() if x.startswith(("dernier=","simulation "))]
            print(*lignes,sep="\n")
            attendu = ["dernier=255 pont admis","dernier=88 "+(
                "refus=MCFG ne couvre pas PCIEXBAR retraits=0" if ancien else "pont admis")]
            if [x for x in lignes if x.startswith("dernier=")]!=attendu:
                raise ValueError("Contre-épreuve ECAM non reproduite")


if __name__ == "__main__":
    comparer(Path(sys.argv[1]))
