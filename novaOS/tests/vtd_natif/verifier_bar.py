# SPDX-License-Identifier: MIT
"""Relecture hors VM. Une archive passive ne peut jamais valider le réseau actif."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from qualifier import exiger, trames
from liaison_pci import LOCAL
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


def ventilation(brut):
    # Profil fixe du pair, sans extension IPv6. Distinguer une mise à
    # jour de fenêtre au même couple séquence/ACK d'un acquittement neuf.
    precedent = {}
    compte = {}
    for f in trames(brut):
        if f[6:12] != LOCAL:
            classe = "rx"
        elif f[12:14] != b"\x86\xdd" or f[20] != 6:
            classe = "tx_hors_tcp6"
        else:
            t = f[54:]
            exiger(len(t)>=20, "En-tête comparatif tronqué")
            n = int.from_bytes(f[18:20], "big") - 4*(t[12] >> 4)
            exiger(n>=0 and 20<=4*(t[12]>>4)<=len(t) and len(t)>=n+4*(t[12]>>4), 'Segment comparatif tronqué')
            cle = f[22:54]+t[:4]
            couple, fenetre = t[4:12], int.from_bytes(t[14:16],"big")
            ancien = precedent.get(cle)
            precedent[cle] = (couple, fenetre)
            if n:
                classe = "tx_tcp6_donnees"
            elif t[13] != 16:
                classe = "tx_tcp6_controle"
            elif ancien and ancien[0] == couple and fenetre > ancien[1]:
                classe = "tx_tcp6_fenetre"
            else:
                classe = "tx_tcp6_ack"
        compte[classe] = compte.get(classe,0)+1
    return compte

def sources():
    return {str(p.relative_to(NOVA)): h(p) for p in (
        FIXTURES / "msi.pci", FIXTURES / "dynabook.pci", HISTORIQUE / "ethernet.zip",
        NOVA / "boot/novalogs/usb/qualifier_photo.py", A / "pixels_regression.py",
        A / "chargeur.sh", A / "sortie_boot.patch", A / "protection_sortie.h",
        A / "test_protection_sortie.c", NOVA / "kernel/src/boot.rs",
        NOVA / "kernel/src/memory/sortie_boot.rs", NOVA / "kernel/src/memory/pmr_passives.rs",
        *(NOVA / n for n in ("kernel/src/memory/delegation_mac.rs","boot/diagnostic-5u/remise_plateforme.rs",
            "kernel/src/hardware/physical_dma/natif.rs","kernel/src/memory/mac_passif.rs","kernel/src/memory/mod.rs",
            "kernel/src/hardware/physical_dma/port_oem.rs","kernel/src/hardware/physical_dma.rs",
            "user/ethernet-pci/lecture_bornee.rs","user/ethernet-pci/selection.rs",
            "user/ethernet-pci/identifiants.rs")),
        A / "perimetre.rs", A / "confinement_tests.rs", A / "registres_tests.rs",
        A / "test_pixels_regression.py",
        A / "garde_tas.rs", A / "suivi_inventaire_tests.rs",
        FIXTURES / "fixture_r05.rs", FIXTURES / "sonde_r05.rs", FIXTURES / "instrumenter_r05.py",
        NOVA / "boot/novalogs/usb/r05_q35.py",
        *(NOVA / "kernel/src" / n for n in ("live_smp.rs", "suivi_inventaire.rs", "live_video.rs",
                                            "smp.rs", "main.rs", "arch/x86_64/interrupts.rs")),
        NOVA / "kernel/src/hardware/physical_dma/lecture.rs",
        *(NOVA / "kernel/src/memory" / n for n in ("temps_passif.rs","tables.rs")),
        *(NOVA / "kernel/src/console" / n for n in ("rapport.rs","optique.rs")),
        A / "collecte_pi.rs", A / "apertures.rs", A / "ressources_mmio.h",
        A / "test_ressources_efi.c", A / "verifier_photos_pi.py",
        A / "projeter_groupe.py", FIXTURES / "fa8940c9.pci",
        A / "comparer_dpc.py", FIXTURES / "confinement_dpc.rs", FIXTURES / "fab25cc7.txt",
        A / "annexe_optique.rs", A / "annexe_optique_tests.rs", A / "observations_pcie.h",
        A / "test_observations_pcie.c", A / "qualifier-pci-gcd.sh", A / "regression.py",
        NOVA / "boot/collecte-pci/relire.py", NOVA / "boot/collecte-pci/test_retour.py",
        A / "comparer_bar.py", A / "ressources_natives.rs", FIXTURES / "populations.rs",
        NOVA / "kernel/src/hardware/physical_dma/port_82574.rs",
        *(Path(__file__).with_name(n) for n in ("banc.py", "observateur.py", "lot_ethernet.py",
          "archives.py", "drainage_msix.py", "test_drainage_msix.py")),
        Path(__file__).with_name("profils_reels.rs"),
        A/"dependances_pci.py", A/"arbre_pci.rs",
        *(NOVA/"boot/diagnostic-5u"/n for n in ("lib.rs","acs_intel.rs","ponts.rs","reprise_native.rs")),
        *(NOVA/"kernel/src/hardware/physical_dma"/n for n in ("suivi_irq.rs","banc_q35.rs")),
        NOVA/"user/ethernet-pci/offre.rs", NOVA/"tests/ethernet_pci/premier_echange.py",
        NOVA/"tests/ethernet_pci/test_premier_echange.py",
        Path(__file__).resolve(), A / "comparer_vc.py", A / "canaux.rs", A / "extensions.rs",
        NOVA / "boot/collecte-pci/verifier_lecture_cpu.py",
        A / "lecture_cpu.rs", FIXTURES / "lecture_cpu.rs", FIXTURES / "peg.pci",
        A / "parcours_natif_tests.rs", FIXTURES / "canaux.rs", FIXTURES / "bbc3949a.txt",
        A / "garde_tas.rs", A / "suivi_inventaire_tests.rs",
        FIXTURES / "fixture_r05.rs", FIXTURES / "sonde_r05.rs", FIXTURES / "instrumenter_r05.py",
        NOVA / "boot/novalogs/usb/r05_q35.py",
        NOVA / "kernel/src/live_smp.rs", NOVA / "kernel/src/suivi_inventaire.rs",
        FIXTURES / "capacites.tsv", A / "comparer_ecam.py",
        A / "comparer_inactif.py", A / "bar_passif.rs", FIXTURES / "inactives.rs",
        A / "pixels_regression.py", A / "verifier_hhdm.py", NOVA / "tests/input_6d/trame.py",
        NOVA / "kernel/src/hardware/framebuffer/spleen-8x16.bin",
        A / "comparer_vsec.py", A / "constructeur.rs", FIXTURES / "constructeurs.rs",
        NOVA / "kernel/src/hardware/framebuffer/fine.py",
        NOVA / "kernel/src/hardware/framebuffer/spleen-9x18.bin",
        A / "comparer_sriov.py", A / "sriov_passif.rs", FIXTURES / "virtualisation.rs", A / "origines_tests.rs",
        NOVA / "kernel/src/memory/mmio_passif.rs", NOVA / "kernel/src/admission_a8.rs",
        NOVA / "kernel/src/hardware/framebuffer/font.rs",
        NOVA / "kernel/src/hardware/framebuffer/compacte.py",
        NOVA / "kernel/src/hardware/framebuffer/spleen-10x20.bin",
        NOVA / "tests/console_rapport/tests.rs", NOVA / "user/ethernet-pci/producteur.rs",
        *(NOVA / n for n in ("boot/diagnostic-5u/garde.rs", "boot/diagnostic-5u/tests_groupes.rs",
          "kernel/src/hardware/physical_dma/natif.rs", "user/ethernet-pci/prise.rs",
          "user/ethernet-pci/mediateur.rs", "user/ethernet-pci/port.rs",
          "user/ethernet-pci/variante.rs", "tests/ethernet_pci/test_prise.rs")),
        NOVA / "tests/ethernet_pci/validation.rs", NOVA / "tests/ethernet_pci/courtier_invite.rs",
        FIXTURES / "refus.rs", Path(__file__).with_name("modele_flux.rs"),
        Path(__file__).with_name("modele_flux.py"), Path(__file__).with_name("liaison_longue.py"))}


def inventaire(vc=True, dpc=False):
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
    if vc:
        lignes.extend(["## Complément physique / Physical supplement · bbc3949a", "",
            "Seuls ces champs proviennent des quatre derniers démarrages. "
            "Les corps VC et leurs successeurs restent simulés dans le rejeu.", "",
            "Only these fields come from the latest four boots. "
            "VC bodies and their successors are simulated during replay.", "",
            "```text", (FIXTURES/"bbc3949a.txt").read_text().rstrip(), "```", ""])
    if dpc:
        lignes = [s.replace("des quatre derniers démarrages","de la campagne bbc3949a")
                    .replace("the latest four boots","the bbc3949a campaign") for s in lignes]
        lignes.extend(["## Observations MOA / Owner observations · fab25cc7", "",
            "Les identités antérieures sont recoupées par fonction. Les retraits comptent des mappings temporaires, sans droit DMA.",
            "Earlier identities are matched by function. Removal counts refer to temporary mappings and confer no DMA permission.", "",
            "```text", (FIXTURES/"fab25cc7.txt").read_text().rstrip(), "```", ""])
    return "\n".join(lignes)


def catalogue():
    """Même source pour les masques du test Rust et la table lisible."""
    lignes = ["# Identifiants étendus PCIe · PCIe extended IDs", "",
              "[Lecture et limites / Key and scope](catalogue.md) · "
              "[TSV](../../../boot/preparation-a8/rejeu_bar/capacites.tsv) · "
              "[Sources](references.md)", "",
              "| ID | Nom / Name | Fam. | Doc. | Analyse / Parser | Décision / Policy | FR | EN |",
              "|---|---|---|---|---|---|---|---|"]
    for i, s in enumerate((FIXTURES/"capacites.tsv").read_text().splitlines()[1:]):
        c = s.split("\t")
        exiger(len(c)==8 and c[0]==f"{i:04x}" and set(c[2])<=set("ITPSDQRO")
               and c[5] in ("H","B","V","X","F") and "|" not in s, "Ligne PCIe")
        connus = set(range(16)) if c[3]=="0..15" else (
            set() if c[3] in ("?","n/a") else {int(x) for x in c[3].split(",")})
        analyses = set() if c[4]=="-" else {int(x) for x in c[4].split(",")}
        exiger(analyses<=connus and all(0<=x<16 for x in connus)
               and (analyses or c[5]=="F"), "Version sans justification")
        lignes.append("| "+" | ".join(c)+" |")
    return "\n".join(lignes)+"\n"


def preparer(r, b, d):
    # Publier les résultats utiles. Aucun chemin local ou environnement de construction.
    rapport = dict(sources=sources(), dpc=(r/"dpc.log").read_text().splitlines(), vc=(r/"vc.log").read_text().splitlines(),
                   inactif=(r/"inactif.log").read_text().splitlines(), vsec=(r/"vsec.log").read_text().splitlines(), sriov=(r/"sriov.log").read_text().splitlines(), differentiel=(r/"bar.log").read_text().splitlines(),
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
    with (d/"capacites.md").open("x") as f:
        f.write(catalogue())
    with (d/"population.md").open("x") as f:
        f.write(inventaire(dpc=True))
    with (d/"hotes-bar.json").open("x") as f:
        json.dump(rapport, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def verifier_dpc(j, historique):
    refus="DPC | journal RP non borne"
    inconnu="VSEC 000b | profil constructeur inconnu"
    veto="VSEC NVIDIA | effets et ressources GM107 non prouves"
    mesures=[
        ("7d7e9ea8f082063edc24b8f81582d37e91229f7a", (0,"local"), (0,"local"), inconnu,
         "capacite ou version PCIe non attribuee"),
        ("61d670d58c987299f46c60a3a77d2fa420d4f82d", (1,refus), (1,refus), inconnu, "local"),
    ]
    if not historique:
        mesures.append(("d1ec5e0ba0f03c8a79565561649b57f4fe660de6", (4,"local"), (2,refus), veto, "local"))
    mesures.append(("candidat", (4,"local"), (4,"local"), veto, "local"))
    serie=[]
    for ref,(a,ra),(b,rb),gpu,vc in mesures:
        serie.extend([ref,f"simulation 9a23 lectures_a04={a} {ra}"])
        if not historique:
            serie.append(f"simulation 9a25 lectures_a04={b} {rb}")
        serie.extend(["simulation 139b lectures_a04=0 "+gpu,"simulation VC lectures_a04=0 "+vc])
    exiger(j["dpc"]==["aarch64",*serie,"x86_64",*serie],"Différentiel DPC/VSEC/VC")


def verifier_collecte(z,q,historique):
    import importlib.util
    spec=importlib.util.spec_from_file_location("optique",NOVA/"boot/collecte-pci/relire.py")
    codec=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(codec)
    for arch in ("arm64","x86_64"):
        lire=lambda nom:z.read(f"hotes/{nom}-{arch}.log").decode()
        for nom in ("releves_et_portee","tailles_et_support_flit","chaine_complete_et_interdictions","nvidia_et_instabilite"):
            exiger("test confinement_dpc::"+nom+" ... ok" in lire("parcours_natif"),nom)
        if not historique:
            exiger("test confinement_dpc::famille_intel_et_second_port ... ok" in lire("parcours_natif"),
                   "Famille DPC")
            # L'ancien rejeu lisait le demi-mot standard. Conserver sa trace
            # uniquement sur les deux images figées, sans en déduire ACS actif.
            avant_acs=q["image"] in (
                "3415574ccd79241d2a7ff5a11f96271a7817b6ceee2600d14bf7eec2d72df58b",
                "4f137611c538f00e427e73c88cae11fe36476df90d67fe7eb37d32cd306e4676")
            fin=("36 locales | veto GM107 | aucune lecture hors releve" if avant_acs else
                 "34 locales | veto GM107 | 2 CTL ACS absents refuses")
            exiger("37 fonctions | 678 mots disponibles | "+fin in lire("releve"),
                   "Projection des deux collectes")
        for s in ("deux refus sur 21","pont refuse ferme sa descendance","MSI 16 dont ALX apres NVIDIA",
                  "titre perdu coupe la collecte","4 DRHD simulees","aucune page DRHD ou miroir BAR0"):
            exiger(s in lire("releve"),s)
        exiger("2 passed; 0 failed" in lire("annexe_optique") and lire("optique").rstrip().endswith("OK")
               and "skipped" not in lire("optique") and "OK" in lire("lectures"),"Contrôles optiques et EFI")
    if not historique:
        exiger("qr_brut" in q["cas"],"Entrée sans compression absente")
    for nom,cas in q["cas"].items():
        if nom=="ancien_fragment":
            continue
        qr=nom.startswith("qr")
        mode="QR | EFI et observations natives" if qr else "STANDARD | diagnostic passif"
        exiger("A8 Mode "+mode+" | lot "+("DPC-VSEC" if historique else "COLLECTE") in cas["serie"],"Mode du menu")
        if not qr:
            continue
        pages=z.read(f"pages-{nom}.txt").decode().splitlines()
        brut=codec.assembler(pages)
        if not historique:
            taille=65536 if nom=="qr_brut" else 196608
            exiger(f"NVPILE {taille} temoin intact" in cas["serie"],"Témoin de pile optique")
            cle=codec.page(pages[0])[0]
            exiger(cle[0]==2 and cle[3]==int(nom!="qr_brut") and len(pages)==cle[2],
                   "Mode ou couverture NVP2")
            exiger([s for s in cas["serie"] if s.startswith("NVQR ")]==
                   [f"NVQR {i+1}/{len(pages)}" for i in range(len(pages))],"Inventaire de planche")
        doc=codec.decoder(brut)
        ancien=historique or q["image"]=="3415574ccd79241d2a7ff5a11f96271a7817b6ceee2600d14bf7eec2d72df58b"
        exiger(doc["schema"]=="NovaOS/PCI/1+natif"+("1" if ancien else "2") and
               not doc["budget_epuise"],"Annexe QR")
        if not ancien:
            cartes,=[x for x in doc["enregistrements"] if x["type"]=="cartes_natives"]
            origine,=[x for x in doc["enregistrements"] if x["type"]=="origine_usb"]
            drhd,=cartes["groupes"]
            exiger(drhd["cible"]=="DRHD" and len(drhd["fonctions_declarees"])==9 and
                   not origine["ecriture_physique_autorisee"] and origine["obstacle"],"Preuve PI/USB")
            for arch in ("arm64","x86_64"):
                exiger("IMG_5689 MCH image seule refusee avant mapping" in
                       z.read(f"hotes/releve-{arch}.log").decode(),"Rejeu de la réservation MCH")
        rows=doc["enregistrements"]
        b,=[r for r in rows if r["type"]=="bilan_natif"]
        exiger((b["fonctions"],b["unites"],b["retraits"],b["retrait_incertain"],b["veto"],b["arret"])
               ==(9,1,738,False,"",""),"Bilan du relevé Q35")
        efi=codec.decoder(codec.prefixe_efi(brut,b))
        table={f["bdf"]:f["registres"] for f in efi["topologie"]}
        exiger(len(table)==9 and efi["sha256"]==doc["sha256_efi"],"Préfixe EFI")
        for r in rows:
            if r["type"]!="fonction_native":
                continue
            f=table.pop(r["bdf"])
            mots={m["offset"]:int(m["brut"],16) for m in r["mots"]}
            exiger(r["resultat"]=="observation_locale" and mots[0]==f["00"]==int(r["ident_efi"],16)
                   and mots[8]==f["08"]==int(r["classe_efi"],16),"Identité croisée EFI/ECAM")
        u,=[r for r in rows if r["type"]=="unite_native"]
        exiger(not table and u["segment"]==0 and int(u["base"],16)==0xfed90000 and
               u["refus"]=="decodeur VT-d independant absent","Refus Q35 transmis")
        print(nom,len(brut),"octets, EFI",efi["sha256"],"ECAM 9/9, DRHD refusée")


def verifier_vc(j):
    inconnu = "capacite ou version PCIe non attribuee"
    lignes = []
    for ancien in (True, False):
        lignes.append("7d7e9ea8f082063edc24b8f81582d37e91229f7a" if ancien else "candidat")
        for ident in ("19018086 +100=14010002", "00011e0f +150=26010002"):
            for cas, attendu in (("borne", "inventaire CPU seul"),
                                 ("illisible", "VC | mot de structure illisible"),
                                 ("suite_inconnue", inconnu),
                                 ("collision", "cycle ou chevauchement PCIe")):
                lignes.append(f"simulation {ident} {cas} {inconnu if ancien else attendu}")
    exiger(j["vc"] == lignes, "Différentiel VC incomplet ou refus incorrect")
    for a in j["hotes"].values():
        exiger("test remise_et_retrait_lies_au_bail ... ok" in a["pilotes"], "Cycle du bail privé")


def verifier_hotes(d, ancien, compacte, fine, inactives, vc_historique, historique):
    j = json.loads((d/"hotes-bar.json").read_bytes())
    if ancien:
        # Le manifeste antérieur lie les sources du commit 34797393.
        exiger(h(d/"hotes-bar.json")=="0175c071c22af496b40f91a3827ae855f7e2e8ff42c37a63e698eb0645a3cfdd",
               "Manifeste historique BAR")
    else:
        if compacte:
            exiger(h(d/"hotes-bar.json")=="209a49cc02570a53c56a0ca8542693a36192bec1dfac6cbde016767fd825917a",
                   "Manifeste de la génération SR-IOV")
        else:
            if fine:
                exiger(h(d/"hotes-bar.json")=="264363f7dc984a9a6475d659a715a9d1ff1a012e7e6506af068874b3e5223aef",
                       "Manifeste de la génération VSEC")
            else:
                if inactives:
                    exiger(h(d/"hotes-bar.json")=="4a89cdac2b283f269234fb0d40e2f24c3c28b0e4956cac011282afa9f37a1110",
                           "Manifeste de la génération BAR inactifs")
                else:
                    if vc_historique:
                        exiger(h(d/"hotes-bar.json")=="7c50d409f492468f1de042b097c50caf14443f7d3cf6fba5f710c01be50efa29",
                               "Manifeste de la génération VC")
                    else:
                        if historique:
                            exiger(h(d/"hotes-bar.json")=="f95f8563b59a0f6e826910933a21bd778483ac4dc37d1f5875124745294d8f1b",
                                   "Manifeste de la génération DPC")
                        elif json.loads((d/"qualification.json").read_bytes())["image"]=="3415574ccd79241d2a7ff5a11f96271a7817b6ceee2600d14bf7eec2d72df58b":
                            exiger(h(d/"hotes-bar.json")=="a845fa76a3ed3b07dab4ab0b7d397c4e66bab597ff6784f09d37d23707c15016",
                                   "Manifeste de la collecte groupée")
                        elif json.loads((d/"qualification.json").read_bytes())["image"]=="4f137611c538f00e427e73c88cae11fe36476df90d67fe7eb37d32cd306e4676":
                            exiger(h(d/"hotes-bar.json")=="eaa2ca6be2d2c5f22bcbbec3a22ed4de24acbfc65a2de10e39c2849ba3d3e4cf",
                                   "Manifeste de l’attribution PI")
                        elif json.loads((d/"qualification.json").read_bytes())["image"]=="99d5bb00ac1f64477361832bb35184ab43d71b2a44c2608300f2918a3f339549":
                            exiger(h(d/"hotes-bar.json")=="05d68ba0a21a4f5d43eabe078e3c5aa4392fa45c9a5bef963d0964b913b0e2de",
                                   "Manifeste historique du confinement")
                        elif json.loads((d/"qualification.json").read_bytes())["image"]=="668323329c3b28e3a227fbe0ffd3bd964879ffcc1df4cbb04507f69f785f9135":
                            exiger(h(d/"hotes-bar.json")=="dc37970b3466cee2b671f477672dd81c084dad59088dafaf2675e68b8fd129c1",
                                   "Manifeste historique de la lecture isolée")
                        elif (json.loads((d/"qualification.json").read_bytes())["image"] ==
                              "e4b568fcaa4b6bf960d6c04398a7d28a43cfcc818b69cc63f34f14ee5404a9b5"
                              and h(d/"acteurs.json") == "4038531384a592f16732b8790bb8b03032576c0ae1eea4ba04f7533a874dfe8d"):
                            exiger(h(d/"hotes-bar.json") == "18520768a4f7bfded4dd7a6caea7e244b0060f7437655a50113a446b8241b03c",
                                   "Manifeste historique R05")
                        elif (json.loads((d/"qualification.json").read_bytes())["image"] ==
                              "62f6a8ee7a571d38c8508b6246d63b48861ced55038faeca9c8d7bfd155c7d1c"
                              and h(d/"acteurs.json") == "3a2027a6c2142ab7fe27bd05abf8bd1129d76ac093c2155ef8ab9d7cb0763371"):
                            exiger(h(d/"hotes-bar.json") == "2d1425088eb2cc752d1b023ade8e353598c34814165a89e3e22373f6150ce669",
                                   "Manifeste historique de prise Ethernet")
                        elif (json.loads((d/"qualification.json").read_bytes())["image"] ==
                              "2ad2632e149232cf88723e0bd3e1388b7161437a272aba1d23af9283ff9dde7f"
                              and h(d/"acteurs.json") == "42ea4f81b53fa032e3dbea29cc442d808b4533c21acba96dd919c5c4b4cb537c"):
                            exiger(h(d/"hotes-bar.json") == "52d20c6ad0c469f1de0cab714a35091195aecf04113bc85344d5cec6877b56c1",
                                   "Manifeste historique de remise Ethernet")
                        elif (json.loads((d/"qualification.json").read_bytes())["image"] ==
                              "6a218e65fe3d397339b0d3c24440b5efb0980474d53e92fcc873d40f1d530006"
                              and h(d/"acteurs.json") == "e71ef3205de4db32a8cfa0ebfbc1557821b73cae6b290cecf01842c200c9fd2a"):
                            exiger(h(d/"hotes-bar.json") == "92c3448b8925605d502eff9d4934f5adc7df44d9cfff772235e149f92b08f7d8",
                                   "Manifeste historique de délégation Ethernet")
                        elif (json.loads((d/"qualification.json").read_bytes())["image"] ==
                              "965e8fccad6bb2cd871bb3cbdbc8c305162d7c0501d70cc99bf3aec3765ad50b"
                              and h(d/"acteurs.json") == "a109d1166aef1d685f344540d859cc31274601b23a1b497be9feee2b32f23ba6"):
                            exiger(h(d/"hotes-bar.json") == "0d6f4359f59d41397209eca8386c9076d9e18ebaa8f731f6acf9fed615630427",
                                   "Manifeste historique du courtier passif")
                        else:
                            exiger(j["sources"] == sources(), "Origine des projections, témoins et code de rejeu")
                        verifier_dpc(j,historique)
                    verifier_vc(j)
                cas=["simulation CMD=0004 titre=true ","simulation CMD=0006 titre=true ","simulation CMD=0004 titre=false "]
                exiger(j["inactif"]==["7519a84198d2c2dd4ed4d68bd4187e4afd8c27bc"]+
                       [x+"BAR memoire non assigne" for x in cas]+["candidat",cas[0]+"CPU seul | exclusion conservee",
                        cas[1]+"BAR sans base | MSE actif",cas[2]+"BAR sans base | titre EFI absent"],
                       "Différentiel BAR inactif")
            exiger(j["vsec"]==["d99c9eab2f9b1c64e3fafce61d0261bf3ab8188a"]+[
                f"simulation {cas} lectures_corps=0 VSEC 000b | decodeur constructeur inconnu"
                for cas in ("absent","documente","autre_bar","inconnu")]+[
                "candidat","simulation absent lectures_corps=3 DevIdle illisible",
                "simulation documente lectures_corps=6 inventaire seulement",
                "simulation autre_bar lectures_corps=3 DevIdle hors BAR0",
                "simulation inconnu lectures_corps=0 VSEC 000b | profil constructeur inconnu"
            ],"Différentiel DevIdle")
        police=NOVA/"kernel/src/hardware/framebuffer"
        sys.path.insert(0,str(police))
        if not compacte:
            from fine import construire as fine
            exiger(fine()==(police/"spleen-9x18.bin").read_bytes(),"Matrice fine non reproductible")
        from compacte import construire
        exiger(construire()==(police/"spleen-10x20.bin").read_bytes(), "Matrice compacte non reproductible")
        exiger(j["sriov"]==[
            "347973937893df88aa15a07e3b4381e91451c3b0",
            "simulation illisible corps=false decodeur PCIe non borne",
            "simulation inactif corps=false decodeur PCIe non borne",
            "simulation arme corps=false decodeur PCIe non borne",
            "simulation inconnu corps=false lecture PCI seule",
            "candidat",
            "simulation illisible corps=true SR-IOV illisible ou entete changee",
            "simulation inactif corps=true lecture PCI seule",
            "simulation arme corps=true VF MSE arme sans VF Enable",
            "simulation inconnu corps=false capacite ou version PCIe non attribuee",
        ], "Différentiel du lecteur SR-IOV")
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
    ancien=q["image"]=="dce5dc0ee6d942842de2b1609fdb1db7822fd22ac038eff879d1191deba56c17"
    compacte=q["image"]=="37432fca6e5c6adc9aabfd2258cf3588f6c5b0693b1549b5522ec335aa85800c"
    fine=q["image"]=="9ea4c34f2e564f39e30d78a4737f0f8e04005f57d763f426290355ed8c197644"
    inactives=q["image"]=="bbc3949a1d737a494e2404e037a4f2a96656c1c4b0f7627ff274ecb54e1969e7"
    vc=not (ancien or compacte or fine or inactives)
    vc_historique=q["image"]=="fab25cc799538383d247565a44d93d64ce562435a12bf805c097ec2265d23c43"
    dpc=vc and not vc_historique
    exiger((d/"population.md").read_text()==inventaire(vc,dpc), "Tableau de provenance PCI")
    if vc_historique:
        exiger(h(d/"capacites.md")=="18c6137f48ddcd56a797b3d379ea56c38f12c94fbd2c087fd0e4c26a6dbc3e47","Catalogue VC")
    historique=q["image"]=="fa8940c9962d0048f68580106bce46b9dea74eece9cefec3d86a1b502ecde441"
    if historique:
        exiger(h(d/"capacites.md")=="cd30de852d2769aa67bdd1e33145280eb6662767ec8d418a54b309db3d9b73e5","Catalogue DPC")
    elif dpc:
        exiger((d/"capacites.md").read_text()==catalogue(), "Catalogue PCIe divergent")
    verifier_hotes(d,ancien,compacte,fine,inactives,vc_historique,historique)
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
        if dpc:
            verifier_collecte(z,q,historique)
        exiger(b"48 selecteurs" in z.read("hotes/abi.log"), "ABI")
        for arch in ("arm64","x86_64"):
            journal = z.read(f"hotes/releve-{arch}.log").decode()
            if not ancien:
                vf=("SR-IOV 0000:00:02.0 +320=00010010 observe | corps synthetique | inactif admis, changement et actif refuses" if compacte
                    else "SR-IOV observe +320=00010010 controle=0 etat=0 7/7/0 DID=9a49 | complement simule")
                exiger(vf in journal
                       and journal.count("SR-IOV negatif +")>=20, "Rejeu SR-IOV incomplet")
                tests=z.read(f"hotes/parcours_natif-{arch}.log").decode().splitlines()
                for test in ("instabilite_de_chaque_mot_vf","chaines_tronquees_et_decodeurs_opaques",
                             "refus_vf_et_ressources_concurrentes","vf_inactives_avec_num_programme_et_bar64"):
                    exiger("test virtualisation::"+test+" ... ok" in tests, test)
                cible="aarch64" if arch=="arm64" else arch
                rendu=z.read(f"hotes/console-{cible}-apple-darwin.log").decode()
                if not compacte:
                    corps="| corps simule" if fine else "+16c=0 +170=31800001 +174=800"
                    exiger(f"VSEC observee +164=0001000b +168=01400010 {corps} | BAR0 exclu | mutation et disparition refusees" in journal
                           and journal.count("VSEC negatif +")>=26, "Rejeu constructeur incomplet")
                    for test in ("dev_idle_identite_et_exclusion","refus_profils_et_geometries",
                                 "dvsec_autorite_distincte_et_corps_opaque","changement_de_chaque_mot_constructeur",
                                 "lien_modifie_ne_conduit_pas_a_une_nouvelle_lecture"):
                        exiger("test constructeurs::"+test+" ... ok" in tests,test)
                    exiger("Spleen 1920x1200 grille 174x54 | 195 glyphes conformes" in rendu,"Matrice intermédiaire")
                pleine="174x49" if compacte else "192x54" if fine else "213x60"
                if not (compacte or fine):
                    if vc:
                        exiger("I2C observes 00:15.0 et 00:15.2 CMD=0004 BAR0=4/0 | exclusions EFI 603d16f000 et 603d16e000 | changements bloques" in journal,
                               "Deux exclusions physiques")
                        for entete in ("+100=14010002", "+150=26010002"):
                            exiger(journal.count(f"VC observe {entete} | corps et suite simules | inventaire complet")==1,
                                   "Provenance VC "+entete)
                        for test in ("declaration_sans_suivi","voisins_bornes_et_versions","ressources_et_negociation",
                                     "refus_vc_sans_lecture_de_cible","variantes_mfvc_et_fonction_zero",
                                     "tables_et_deplacements","registre_des_versions","stabilite_geometrie_et_contenu"):
                            exiger("test canaux_tests::"+test+" ... ok" in tests, test)
                        exiger("Catalogue PCIe 59 positions | 65536 masques de 16 bits | 35 couples diriges vers analyse | 1048541 refus sans lecture de corps" in journal
                               and journal.count("VC negatif +")>=22, "Catalogue ou refus VC incomplets")
                    else:
                        exiger("I2C observe 00:15.0 CMD=0004 BAR0=4/0 | titre simule exclu | deux instances simulees | changements bloques" in journal,
                               "Rejeu de la désassignation")
                    for test in ("matrice_mse_bme_titre","assigne_secondaire_et_zero_nu","collisions_et_translations","stabilite_et_lectures_bornees"):
                        exiger("test inactives::"+test+" ... ok" in tests,test)
                    for cmd in (0,2,4,6):
                        for titre in (True,False):
                            admis=str(titre and not cmd&2).lower()
                            exiger(f"matrice I2C CMD={cmd:04x} titre={str(titre).lower()} poursuite_CPU={admis} droit_ajoute=0" in journal,"MSE/BME/titre")
                    for canaux in ("[0, 8, 16]","[16, 8, 0]"):
                        exiger(f"1920x1080 {canaux} cols=213 rows=60 " in rendu,"Géométrie Full HD")
                for mode,grille in (("1280x720","142x40"),("1920x1080",pleine),
                                    ("2560x1440","196x55"),("3840x2160","174x49" if compacte else "192x54")):
                    exiger(f"Spleen {mode} grille {grille} | 195 glyphes conformes" in rendu,"Matrice Spleen")
                taille="compacte" if compacte else "fine" if fine else "native"
                exiger(f"A8 Console paginee Spleen {taille} | journal RAM" in q["cas"]["standard"]["serie"],"Grille du candidat")
            # Les anciens manifestes sont figés par SHA. Le nouveau parcours
            # revalide le pont et son ascendance avant de consulter la feuille.
            projection=dpc and not historique and q["image"] not in (
                "3415574ccd79241d2a7ff5a11f96271a7817b6ceee2600d14bf7eec2d72df58b",
                "4f137611c538f00e427e73c88cae11fe36476df90d67fe7eb37d32cd306e4676",
                "99d5bb00ac1f64477361832bb35184ab43d71b2a44c2608300f2918a3f339549")
            if projection:
                exiger("PEG simulation | 5696/97 + fin 900 simulee | 2 lectures CPU | veto VSEC DMA IRQ USB conserve" in journal
                       and "PEG simulation | portee absente sans lecture | autre fabricant | lien substitue interdit" in journal,
                       "Lecture CPU sans délégation")
                exiger("PEG simulation | rejets de route, chaine, fenetres et derive tardive | lot invalide" in journal,
                       "Contre-épreuves du lien PEG")
            for ligne in ("PCIEXBAR=c0000000 MCFG=0..88 DRHD=4 retraits=2362",
                          "fonctions=16 QR_complets=10 tailles_EFI=12 ressources_Windows_separees=30 exclusions=22 retraits="+("5963" if projection else "5951"),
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
    from verifier_double import verifier as verifier_double
    reseau(d)
    if not (ancien or compacte or fine):
        from drainage_msix import relire
        with ZipFile(actif) as z:
            relire(z)
    bilan = verifier_double(actif, HISTORIQUE / "ethernet.zip", q)
    if not ancien:
        from verifier_double import flux
        precedent=HISTORIQUE.parent/("v025-bar-vtd-natif" if compacte else "v025-sriov-vtd" if fine else "v025-vsec-vtd" if inactives else "v025-bar-inactives" if vc_historique else "v025-pcie-vc" if historique else "v025-dpc-vsec")/"ethernet.zip"
        for nom, archive in (("parent",precedent),("candidat",actif)):
            with ZipFile(archive) as z:
                preuve=flux(z,"prolonge",json.loads(z.read("prolonge/controle.json"))["ovmf"])
                compte=ventilation(z.read("prolonge/ethernet.pcap"))
                exiger(sum(compte.values())==preuve["trames"],"Comptage de la charge")
                bilan["ventilation_"+nom]=compte
    print(json.dumps(bilan, sort_keys=True, indent=2))
    print("Qualification Ethernet active Q35 vérifiée")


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
