"""Relecture CPU, écran, disques, réseau et flash du candidat, hors ligne et sans VM."""
import argparse
import gzip
from hashlib import blake2b, sha256
import json
from pathlib import Path
import struct
from geometrie import LIVRAISON_DEV, REFERENCE_DEV
from preuves import pixels
from support_a8 import fat_files, geometry, require

D = LIVRAISON_DEV.parent
IMAGE = "fc1bbe42a3b14d71c9a4c66056065a439d72555a76f1efe072ebc1ea5b81da58"


def lire(nom):
    return json.loads((D / nom).read_bytes())


def brut(nom):
    return gzip.decompress((D / nom).read_bytes())


def h(data):
    return sha256(data).hexdigest()


def verifier(police):
    fermeture = lire("fin-magasins.json")
    ajout = lire("admission-active.json")
    ce = lire("contre-exemples.json")
    compact = brut(LIVRAISON_DEV.name)
    require(h(compact) == REFERENCE_DEV and len(compact) == 68 << 20, "Référence compacte")
    partitions = geometry(compact)
    esp = fat_files(compact, partitions["NOVAOS"], "NOVAOS")
    logs = fat_files(compact, partitions["NOVALOGS"], "NOVALOGS")
    require(len(logs) == 24 and not any(any(v) for v in logs.values()), "NOVALOGS")
    require(h(esp["EFI/BOOT/BOOTX64.EFI"]) == ajout["pe_sha256"]
            and blake2b(esp["NOVAOS.ELF"]).hexdigest().encode() in esp["limine.conf"],
            "Premier EFI et noyau")
    diff = ajout["comparaison"]
    require(diff["ajouts"] == [ajout["authenticode"]]
            and fermeture["copies_restantes"] == 0, "Admission unique et retrait")
    for nom, v in diff["variables"].items():
        require((v["avant"] != v["apres"]) == (nom == "db")
                and v["horodatage_avant"] == v["horodatage_apres"], nom)
    require(ce["inactif_avant_arbitrage"]["banque"]["avant"]["bases"]
            == ce["inactif_avant_arbitrage"]["banque"]["apres"]["bases"], "Premier contre-exemple")
    for mode in ("actif", "inactif"):
        j = lire(mode + ".json")
        avant, entree, apres = (j["banque"][k] for k in ("avant", "entree_efi", "apres"))
        require(avant["bases"] == entree["bases"] == apres["bases"]
                and entree["fichier"] == apres["fichier"] == fermeture["copies"][mode]["avant_suppression"]
                and entree["metadonnees_firmware"] == {"certdb": "04000000", "VendorKeysNv": "01"},
                "Magasin " + mode)
        require(j["image"] == IMAGE and j["support_octets"] == 4005560320 and j["halt"]
                and j["surveillance_set_variable"]["appels"] == 0 and j["verrou_libere"]
                and j["gestionnaire"]["cpl"] == j["pilote"]["cpl"] == 3, "Exécution " + mode)
        qmp = [next(d["stats"] for d in json.loads(ligne) if d["device"] == "interne")
               for ligne in brut(mode + "-compteurs-qmp.jsonl.gz").splitlines()]
        require(len(qmp) == 6 and qmp[0]["rd_operations"] == 0
                and all(v["rd_operations"] == 6 and v["rd_bytes"] == 4608 for v in qmp[1:])
                and all(v["wr_operations"] == v["flush_operations"] == 0 for v in qmp), "SATA")
        for nic in ("intel", "inconnu"):
            pcap = brut(f"{mode}-{nic}.pcap.gz")
            require(len(pcap) == 24 and struct.unpack_from("<IHH", pcap) == (0xa1b2c3d4, 2, 4), "PCAP")
        xhci = ["pci_cfg_write qemu-xhci 00:02.0 @0x4 <- 0x7"] * 2
        require(brut(mode + "-transactions.log.gz").decode().splitlines() == xhci
                and j["traces_cumulatives"]["appel_ebs"] == []
                and j["traces_cumulatives"]["retour_ebs"] == xhci, "Écritures xHCI")
        serie = brut(mode + "-serie.log.gz")
        require(all(l.encode() in serie for l in j["journal"])
                and j["journal"][-1] == "A8 VERDICT PASSIF OK | arret local | A8 ferme", "Verdict")
        ecran = brut(mode + "-ecran.ppm.gz")
        require(h(ecran) == j["sha256_ppm"] and pixels(ecran, j["journal"], police) == j["pixels"],
                "Pixels " + mode)
    print("Deux profils, GOP, CPL3, magasins, SHA-256, témoins SATA et Ethernet vérifiés.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--police", type=Path, required=True)
    verifier(p.parse_args().police)
