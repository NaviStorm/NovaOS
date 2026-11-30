"""Relecture hors ligne des preuves du diagnostic passif, sans création de magasin."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import struct

NOVA = Path(__file__).resolve().parents[2]
DOSSIER = NOVA / "docs/validation/a8-diagnostic-final"
HISTORIQUE = DOSSIER.parent / "preparation-a8"
sys.path.insert(0, str(NOVA / "tests/ethernet_v1"))
from relire_socle import verify as relire_reseau


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def donnees(nom):
    return json.loads((DOSSIER / nom).read_bytes())


def brut(nom):
    return gzip.decompress((DOSSIER / nom).read_bytes())


def empreinte(data):
    return sha256(data).hexdigest()


def compteurs(cas):
    resultat = []
    for ligne in brut(cas + "-compteurs-qmp.jsonl.gz").splitlines():
        disques = json.loads(ligne)
        interne, = [d["stats"] for d in disques if d["device"] == "interne"]
        resultat.append(interne)
    return resultat


def relire():
    n = donnees("nominal.json")
    r = donnees("refus-pe.json")
    a = donnees("admission.json")
    fin = donnees("nettoyage-magasin.json")
    essais = [donnees("refus-descripteur.json"), n["magasin_avant_apres"], r["magasin_avant_apres"]]
    precedent = a["comparaison"]["copie"]
    politique = essais[0]["avant"]["bases"]
    exiger(set(politique) == {"PK", "KEK", "db", "dbx", "SecureBootEnable", "CustomMode"}, "Bases")
    for nom, base in politique.items():
        ref = a["comparaison"]["variables"][nom]
        exiger(base["donnees"] == ref["apres"] and ((nom == "db") == (ref["avant"] != ref["apres"])),
               "Admission de " + nom)
    for essai in essais:
        exiger(essai["avant"]["fichier"] == precedent, "Continuité de la banque")
        for phase in ("avant", "apres"):
            exiger(essai[phase]["bases"] == politique, "Données ou métadonnées de confiance")
        precedent = essai["apres"]["fichier"]
    original = (DOSSIER.parent/"diagnostic-uefi-5o/magasin-ovmf-test.fd.gz").read_bytes()
    exiger(empreinte(original) == a["archive_sha256"] == fin["archive_originale"] and
           empreinte(gzip.decompress(original)) == a["comparaison"]["original"], "Original 5O")
    exiger(fin["copie_avant_suppression"] == precedent and fin["copies_fd_restantes"] == 0
           and fin["lecteurs_ouverts"] == 0 and fin["verrou_libere"], "Fin du bail")
    exiger(a["comparaison"]["ajouts"] == [a["authenticode"]], "Admission Authenticode")
    cmd = "pci_cfg_write qemu-xhci 00:02.0 @0x4 <- 0x7"
    trace = brut("nominal-transactions.log.gz").decode().splitlines()
    exiger(trace == n["trace_ebs"] == n["trace_arret"] == [cmd, cmd], "Deux cycles xHCI")
    ecritures = n["ecriture_observee"]
    exiger(len(ecritures) == 2, "Nombre de cycles")
    for obs, op, masque in zip(ecritures, (2, 3), ("0x4700", "0xa000")):
        exiger(obs["operation"] == op and obs["masque"] == masque and obs["trace"] == [cmd]
               and obs["commande_avant"] == obs["valeur"] == obs["commande_apres"] == 7,
               "Attribution des écritures")
    for cas, attendu, lectures in (("nominal", [n["sata_efi"], n["sata_arret"]], 6),
                                   ("refus", [r["sata"]], 58)):
        etats = compteurs(cas)
        exiger(len(etats) == len(attendu), "Nombre de lectures QMP")
        for mesures, ref in zip(etats, attendu):
            exiger(all(mesures[k] == v for k, v in ref.items()), "Mesures SATA")
            exiger(mesures["rd_operations"] == lectures and mesures["wr_operations"] == 0
                   and mesures["flush_operations"] == 0, "Activité SATA")
        for nic in ("intel", "inconnu"):
            pcap = brut(f"{cas}-{nic}.pcap.gz")
            exiger(len(pcap) == 24 and struct.unpack_from("<IH", pcap) == (0xa1b2c3d4, 2),
                   "Capture Ethernet")
    exiger(n["sata_efi"] == n["sata_arret"] and n["sha256_sata"] == r["sha256_sata"], "Témoin interne")
    exiger(n["halt"] and "A8 VERDICT PASSIF OK" in brut("nominal-serie.log.gz").decode("ascii"),
           "Verdict")
    exiger(r["refus"] == "avant_entree_efi" and b"Access Denied" in brut("refus-serie.log.gz")
           and r["substitution"]["authenticode"] != a["authenticode"], "PE modifié")
    pixels = donnees("contre-exemples.json")["pixels_nominaux"]
    ecran = gzip.decompress((HISTORIQUE / "admis-ecran.ppm.gz").read_bytes())
    exiger(empreinte(ecran) == pixels["sha256"] and len(ecran) == pixels["octets"], "Pixels de référence")
    arm = donnees("armvirt.json")
    exiger(arm["succes"] and arm["volume_relu_identique"] and arm["elf"] == arm["elf_relu_esp"],
           "ArmVirt")
    relire_reseau(DOSSIER / "armvirt.pcap.gz")
    print("Banque unique, xHCI, SATA, PE refusé, pixels et pair ArmVirt vérifiés.")


if __name__ == "__main__":
    relire()
