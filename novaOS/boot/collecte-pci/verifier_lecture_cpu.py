# SPDX-License-Identifier: MIT
"""Relecture indépendante du témoin synthétique produit par le mappeur Rust."""
import hashlib
from pathlib import Path
import struct
import sys

from relire import HEADER, decoder, assembler
from test_retour import pages


def exiger(ok, message):
    if not ok:
        raise ValueError(message)


def verifier(brut):
    # Le canal conserve les mêmes octets, quel que soit l'ordre des pages.
    reconstruit = assembler(list(reversed(pages(brut))))
    exiger(reconstruit == brut, "Reconstruction")
    doc = decoder(reconstruit)
    lignes = doc["enregistrements"]
    b = lignes[0]
    preuve = b["lecture_cpu_seule"]
    exiger(doc["schema"] == "NovaOS/PCI/1+natif3" and not b["activation_autorisee"]
           and preuve["fenetres_fin_exclue"] == [[0xde000000, 0xdf100000],
                                                [0xc0000000, 0xd2000000]]
           and preuve["feuille"] == "0000:01:00.0", "Frontière du modèle")
    unites = [int(r["base"], 16) for r in lignes
              if r["type"] == "unite_native" and not r["indicateur"]]
    exiger(unites == [0xfed91000, 0xfed90000], "Lectures simulées")
    exiger(lignes[-1]["ecriture_physique_autorisee"] is False, "Droit USB")
    positions = {}
    p = 16
    while p < len(brut):
        k, _, _, n, rid = HEADER.unpack_from(brut, p)
        if k == 13:
            debut = p + HEADER.size
            longueur = struct.unpack_from("<H", brut, debut + 8)[0]
            for j in range(debut + 10 + longueur, debut + n, 6):
                o, = struct.unpack_from("<H", brut, j)
                positions[rid, o] = j
        p += HEADER.size + n
    # Reconstruire des pages avec un SHA valide. Le refus doit provenir
    # du contrat et non d'une empreinte cassée pendant le transport.
    erreurs = [
        (17, b"\x01"),  # retrait incertain
        (18, b"\x02"),  # tentative de faire accepter le mélange par v2
        (18, b"\x04"),
        (positions[8, 60]+2, struct.pack("<I", 8 << 16)),
        (positions[8, 32]+2, struct.pack("<I", 0xfed0de00)),
        (positions[8, 24]+2, struct.pack("<I", 0x020100)),
        (positions[256, 0x604]+2, struct.pack("<I", 0xfff10001)),
        (positions[256, 0x900], struct.pack("<H", 0x608)),
        (positions[256, 0x900]+2, struct.pack("<I", 0x6001001e)),
        (positions[256, 0x900]+2, struct.pack("<I", 0x10023)),  # DVSEC
        (positions[256, 0x900]+2, struct.pack("<I", 0x2001e)),  # L1 PM v2 inconnu
        (positions[256, 0x604]+2, struct.pack("<I", 0x0241ffff)),
    ]
    for offset, valeur in erreurs:
        faux = brut[:offset] + valeur + brut[offset+len(valeur):]
        try:
            decoder(assembler(pages(faux)))
        except ValueError:
            continue
        raise ValueError(f"Annexe contradictoire acceptée à {offset}")
    print("Simulation PEG | CPU 2/2 | veto DMA IRQ USB |", len(erreurs),
          "refus | SHA-256", hashlib.sha256(brut).hexdigest())


if __name__ == "__main__":
    verifier(Path(sys.argv[1]).read_bytes())
