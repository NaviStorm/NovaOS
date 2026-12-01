"""Pair IPv4 indépendant sur le socketpair Q35 et relecture hors VM du PCAP."""
import struct

STATION = bytes.fromhex("525400123456")
PAIR = bytes.fromhex("024e56000001")

def somme(buf):
    mots = struct.unpack(f">{len(buf)//2}H", buf)
    n = sum(mots)
    while n > 65535:
        n = (n >> 16) + (n & 65535)
    return 65535 ^ n

def lire(trame, demande):
    src, dst = (STATION, PAIR) if demande else (PAIR, STATION)
    ip = trame[14:34]
    icmp = trame[34:58]
    adresses = bytes([192,0,2,1,192,0,2,2])
    if not demande:
        adresses = adresses[4:] + adresses[:4]
    if (len(trame) != 60 or trame[:14] != dst + src + b"\x08\x00"
        or trame[58:] != bytes(2) or ip[0] != 0x45 or ip[2:4] != b"\x00\x2c"
        or int.from_bytes(ip[6:8],"big") & ~0x4000 or not ip[8] or ip[9] != 1
        or ip[12:20] != adresses or somme(ip) or somme(icmp)
        or icmp[:2] != bytes([8 if demande else 0,0]) or icmp[4:8] != b"NV\x00\x01"
        or not any(icmp[8:])):
        raise ValueError("Trame ICMP hors contrat")
    return icmp[8:]

def repondre(trame):
    lire(trame, True)
    retour = bytearray(trame)
    retour[:12] = STATION + PAIR
    retour[26:34] = trame[30:34] + trame[26:30]
    retour[34:38] = bytes(4)
    retour[36:38] = somme(retour[34:58]).to_bytes(2, "big")
    return bytes(retour)

def verifier_echange(capture):
    if len(capture) != 2 or lire(capture[0],True) != lire(capture[1],False):
        raise ValueError("Réponse ICMP non associée au démarrage")
