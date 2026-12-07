# SPDX-License-Identifier: MIT
"""Relire le lot ECAM et PCIe sans VM. Exclure le court scénario historique."""
import argparse
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile

from qualifier import exiger
from suite_ip import ETAPES
from verifier_attribution import verifier


def horodatages(pcap):
    exiger(pcap[:4] == bytes.fromhex("d4c3b2a1") and
           struct.unpack_from("<I", pcap, 20)[0] == 1, "PCAP Ethernet microsecondes")
    pos = 24
    dates = []
    while pos < len(pcap):
        s, us, n, total = struct.unpack_from("<IIII", pcap, pos)
        pos += 16 + n
        exiger(pos <= len(pcap) and 0 < n == total and us < 1_000_000, "Trame tronquée")
        dates.append(s * 1_000_000 + us)
    exiger(dates and dates == sorted(dates), "Chronologie")
    return dates


def verifier_geometrie(dossier, q):
    # Le profil long historique reste relisible séparément. Il ne doit
    # jamais valider une livraison qui revendique une perte sur la liaison.
    exiger(q["taille"] == 4_005_560_320 and q["copie_supprimee"], "Image ou retrait")
    for nom, cas in q["cas"].items():
        if nom != "ancien_fragment":
            exiger("A8 PCIEXBAR 256 Mio | MCFG seg0 1 plages 256 bus | dernier 255 decimal"
                   in cas["serie"], f"Géométrie Q35 {nom}")
    with ZipFile(dossier / "traces.zip") as z:
        for arch in ("arm64", "x86_64"):
            texte = z.read(f"hotes/releve-{arch}.log").decode().splitlines()
            for attendu in ("simulation PCIEXBAR=e0000000 MCFG=0..255 DRHD=2 retraits=1337",
                            "simulation PCIEXBAR=c0000000 MCFG=0..88 DRHD=4 retraits=2425"):
                exiger(texte.count(attendu) == 1, f"Parcours simulé {arch}")
    with ZipFile(dossier / "ethernet.zip") as z:
        o = json.loads(z.read("suite/controle.json"))["ovmf"]
        l = o.get("liaison", {})
        exiger(l.get("pendant_perte") and l.get("tours") == [96]*3 and
               len(set(l["pertes_tx_base_un"])) == 3 and "suite/livraison.pcap" in z.namelist(),
               "Deux captures, pertes et progression simultanée obligatoires")


def matrice(q):
    # Une planche NVP2 engage le troisième choix, même si sa preuve manque.
    nouveaux = "optique_brut" in q or any(
        ligne.startswith("NVPLAN ") for nom, cas in q["cas"].items()
        if nom != "ancien_fragment" for ligne in cas["serie"])
    attendus = {"standard", "mono", "six", "huit", "qr", "standard_fragment",
                "qr_fragment", "standard_haut", "qr_haut"}
    if nouveaux:
        attendus.add("qr_brut")
        exiger("optique_brut" in q and any(
            ligne.startswith("NVPLAN brut ") for ligne in q["cas"].get("qr_brut", {}).get("serie", [])),
            "Preuve du secours brut manquante")
    exiger(set(q["cas"]) == attendus | {"ancien_fragment"}, "Matrice passive")
    return attendus


def relire(dossier, geometrie=False):
    verifier(dossier)
    q = json.loads((dossier / "qualification.json").read_bytes())
    if geometrie:
        verifier_geometrie(dossier, q)
    attendus = matrice(q)
    for nom in sorted(attendus):
        serie = q["cas"][nom]["serie"]
        comptes = [m[1] for ligne in serie if (m := re.fullmatch(
            r"A8 Retraits verifies RO/NX/UC ([1-9][0-9]*) \| retrait incertain 0", ligne))]
        exiger(len(comptes) == 1 and "A8 Pilotes actifs 0 | DMA non attribue" in serie
               and serie[-1] == "A8 VERDICT PASSIF OK | arret local | A8 ferme", nom)
        print(nom, comptes[0], "retraits")
    with ZipFile(dossier / "ethernet.zip") as z:
        t = horodatages(z.read("suite/ethernet.pcap"))
        o = json.loads(z.read("suite/controle.json"))["ovmf"]
        journal=o["noyau"]
        if "liaison" in o:
            from qualifier import trames
            from liaison_pci import LOCAL, verifier_echange
            frames=trames(z.read("suite/ethernet.pcap"))
            print(verifier_echange(frames,o))
            tx=[us for us,f in zip(t,frames) if f[6:12]==LOCAL]
            for i,v in enumerate((4,6)):
                delta=(tx[4+i]-tx[1+2*i],tx[6+i]-tx[4+i],tx[8+i]-tx[4+i])
                print("DHCP",v,"T1, T1 suivant et T2 depuis renouvellement (µs PCAP)",delta)
                exiger(delta[0]>0 and 0<delta[1]<delta[2],"ordre des transactions DHCP")
    ids = set()
    for role in ("application SDK UDP", "serveur SDK TCP"):
        pid, = [m[1] for ligne in journal if (m := re.fullmatch(
            rf"VTDM {role} pid=([1-9][0-9]*)", ligne))]
        exiger(f"VTDM {role} Exit(0)" in journal and any(re.fullmatch(
            rf"PROC pid={pid} niveau=Ring3 pc=0x[0-9a-f]+ sortie=0", s) for s in journal), role)
        ids.add(pid)
    exiger(len(ids) == 2 and "VTDM terminal Ok(())" in journal, "Deux processus Ring 3")
    if "liaison" in o: return
    exiger(len(t)==178==2*len(ETAPES),"Chronologie historique")
    for v in "46":
        debut = 2 * ETAPES.index("bail" + v) + 1
        fin = 2 * ETAPES.index("renouveler" + v)
        print("Attribution vers renouvellement IPv" + v, t[fin] - t[debut], "µs")
    perte = 2 * ETAPES.index("perte4")
    print("Retransmission TCP", t[perte + 2] - t[perte], "µs")
    print("Première à dernière trame", t[-1] - t[0], "µs")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dossier", type=Path)
    p.add_argument("--geometrie", action="store_true", help="Exiger aussi les deux simulations et le profil à pertes réelles")
    args = p.parse_args()
    relire(args.dossier, args.geometrie)
