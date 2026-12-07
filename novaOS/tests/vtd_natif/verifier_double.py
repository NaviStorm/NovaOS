# SPDX-License-Identifier: MIT
"""Contrôles supplémentaires du lot Q35 confiné, après la relecture de chaque scénario."""
from hashlib import sha256
import json
import re
from zipfile import ZipFile

from liaison_pci import LOCAL, verifier_echange
from preuves_lot_ethernet import ACTUELS
from qualifier import exiger, trames
from verifier_ecam import horodatages


def confinement(o):
    exiger(o.get("confinement_ip") is True and o.get("liaison_locale") == "AF_UNIX sous verrou NovaOS",
           "Confinement Darwin et liaison privée requis à chaque démarrage")


def titulaires(lignes):
    journal = "\n".join(lignes)
    services = re.findall(r"^VTDM Ethernet v1 pilote=(\d+) service=(\d+) client=(\d+)$", journal, re.M)
    exiger(len(services) == 1, "Groupe Ethernet ambigu")
    ids = list(services[0])
    for role in ("application SDK UDP", "serveur SDK TCP"):
        pid = re.findall(rf"^VTDM {role} pid=(\d+)$", journal, re.M)
        exiger(len(pid) == 1 and lignes.count(f"VTDM {role} Exit(0)") == 1, "Titulaire et fin de " + role)
        ids.extend(pid)
    sorties = re.findall(r"^PROC pid=(\d+) niveau=Ring3 pc=0x[0-9a-f]+ sortie=0$", journal, re.M)
    exiger(len(ids) == len(set(map(int, ids))) == 5 and min(map(int, ids)) > 0
           and sorted(ids) == sorted(sorties), "Cinq titulaires Ring 3 distincts et terminés")


def livraison(emises, livrees, liaison):
    pertes = liaison["pertes_tx_base_un"]
    exiger(len(emises) == liaison["tx"] and pertes == sorted(set(pertes))
           and all(type(i) is int and 1 <= i <= len(emises) for i in pertes), "Indices de pertes TX")
    exiger(livrees == [f for i, f in enumerate(emises, 1) if i not in pertes],
           "Ordre ou contenu des trames livrées")
    h = sha256()
    for f in livrees:
        h.update(len(f).to_bytes(4, "big"))
        h.update(f)
    exiger(h.hexdigest() == liaison["livres_sha256"], "Empreinte de livraison")


def flux(z, nom, o):
    # Les horloges des PCAP QEMU et hôte ont des origines différentes.
    # Rapprocher les octets par sens, mesurer les délais sur l'horloge du pair.
    brut = z.read(nom + "/ethernet.pcap")
    apres = z.read(nom + "/livraison.pcap")
    dates = horodatages(brut)
    horodatages(apres)
    frames, livrees = trames(brut), trames(apres)
    tx = [(f, t) for f, t in zip(frames, dates, strict=True) if f[6:12] == LOCAL]
    emises = [f for f, _ in tx]
    livraison(emises, livrees, o["liaison"])
    bilan = verifier_echange(frames, o)
    tours = [96, 240, 72, 64, 128] if nom == "prolonge" else [96, 96, 96]
    exiger(bilan["tours"] == tours and len(bilan["pertes_tx_base_un"]) == (4 if nom == "prolonge" else 3),
           "Charge ou pertes incomplètes")
    # Dans ces deux scénarios le pair tait les deux renouvellements DHCP.
    # Pour chaque perte TCP suivante, localiser aussi la copie intégrale
    # livrée sur la trace QEMU, indépendamment des délais calculés par le pair.
    pertes = bilan["pertes_tx_base_un"]
    reprises = []
    for i in pertes[2:]:
        f, t = tx[i - 1]
        j = next((k for k in range(i, len(tx)) if k + 1 not in pertes and tx[k][0] == f), None)
        exiger(j is not None and tx[j][1] > t, "Retransmission TCP du banc absente de la capture")
        reprises.append(dict(perdue=i, livree=j + 1, delai_us=tx[j][1] - t))
    return dict(bilan, livrees=len(livrees), vers_invite=len(frames) - len(emises), reprises_pcap=reprises)


def verifier(chemin, historique, passif):
    with ZipFile(historique) as z:
        ancien = flux(z, "suite", json.loads(z.read("suite/controle.json"))["ovmf"])
        exiger(ancien["trames"] == 930, "Capture historique incomplète")
    with ZipFile(chemin) as z:
        exiger(len(z.namelist()) == len(set(z.namelist())), "Membre ZIP ambigu")
        exiger(z.read("hotes/oracles.txt").rstrip().endswith(b"\nOK"), "Oracles du lot actif")
        for arch in ("aarch64", "x86_64"):
            for suite, n in (("services", 5), ("pilotes", 1), ("tcp", 1)):
                lignes = z.read(f"hotes/{arch}-{suite}.txt").decode().splitlines()
                bilans = [s for s in lignes if s.startswith("test result:")]
                exiger(len(bilans) == n and all(re.match(r"test result: ok\. [1-9]\d* passed; 0 failed;", s)
                                                for s in bilans), f"Essais actifs {suite} {arch}")
        magasin = json.loads(z.read("ovmf.json"))
        profils = ("prolonge", *ACTUELS)
        exiger([c["essai"] for c in magasin["controles"]] == [p.replace("-", "") for p in profils]
               and not magasin["avant_ouverture"] and all(magasin[k] == passif[k] for k in ("original", "firmware")),
               "Ordre des démarrages ou référence OVMF")
        images = {}
        mesures = {}
        for nom in profils:
            d = json.loads(z.read(nom + "/controle.json"))
            o = d["ovmf"]
            confinement(o)
            exiger(d["essai"] == d["profil"] and d["verrou_libere"] is True, "Profil ou verrou")
            images[nom] = d["image"]
            if nom in ("suite", "prolonge"):
                titulaires(o["noyau"])
                mesures[nom] = flux(z, nom, o)
        exiger(images["suite"] == images["prolonge"] and passif["image"] not in images.values(),
               "Même invité requis pour les deux charges, séparé du support passif")
    return dict(historique=ancien, **mesures)
