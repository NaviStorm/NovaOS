# SPDX-License-Identifier: MIT
"""Contrôles supplémentaires sans VM / additional offline cross-checks."""
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

P = Path(__file__).resolve().parent
CLES = {"PK", "KEK", "db", "dbx"}


def lire(nom):
    return json.loads((P / (nom + ".json")).read_bytes())


def exiger(ok, raison):
    if not ok:
        raise ValueError(raison)


def magasin(v):
    a, b = (v[k]["bases"] for k in ("avant", "apres"))
    exiger(CLES <= set(a) and a == b, "UEFI")


def acteurs(a):
    magasin(a)
    exiger(a["retrait"], "Copie modèle")
    positifs = [s for s in a["journal"] if "valide profil=" in s]
    attendus = {f"Ethernet PCI valide profil={i} boite={b} trames=288 restitution_CPU=OK"
                for i in (1, 2, 3) for b in ("true", "false")}
    exiger(len(positifs) == 6 and set(positifs) == attendus, "Modèles Ring 3")
    refus = [s for s in a["journal"] if "refus profil=" in s]
    exiger(len(refus) == 8 and all(s.endswith("restitution_CPU=OK") for s in refus)
           and {int(s.split("faute=")[1].split()[0]) for s in refus} == set(range(1, 9)),
           "Refus Ring 3")


def provenance():
    # Rapprocher les identités physiques des entrées du modèle. Les titres
    # et réponses du propriétaire ne figurent dans aucun relevé physique.
    rapport = P.parent / "v025-remise-ethernet" / "preuves-physiques.json"
    d = json.loads(rapport.read_bytes())["machines"]["Dynabook"]
    b = d["bar0"]
    exiger(not d["activation"] and b["minimum"] == 0x84400000
           and b["minimum"] + b["longueur"] == 0x84420000
           and b["translation_brute"] == 0, "BAR0 physique")
    lignes = d["diagnostic"]
    exiger(any(x.startswith("PI 6a000000+1a420000 type 3 titulaire 1 attr 1 ") for x in lignes)
           and any(x.startswith("DRHD fed91000 GSTS 40000000 RT true ") for x in lignes),
           "Parent et racine observés")
    sid = [int(x.split()[1], 16) for x in lignes if x.startswith("G ")
           and x.split()[2:4] == ["DRHD", "fed91000"]]
    source = (P.parents[2] / "boot/diagnostic-5u/remise_plateforme.rs").read_text()
    fixture = re.search(r"const SID: .*?= \[(.*?)\];", source, re.S)
    exiger(fixture and len(set(sid)) == 18 and sorted(sid) ==
           [int(x.strip(), 0) for x in fixture[1].split(",") if x.strip()], "Population de l’unité")


def transition(o):
    exiger(o["froids"]["GSTS"] == 0, "État initial")
    for nom, etat, files in (("dormante", 0x40000000, 0), ("propres", 0xc7000000, 1)):
        u = o[nom]
        exiger(u["GSTS"] == etat and u["FSTS"] == 0 and u["RT"] == 1
               and u["IQ"] == u["IR"] == files, nom)
    exiger(o["racines_distinctes"] is True and o["reemploi_cpu"] == 8, "Renouvellement")
    compteurs = dict.fromkeys(("rd_bytes", "wr_bytes", "rd_operations",
                               "wr_operations", "flush_operations"), 0)
    exiger(o["compteurs_entree"] == o["compteurs_fin"] == compteurs, "Témoin SATA")


def main():
    provenance()
    q, h, a = lire("qualification"), lire("comparaison"), lire("acteurs")
    c = lire("construction")
    exiger(c["code"] == "36aa71af2bae70c97cb6ed1babb51514ac9b7829"
           and c["base"] == "e13e51375bcefc0087fc3c4ce2d5f9cb3c6596d9", "Révisions")
    sources = lire("hotes-bar")["sources"]
    for nom in ("boot/preparation-a8/protection_sortie.h", "boot/preparation-a8/sortie_boot.patch",
                "kernel/src/memory/sortie_boot.rs", "kernel/src/memory/pmr_passives.rs",
                "kernel/src/memory/delegation_mac.rs", "kernel/src/memory/mac_passif.rs",
                "boot/diagnostic-5u/remise_plateforme.rs", "boot/preparation-a8/perimetre.rs"):
        exiger(hashlib.sha256((P.parents[2] / nom).read_bytes()).hexdigest() == sources[nom], nom)
    exiger(q["taille"] == 4_005_560_320 and q["image"] == c["image"]
           and c["comparaison_integrale"] and q["stage"] == q["reconstruction"]
           and set(q["stage"]) == {"BOOTX64.EFI", "NOVAOS.ELF", "TIERS.TXT", "limine.conf"},
           "Construction")
    exiger(c["taille"] == q["taille"] and c["actif_campagne"] == c["actif_reconstruit"]
           and set(c["actif_par_essai"].values()) == {c["actif_campagne"]}, "Binaire réseau")
    exiger(q["copie_supprimee"] and h["retrait"] and q["arm"]["retrait"]["copie_supprimee"]
           and q["original"] == h["original"], "Retraits")
    exiger(set(q["cas"]) == set(q["banques"]) and len(q["cas"]) == 11 and
           len(h["banques"]) == 3 and set(q["arm"]["magasins"]) == {"1", "2", "4", "8"},
           "Matrice")
    for banques in (q["banques"], h["banques"], q["arm"]["magasins"]):
        for v in banques.values():
            magasin(v)
    for n in q["arm"]["magasins"]:
        exiger(q["arm"]["smp"][n]["rendezvous"] == (1 << int(n)) - 1, "SMP ArmVirt")
    exiger(any("refus=R02" in ligne for ligne in q["cas"]["ancien_fragment"]["panique"]),
           "Témoin R02")
    exiger({v["cpu"] for n, v in q["cas"].items() if n != "ancien_fragment"}
           == {1, 2, 4, 6, 8}, "SMP Q35")
    for nom, cas in q["cas"].items():
        if nom != "ancien_fragment":
            exiger(cas["image"] == q["image"] and cas["pixels"]["divergents"] == 0, nom)
        exiger(set(cas["terminal"]) == set(cas["avant"]) ==
               {"interne", "media1", "temoin_nvme"}, nom)
        for k, fin in cas["terminal"].items():
            avant = cas["avant"][k]
            exiger(all(avant[x] == fin[x] for x in ("wr_bytes", "flush_operations")), nom)
    acteurs(a)
    exiger(a["pilotes"] == c["pilotes"], "ELF Ring 3")
    with ZipFile(P / "ethernet.zip") as z:
        e = json.loads(z.read("ovmf.json"))
        exiger(e["original"] == q["original"] and e["copie_supprimee"] and e["verrou_libere"]
               and len(e["controles"]) == len({x["essai"] for x in e["controles"]}) == 13
               and {x["essai"] for x in e["controles"]} == set(c["actif_par_essai"])
               and all(x["bases_verifiees"] for x in e["controles"]), "Ethernet")
        for nom, sha in c["actif_par_essai"].items():
            dossier = {"multifaute": "multi-faute", "multiicmp": "multi-icmp"}.get(nom, nom)
            controle = json.loads(z.read(dossier + "/controle.json"))
            exiger(controle["noyau"] == sha, "ELF " + nom)
            magasin(controle["ovmf"])
        o = json.loads(z.read("udp4/controle.json"))["ovmf"]
        transition(o)
    lignes = (P / "delegation.txt").read_text().splitlines()
    exiger(len(lignes) == 32, "Matrice BAR")
    for i, ligne in enumerate(lignes):
        pages = ("84400000, 84405000, 84400000, 84405000" if i == 0
                 else "84400000, 84405000" if i == 20
                 else "84400000" if i in (10, 18, 26) else "")
        exiger(ligne.startswith(f"BAR-test {i:02} pages=[{pages}] ")
               and ("BAR0 refuse" in ligne) == (i not in (0, 20)), ligne)
    exiger("veto GM107" in lignes[19] and "deja consommee" in lignes[8], "Veto / rejeu")
    exiger("gel absent" in lignes[14] and "alias CPU" in lignes[30]
           and "autorite concurrente" in lignes[31], "Exclusivité")
    for n, cas in q["cas"].items():
        if n != "ancien_fragment":
            exiger(cas["serie"].count("A8 EBS1 carte originale recue | HHDM chargeur verifie | continuite DMA non prouvee") == 1, n)
    exiger("8 corruptions OK" in (P / "protection.txt").read_text()
           and "failed refresh" in (P / "reessai.txt").read_text(), "Chargeur")
    ancien = P.parent / "v025-courtier-passif" / "preuves-physiques.json"
    machines = json.loads(ancien.read_bytes())["machines"]
    exiger(any("titulaire 4097 attr 1" in s for s in machines["Dynabook"]["lignes"]), "PI")
    cap = [int(u["CAP"], 0) for m in machines.values() for u in m["drhd"].values()]
    exiger(len(cap) == 6 and all(v & 0x60 == 0x60 for v in cap), "PLMR/PHMR annoncées")
    t = (P / "tests-hotes.txt").read_text()
    for nom in ("sortie_et_carte_originale", "registres_conditionnels_et_transition",
                "aucune_attente_ni_reutilisation", "arbre_imbrique_et_dernier_octet",
                "dormante_sans_cession_et_sans_dereferencement",
                "perte_du_gel_ou_du_registre", "pch_ne_confond_pas_cap_et_controle",
                "interruption_dans_la_fenetre_de_retrait",
                "tous_les_bits_et_rejeu_au_tour_suivant",
                "dix_huit_sources_et_interruption_a_chaque_frontiere",
                "aucune_ecriture_sur_heritage_ou_interruption",
                "rtps_sans_tes_interdit_la_voie_froide",
                "indices_tgp_ne_valent_pas_remise_phy",
                "traductions_exactes_sans_mapper_les_trous",
                "deux_familles_arret_borne_sans_activer_intx",
                "veto_gestion_titre_et_alimentation",
                "refus_irreversibles_et_verrou_conserve",
                "pmcsr_uniquement_apres_validation_des_bornes",
                "heritage_independant_de_tes_et_changement_entre_passages"):
        exiger(len(re.findall(nom + r" \.\.\. ok", t)) == 2, nom)
    exiger((P / "horloge.txt").read_bytes() ==
           (P.parent / "v025-r05-msi/horloge-finale.txt").read_bytes(), "R05")
    exiger(hashlib.sha256((P.parents[2] / "abi/syscalls.toml").read_bytes()).hexdigest()
           == c["abi"], "ABI")
    exiger((P / "abi.txt").read_text().splitlines()[-1] == "48 selecteurs", "ABI 48")
    exiger((P / "unites.txt").read_text().splitlines() == [
        f"{machine} {base} VER={version} GSTS={etat} RTPS={rtps} TES=0 "
        f"format39={fmt} format39_x2_DMAR={x2} gel=absent acces=0"
        for machine, base, version, etat, rtps, fmt, x2 in [
            ("Dynabook", "fed84000", "10", "40000000", 1, "true", "true"),
            ("Dynabook", "fed85000", "10", "40000000", 1, "true", "true"),
            ("Dynabook", "fed90000", "40", "40000000", 1, "false", "false"),
            ("Dynabook", "fed91000", "10", "40000000", 1, "true", "true"),
            ("MSI", "fed90000", "10", "00000000", 0, "true", "false"),
            ("MSI", "fed91000", "10", "00000000", 0, "true", "false"),
        ]
    ], "Six unités, aucun droit")
    print("Q35 11, HHDM 3, ArmVirt 4, acteurs 1, Ethernet 13. A8 fermé / closed.")


if __name__ == "__main__":
    main()
