"""Refus de GPT ou FAT divergentes sur une vue privée du fichier image du banc."""
import argparse
import hashlib
import mmap
import os
from pathlib import Path
import stat
import struct
import zlib

from implantation import verifier, geometry, S


def verifier_anomalies(path):
    if path != path.resolve(strict=True) or not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Fichier ordinaire requis")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f, mmap.mmap(fd, 0, access=mmap.ACCESS_COPY) as data:
        zones = verifier(data)
        origine = hashlib.sha256(data).digest()
        part, _ = geometry(data)["NOVALOGS"]
        reserve = int.from_bytes(data[part+14:part+16], "little")
        longueur_fat = int.from_bytes(data[part+36:part+40], "little")
        cas = {"CRC de la table des partitions": 2*S + 128 + 56,
               "GPT secondaire": len(data)-S + 16,
               "signature secteur FAT32": part + 510,
               "FAT première copie": part + reserve*S + 12,
               "FAT deuxième copie": part + (reserve+longueur_fat)*S + 12}
        for nom, adresse in cas.items():
            precedent = data[adresse]
            data[adresse] ^= 0x80
            try:
                verifier(data)
            except ValueError:
                print(nom, "refus")
            else:
                raise AssertionError(nom)
            finally:
                data[adresse] = precedent
        if hashlib.sha256(data).digest() != origine or verifier(data) != zones:
            raise AssertionError("Vue initiale différente")
        # Retirer réellement la seconde partition en conservant des CRC cohérents.
        for header in (S, len(data) - S):
            lba, entrees, taille = struct.unpack_from("<QII", data, header+72)
            table = lba*S
            data[table+taille:table+2*taille] = bytes(taille)
            struct.pack_into("<I", data, header+88, zlib.crc32(data[table:table+entrees*taille]))
            struct.pack_into("<I", data, header+16, 0)
            struct.pack_into("<I", data, header+16, zlib.crc32(data[header:header+92]))
        try:
            verifier(data)
        except ValueError as exc:
            if str(exc) != "Partition ambiguë":
                raise
            print("NOVALOGS absente, GPT cohérente", "refus")
        else:
            raise AssertionError("Partition absente admise")
    return len(cas) + 1


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("image", type=Path)
    print(verifier_anomalies(cli.parse_args().image.resolve(strict=True)), "anomalies refusées")
