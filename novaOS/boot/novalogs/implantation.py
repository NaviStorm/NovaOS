"""Plan de fichiers et validation indépendante d'une image ordinaire, sans écriture."""
import sys
from pathlib import Path

from lecture import CAPACITES
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "diagnostic-5n"))
from support import LOG, PART, S, SLOTS, volume, require, gpt
from verifier5n import geometry, fat_extents

NOMS_FAT = [
    (b"RAPPOR~1JSN", "RAPPORT.JSON"),
    (b"JOURNAL TXT", None),
    (b"COLLECTEBIN", None),
    (b"MANIFE~1JSN", "MANIFEST.JSON"),
    (b"SHA256~1   ", "SHA256SUMS"),
]
PROFIL = tuple((court, long, n // S) for (court, long), n in zip(NOMS_FAT, CAPACITES.values()))


def creer():
    return volume(LOG, "NOVALOGS", journaux=PROFIL)


def verifier(data):
    partitions = geometry(data)
    # Vérifier aussi les identifiants, les deux CRC, MBR et les champs réservés.
    for lba, attendu in gpt(len(data) // S).items():
        require(data[lba*S:lba*S+len(attendu)] == attendu, "Identité ou géométrie GPT")
    part = partitions["NOVALOGS"]
    require(part == (LOG * S, PART * S), "Bornes NOVALOGS")
    metadata, slots = creer()
    for lba, attendu in metadata.items():
        require(data[lba*S:lba*S+len(attendu)] == attendu, "Métadonnées FAT inattendues")
    observes = fat_extents(data, part, "NOVALOGS")
    attendus = {f"BOOT{i:04d}/{nom}": zone for i, zones in enumerate(slots, 1)
                for nom, zone in zip(CAPACITES, zones)}
    require(observes == attendus and len(slots) == SLOTS, "Fichiers ou étendues divergents")
    return slots
