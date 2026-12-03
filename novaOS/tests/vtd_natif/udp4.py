"""Pair indépendant du banc Intel 82574L. Relecture réseau en ordre big-endian."""
import struct
from icmp import STATION, PAIR, somme


def charge(trame, aller):
    src, dst = (STATION, PAIR) if aller else (PAIR, STATION)
    ip, udp = trame[14:34], trame[34:58]
    adresses = bytes([192, 0, 2, 1, 192, 0, 2, 2])
    if not aller:
        adresses = adresses[4:] + adresses[:4]
    ports = (42001, 43000) if aller else (43000, 42001)
    if (len(trame) != 60 or trame[:14] != dst + src + bytes.fromhex("0800")
        or ip[0] != 0x45 or ip[2:4] != bytes([0,44]) or not ip[8] or ip[9] != 17
        or int.from_bytes(ip[6:8], "big") & ~0x4000 or ip[12:20] != adresses or somme(ip)
        or udp[:6] != struct.pack(">HHH", *ports, 24) or udp[6:8] == bytes(2)
        or somme(adresses + bytes([0,17,0,24]) + udp) or trame[58:] != bytes(2)
        or not any(udp[8:])):
        raise ValueError("Datagramme UDP hors bail")
    return udp[8:]


def repondre(trame):
    charge(trame, True)
    retour = bytearray(trame)
    retour[:12] = STATION + PAIR
    retour[26:34] = trame[30:34] + trame[26:30]
    retour[34:38] = trame[36:38] + trame[34:36]
    # Les permutations de mots source/destination conservent les deux sommes.
    return bytes(retour)


def verifier_echange(capture):
    if len(capture) != 2 or charge(capture[0], True) != charge(capture[1], False):
        raise ValueError("Défi UDP différent entre TX et RX")
