"""Contrôle hors VM des preuves publiées du diagnostic et du témoin IRQ."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile

from pixels_regression import comparer

RAPPORT = Path(__file__).resolve().parents[2] / "docs/validation/ethernet-confinement-natif"


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def verifier(archive, police):
    reference = json.loads((archive.parent / "construction.json").read_bytes())
    with tarfile.open(archive, "r:gz") as t:
        noms = t.getnames()
        exiger(len(noms) == len(set(noms)) and all(m.isfile() for m in t), "Membres ambigus")
        def lire(n):
            return t.extractfile(n).read()
        def objet(n):
            return json.loads(lire(n))
        recenses = {}
        for ligne in lire("SHA256SUMS").decode().splitlines():
            empreinte, nom = ligne.split("  ", 1)
            exiger(nom not in recenses and sha256(lire(nom)).hexdigest() == empreinte, nom)
            recenses[nom] = empreinte
        exiger(set(recenses) == set(noms) - {"SHA256SUMS"}, "Inventaire des preuves")
        for cas, cpus in (("mono",1),("quad",4),("discontinu",6),("nouveau-irq0",8),("efi-inactif",1)):
            prefixe = "passif/" + cas + "/"
            j = objet(prefixe + "resultat.json")
            exiger(j["image"] == reference["archive"], "Support du démarrage")
            for nic in ("intel", "inconnu"):
                exiger(len(lire(prefixe + nic + ".pcap")) == 24, "Trafic Ethernet")
            if cas != "efi-inactif":
                exiger(j["cpu_hlt"] == [True]*cpus and j["cpl"] == 3, "Arrêt et niveau")
                exiger(j["sata_arret"] == j["sata_entree_tache"], "Compteurs SATA")
                p = comparer(lire(prefixe+"ecran.ppm"), j["journal"], police)
                exiger(p == objet(prefixe+"pixels.json") and p["divergents"] == 0, "Pixels")
            else:
                exiger(j["halt"] and j["sata"]["efi"] == j["sata"]["arret"] and j["pci_inchange"],
                       "Intervalle EFI")
                exiger(j["evenements"] == {"pci_cfg_write":2} and j["surveillance_set_variable"]["appels"] == 0,
                       "Effets du firmware")
                exiger(j["traces_cumulatives"]["arret"] == ["pci_cfg_write qemu-xhci 00:02.0 @0x4 <- 0x7"]*2,
                       "Attribution des écritures xHCI")
                exiger(comparer(lire(prefixe+"ecran.ppm"), j["journal"], police)["divergents"] == 0, "Écran EFI")
        for mode in ("xapic","x2apic"):
            for source in ("msi","msix"):
                d = "irq/" + mode + "-" + source
                ok, refus = (objet(p+"/resultat.json") for p in (d,d+"-sid-refuse"))
                exiger(ok["retrait"] == [64,2] and ok["eoi"] == ok["isr"] >= 1, "IEC et EOI")
                exiger(refus["raison"] == 0x26 and refus["rid"] != refus["sid_admis"]
                       and refus["eoi"] == refus["isr"] == 0 and refus["quarantaine"], "Faute de source")
                exiger(ok["sha256_sata"] == refus["sha256_sata"] and len(set(ok["domaines"].values())) == 2,
                       "Stockage et domaines")
        controles = [n for n in noms if n.startswith("ovmf/") and n.endswith("-controle.json")]
        exiger(len(controles) == 10, "Nombre de contrôles OVMF")
        origine = objet(controles[0])["banque"]["avant"]["bases"]
        for n in controles:
            banque = objet(n)["banque"]
            for etat in ("avant","apres"):
                exiger(banque[etat]["bases"] == origine, "Bases modifiées")
        exiger(objet("ovmf/retrait.json")["supprime"], "Retrait du magasin")
        return len(recenses)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("police",type=Path,help="legacy.rs de font8x8 0.3.1")
    p.add_argument("--archive",type=Path,default=RAPPORT/"preuves.tar.gz")
    args = p.parse_args()
    print(verifier(args.archive,args.police), "preuves relues")
