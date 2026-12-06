# SPDX-License-Identifier: MIT
"""Oracle hors ligne. Aucun accès réseau. Offline only, no packet injection."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct


def exiger(ok, cause):
    if not ok:
        raise ValueError(cause)


def trame(dst, src, defi, sens):
    # 60 octets hors FCS. Le sens et le défi empêchent de compter un retour local.
    prefixe = dst + src + b"\x88\xb5NV25" + defi + bytes([sens])
    return prefixe + sha256(prefixe).digest()[:60-len(prefixe)]


def verifier(f, station, pair, defi, tx, rx):
    exiger(len(defi) == 16 and any(defi), "défi")
    exiger(station != pair and all(len(m) == 6 and any(m) and not m[0] & 1
                                   for m in (station, pair)), "MAC")
    attendues = [trame(pair, station, defi, 1), trame(station, pair, defi, 2)]
    exiger([sha256(t).hexdigest() for t in attendues] == [tx, rx], "empreintes invité")
    magic = f.read(4)
    ordre = {bytes.fromhex(k): v for k, v in [
        ("d4c3b2a1", "<"), ("4d3cb2a1", "<"), ("a1b2c3d4", ">"), ("a1b23c4d", ">")
    ]}.get(magic)
    exiger(ordre, "PCAP classique requis")
    def lire(n):
        data = f.read(n)
        exiger(len(data) == n, "capture tronquée")
        return data
    major, minor, _, _, snap, link = struct.unpack(ordre+"HHIIII", lire(20))
    exiger((major,minor,link) == (2,4,1) and snap >= 60, "Ethernet sans FCS")
    temps = []
    for attendu in attendues:
        s, sub, cap, taille = struct.unpack(ordre+"IIII", lire(16))
        exiger(cap == taille == 60 and lire(cap) == attendu, "sens, taille ou contenu")
        exiger(sub < (10**9 if magic in (bytes.fromhex("4d3cb2a1"),bytes.fromhex("a1b23c4d")) else 10**6), "horloge")
        temps.append((s,sub))
    exiger(temps[0] <= temps[1] and not f.read(1), "ordre ou trafic supplémentaire")
    return dict(tx=tx, rx=rx, octets_par_sens=60, horodatages_pair=temps, resolution=magic.hex())


def corroborer(capture, defi, bilan):
    """Même convention pour les deux pilotes. Compteurs absolus par bail.
    Une perte de capture, une saturation ou un changement de bail invalide le bilan.
    Les observations de confinement restent à contrôler indépendamment.
    """
    exiger(type(bilan) is dict and set(bilan) == {"version", "defi", "station", "pair"}
           and type(bilan["version"]) is int and bilan["version"] == 1
           and bilan["defi"] == defi.hex(), "version ou défi du bilan")
    for cote, tx, rx in (("station","tx","rx"), ("pair","rx","tx")):
        b = bilan[cote]
        exiger(type(b) is dict and set(b) == {"tx","rx","avant","apres","ferme"}
               and b["tx"] == capture[tx] and b["rx"] == capture[rx], "empreintes "+cote)
        etats = [b[k] for k in ("avant","apres","ferme")]
        for e in etats:
            exiger(type(e) is dict and set(e) == {"bail","tx","rx","pertes","erreurs"}
                   and all(type(v) is int and 0 <= v < 2**64 for v in e.values())
                   and e["bail"] > 0 and e["pertes"] == e["erreurs"] == 0, "compteurs "+cote)
        a, z, ferme = etats
        exiger(z == dict(a, tx=a["tx"]+1, rx=a["rx"]+1) and ferme == z,
               "continuité, deltas ou trafic après retrait "+cote)
    return dict(capture, compteurs_corrobores=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pcap", type=Path)
    for k in ("station", "pair", "defi", "sha_tx", "sha_rx"):
        p.add_argument(k)
    p.add_argument("--bilan", type=Path, help="Compteurs des deux extrémités et silence après retrait")
    a = p.parse_args()
    with a.pcap.open("rb") as f:
        resultat = verifier(f, bytes.fromhex(a.station), bytes.fromhex(a.pair),
                                  bytes.fromhex(a.defi), a.sha_tx, a.sha_rx)
    if a.bilan:
        resultat = corroborer(resultat, bytes.fromhex(a.defi), json.loads(a.bilan.read_bytes()))
    else:
        resultat["compteurs_corrobores"] = False
    print(json.dumps(resultat))
