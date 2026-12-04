# SPDX-License-Identifier: MIT
"""Contrat de trames en mémoire, horloge simulée, sans matériel ni socket.
DHCP et RA précèdent les flux avec leurs horloges propres. DNS, IPC réel,
confinement, temps mural et livraison au périphérique sont hors de ce test.
"""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
from suite_ip import LOCAL, PEER
import subprocess
from liaison_longue import Longue, PREFIXE, verifier


def essai(exe, graine):
    pair = Longue(graine)
    empreinte = hashlib.sha256()
    comptes = [0, 0]

    def noter(t, sens, f):
        comptes[sens] += 1
        empreinte.update(f"{t}/{sens}/{f.hex()}\n".encode())

    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as p:
        try:
            for t in (0, 0, 0, 0, 2, 2, 4, 6, 10, 10):
                f = bytes.fromhex(p.stdout.readline())
                noter(t * 1000, 0, f)
                pair.entrer(f)
                rep = pair.file.popleft() if pair.file else b""
                if rep:
                    noter(t * 1000, 1, rep)
                print(rep.hex(), file=p.stdin, flush=True)
            # Les phases intermédiaires ARP, NDP, DNS, applications IPC du
            # banc invité sont hors modèle. Ne produire aucun PCAP invité.
            pair.prefixe.extend([None] * (len(PREFIXE) - len(pair.prefixe)))
            pair.syn_a = 0
            for i in range(5):
                f = bytes.fromhex(p.stdout.readline())
                noter(i * 1000, 0, f)
                pair.entrer(f)
                rep = pair.sortir(float(i)) or b""
                if rep:
                    noter(i * 1000, 1, rep)
                print(rep.hex(), file=p.stdin, flush=True)
            for t in range(5000, 210000, 25):
                f = pair.sortir(t / 1000) or b""
                if f:
                    noter(t, 1, f)
                print(t // 1000, f.hex(), file=p.stdin, flush=True)
                while True:
                    ligne = p.stdout.readline().strip()
                    verifier(ligne, f"sortie interrompue à {t} ms simulées")
                    if ligne == ".":
                        break
                    if ligne == "fin":
                        verifier(p.wait(timeout=3) == 0, "fin du modèle")
                        tours = [pair.v4.tours] + [x.tours for x in pair.flux]
                        verifier(tours == [96, 240, 72, 64, 128] and pair.v4.fin
                                 and all(x.fin for x in pair.flux) and not pair.file
                                 and pair.ra == 5 and pair.essais == 2 and pair.concurrence
                                 and pair.reprise6 and pair.progres6 and pair.repris
                                 and pair.sonde_envoyee and pair.reutilise and pair.simultane
                                 and len(pair.pertes) == 4, "bilan en mémoire incomplet")
                        return dict(mode="tubes, horloges simulées DHCP puis RA et TCP",
                                    graine=graine.hex(), ms_ra_tcp_simulees=t, tours=tours,
                                    octets_v6=[x.octets for x in pair.flux],
                                    doublons_en_transit=pair.doublons, pertes_simulees=pair.pertes, trames_par_sens=comptes,
                                    sha256=empreinte.hexdigest())
                    f = bytes.fromhex(ligne)
                    noter(t, 0, f)
                    pair.entrer(f)
            raise ValueError("délai simulé")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    args = parser.parse_args()
    historique = Path(__file__).resolve().parents[2] / "docs/validation/v025-geometrie-ecam/ethernet.zip"
    with ZipFile(historique) as z:
        trames = json.loads(z.read("suite/controle.json"))["ovmf"]["pair"]
    texte = "".join({LOCAL:"tx",PEER:"rx"}[bytes.fromhex(f)[6:12]]+" "+f+"\n" for f in trames)
    compte = subprocess.check_output([args.executable.resolve(strict=True), "--historique"],
                                      input=texte, text=True)
    verifier(compte.strip()=="930", "filtrage de la capture historique")
    for i in range(3):
        graine = hashlib.sha256(f"NovaOS/flux/{i}".encode()).digest()
        print(json.dumps(essai(args.executable.resolve(strict=True), graine), sort_keys=True))
