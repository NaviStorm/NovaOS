# SPDX-License-Identifier: MIT
"""Comparer les parcours PEG instrumentés sous Q35, sur le vrai temporisateur."""
import argparse
import json
import os
from pathlib import Path
import shutil
import time

from qualifier_photo import (
    FW, FW_SHA, NOVA, OFF, TAILLE, construire, debugger, etat_banque, h, lire_serie,
    live, originaux, records, require, statistiques, utilisation,
)


def essai(root, construction, banque, fd, ram):
    image = root / "temoin.img"
    digest = construire(image, construction / "stage", TAILLE)
    elf = construction / "cargo/x86_64-unknown-none/release/novaos"
    syms = live.symboles(elf)
    topo = "1,maxcpus=8,sockets=1,cores=4,threads=2"
    with image.open("r+b") as media, image.open("rb") as ro, live.machine(
        root / "vm", image, FW, banque, ram, topo, iommu=True, profil_a8=True,
        banque_a8=fd, cpu_model="max,vendor=GenuineIntel,-x2apic",
        supports=[media], lectures_novalogs=[ro],
    ) as q, debugger() as d:
        for slot in q.call("query-hotpluggable-cpus"):
            props = slot["props"]
            if "qom-path" not in slot and props["thread-id"] == 0:
                q.call("device_add", driver=slot["type"], id="ap" + str(props["core-id"]), **props)
        d.sock.settimeout(240)
        live.atteindre(d, syms["nova_start"])
        avant = statistiques(q)
        require(avant["media1"]["rd_bytes"] > 0, "Origine USB")
        q.call("cont")
        fin = time.monotonic() + 300
        while True:
            serie = lire_serie()
            if b"refus=R" in serie or b"Console RAM UTF-8" in serie:
                break
            require(time.monotonic() < fin, "Verdict absent")
            time.sleep(.1)
        q.call("stop")
        q.call("screendump", filename="verdict.png", format="png")
        apres = statistiques(q)
        require(set(avant) == {"media1", "interne", "temoin_nvme"} and avant == apres
                and all(s["wr_bytes"] == 0 for s in apres.values()), "E/S inattendue")
    require(all((root / "vm" / p).stat().st_size == 24 for p in ("intel.pcap", "inconnu.pcap")),
            "Activité Ethernet")
    require(live.digest(image) == digest, "Image modifiée")
    for nom in ("interne.raw", "nvme.raw"):
        require(live.digest(root / "vm" / nom) == h(bytes(4 << 20)), "Témoin modifié")
    prefixes = ("R05LAB ", "SMP arret ", "Etape SMP ", "R05 ", "A8 R05 ", "A8 CPU en ligne ",
                "A8 VERDICT ", "A8 Pilotes actifs ", "A8 Avant APIC ", "SMP diagnostic ")
    lignes = [x for x in serie.decode(errors="replace").splitlines()
              if x.startswith(prefixes) or "refus=R05" in x]
    return dict(image_laboratoire=digest, noyau=live.digest(construction / "stage/NOVAOS.ELF"),
                ram_mio=ram, serie_sha256=h(serie), lignes=lignes, entree=avant, sortie=apres,
                capture=live.digest(root / "vm/verdict.png"))


def campagne(args):
    build = (NOVA.parent.parent / "OS-build/novalogs-usb-physique").resolve(strict=True)
    root = args.sortie.resolve()
    require(build in root.parents and shutil.disk_usage(root.parent).free > (42 << 30),
            "Répertoire de travail ou réserve")
    cas = dict(args.cas)
    require(len(cas) == len(args.cas) and set(cas) == {"precedent", "temoin", "corrige"},
            "Trois constructions distinctes requises")
    for chemin in cas.values():
        source = Path(chemin).resolve(strict=True)
        require(build.parent in source.parents and (source / "stage/NOVAOS.ELF").is_file()
                and (source / "cargo/x86_64-unknown-none/release/novaos").is_file(),
                "Témoin de laboratoire absent")
    root.mkdir(mode=0o700)
    result = {}
    with live.qualification(NOVA.parent.parent / "OS-worktrees", {}, action="Contre-épreuve R05"):
        original = originaux()["inactif"]
        require(h(original) == OFF and live.digest(FW) == FW_SHA, "Originaux")
        initial = records(original)
        db, = (h(data) for (nom, _), (_, data) in initial.items() if nom == "db")
        banque = root / "admission.fd"
        try:
            with banque.open("xb") as f:
                os.fchmod(f.fileno(), 0o400)
                f.write(original)
            precedent = OFF

            def lancer(nom, version, ram):
                nonlocal precedent
                dossier = root / nom
                dossier.mkdir()
                ligne = result[nom] = {"banque": {}, "version": version}
                with utilisation(banque, ligne["banque"], attendu=precedent, inscriptible=True,
                                 verifier_politique=lambda p: etat_banque(p, initial, db)) as fd:
                    ligne.update(essai(dossier, Path(cas[version]).resolve(strict=True), banque, fd, ram))
                precedent = ligne["banque"]["apres"]["fichier"]
                print(nom, ram, *ligne["lignes"], sep="\n", flush=True)
                return "\n".join(ligne["lignes"])

            court = lancer("court", "temoin", 384)
            # La vitesse du TCG dépend de l'hôte. Conserver aussi les essais
            # sans séparation. Seule la quantité de RAM varie entre les séries.
            ram = args.ram
            for tour in range(3):
                suffixe = f"-{ram}"
                ancien = lancer("precedent" + suffixe, "precedent", ram)
                temoin = lancer("temoin" + suffixe, "temoin", ram)
                corrige = lancer("corrige" + suffixe, "corrige", ram)
                if "motif=delai SMP" in ancien or (
                    "motif=delai SMP" in temoin and "R05LAB veto=" not in temoin
                ):
                    suivant = ram * 3 // 4
                elif "R05LAB fin=" in temoin:
                    suivant = ram * 3 // 2
                else:
                    break
                if suivant > 32768 or tour == 2:
                    break
                ram = suivant
            result["serie_comparee_mio"] = ram
        finally:
            banque.unlink(missing_ok=True)
            require(h(originaux()["inactif"]) == OFF and live.digest(FW) == FW_SHA, "Originaux finaux")
            result.update(copie_supprimee=not banque.exists(), original=OFF, firmware=FW_SHA)
            (root / "mesures.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for profil, lignes in [("precedent", ancien), ("court", court), ("temoin", temoin), ("corrige", corrige)]:
        require("R05LAB veto=" in lignes, "Parcours PEG absent")
        if profil == "temoin":
            require("motif=delai SMP" in lignes and "refus=R05" in lignes
                    and "R05LAB fin=" not in lignes, "Défaillance non reproduite")
        else:
            require("R05LAB fin=" in lignes and "A8 VERDICT PASSIF OK" in lignes
                    and "A8 CPU en ligne 000f / 4" in lignes, "Verdict ou SMP")
            for p in ("fed90000", "fed91000"):
                attendu = "Err(" if profil == "precedent" else "Ok(16)"
                require(f"R05LAB {p} {attendu}" in lignes, "Décision simulée inattendue")
    require("R05 ancien seuil atteint sur IRQ" in corrige, "Franchissement non observé")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    p.add_argument("--ram", type=int, default=16384)
    p.add_argument("--cas", nargs=2, action="append", required=True)
    campagne(p.parse_args())
