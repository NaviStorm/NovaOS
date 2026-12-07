"""Relecture indépendante des preuves publiables de la campagne, sans démarrer de VM."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tarfile

NOVA = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(NOVA / "boot/preparation-a8"))
from pixels_regression import comparer
from support_a8 import require

CAS = {"mono": 1, "duo": 2, "quad": 4, "discontinu": 6, "nouveau-irq0": 8, "efi-inactif": 1}
IMAGE = "383985d21fec6655d14150b8a35c18551153ccc4fcb7f2b036ac74202de29926"


def trames(raw):
    ordre = {bytes.fromhex("d4c3b2a1"): "<", bytes.fromhex("a1b2c3d4"): ">"}[raw[:4]]
    require(len(raw) >= 24 and struct.unpack_from(ordre + "I", raw, 20)[0] == 1, "PCAP Ethernet")
    pos = 24
    resultat = []
    while pos < len(raw):
        require(pos + 16 <= len(raw), "En-tête PCAP")
        n, wire = struct.unpack_from(ordre + "II", raw, pos + 8)
        pos += 16
        require(n == wire and 0 < n <= len(raw) - pos, "Longueur PCAP")
        resultat.append(raw[pos:pos+n])
        pos += n
    return resultat


def verifier(archive, police):
    with tarfile.open(archive, "r:gz") as t:
        def lire(n):
            return t.extractfile(n).read()

        def objet(n):
            return json.loads(lire(n))

        retrait = objet("ovmf/retrait.json")
        require(retrait["supprime"] is True, "Retrait OVMF")
        bases = retrait["dernier_controle"]["bases"]
        pixels = 0
        for cas, n in CAS.items():
            path = f"q35/{cas}/"
            r = objet(path + "resultat.json")
            c = objet(path + "controle.json")
            require(r["image"] == IMAGE and c["originaux"] == retrait["originaux"], "Provenance")
            for etat in c["banque"].values():
                require(all(etat["bases"][k] == bases[k] for k in ("PK", "KEK", "db", "dbx")),
                        "Différence de confiance")
            require(any("VERDICT PASSIF OK" in l for l in r["journal"]), "Verdict")
            screen = comparer(lire(path + "ecran.ppm"), r["journal"], police)
            require(screen["divergents"] == 0, "Pixels")
            pixels += screen["pixels"]
            require(not any(trames(lire(path + f)) for f in ("intel.pcap", "inconnu.pcap")), "Emission")
            if cas == "efi-inactif":
                require(r["gestionnaire"]["cpl"] == r["pilote"]["cpl"] == 3 and r["halt"], "Ring 3")
                require(r["sata"]["efi"] == r["sata"]["arret"] and r["pci_inchange"], "PCI/SATA")
                require(r["surveillance_set_variable"]["appels"] == 0, "SetVariable")
                require(r["traces_cumulatives"]["arret"] ==
                        ["pci_cfg_write qemu-xhci 00:02.0 @0x4 <- 0x7"] * 2, "Écritures firmware")
            else:
                require(r["cpl"] == 3 and r["cpu_hlt"] == [True] * n
                        and len(set(r["apic"])) == n and r["sata_entree_tache"] == r["sata_arret"],
                        "Terminal SMP/SATA")
                if cas == "discontinu":
                    require(r["apic"] == [0, 1, 2, 4, 5, 6], "APIC non contigus")
                if cas == "nouveau-irq0":
                    require(r["imr_au_gestionnaire"] & 1 and r["cpu_demande_x2apic"], "IRQ0/x2APIC")
        for cas in ("paquets", "garde"):
            r = objet(f"{cas}/82574.json")
            pcap = lire(f"{cas}/pair.pcap")
            tx, rx = [lire(f"{cas}/{nom}.bin") for nom in ("pair-recu", "pair-emis")]
            require(r["pcap_sha256"] == sha256(pcap).hexdigest() and r["tx"] == r["rx"] == 114
                    and r["lectures"] == r["ecritures"] == r["pages_restituees"] == 0,
                    "Confinement 82574")
            require(trames(pcap) == ([tx, rx, rx] if cas == "garde" else [tx, rx]), "Pair")
            if cas == "garde":
                require(set(r["plans_natifs"]) == {"1", "2"}, "Deux sous-arbres natifs")
                fault = r["faute_dma"]
                hi = fault["frcd_haut"]
                require(hi >> 62 == 2 and hi & 65535 == 24 and (hi >> 32) & 255 == 5
                        and fault["frcd_bas"] == 0x300000 and fault["index"] <= (fault["cap"] >> 40 & 255),
                        "Enregistrement de faute du remappeur")
                require(r["domaines"] == 2 and (fault["fsts"], fault["sid"], fault["iova"], fault["raison"])
                        == (2, 24, 0x300000, 5) and
                        fault["canari_sha256"] == sha256(bytes(range(256)) * 16).hexdigest(), "Page SATA")
        for mode in ("xapic", "x2apic"):
            for source in ("msi", "msix"):
                for refus in (False, True):
                    nom = mode + "-" + source + ("-sid-refuse" if refus else "")
                    r = objet(f"irq/{nom}.json")
                    require(not any(r["sata"].values()) and r["mode"] == mode, "IRQ/SATA")
                    if refus:
                        require(r["raison"] == 38 and r["quarantaine"] and r["isr"] == r["eoi"] == 0, "SID")
                    else:
                        require(r["isr"] == r["eoi"] == 2, "Livraison IRQ")
        return pixels


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("police", type=Path)
    args = cli.parse_args()
    print(f"{verifier(args.archive, args.police)} pixels concordants, six démarrages, huit cas IRQ et deux PCAP actifs")
