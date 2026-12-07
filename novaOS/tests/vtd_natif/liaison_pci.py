# SPDX-License-Identifier: MIT
"""Liaison Ethernet isolée. Une perte ne livre rien au destinataire.
Le client IPv6 a sa propre horloge. Il ne répond pas au client IPv4.
La relecture recalcule les réponses depuis les octets, sans les codecs Rust.
"""
from collections import deque
from hashlib import sha256
import struct

from suite_ip import (DEBUT, LOCAL, PEER, addresses, bail, datagramme, ip, parse,
                      repondre, tcp, verifier)

PORT = 42102
MASQUE = (1 << 32) - 1
# T1, T2, durée utile. Le dernier bail couvre le silence de 120 s du tuple.
BAUX = [(2, 9, 12), (2, 8, 18), (160, 170, 180)]
PREFIXE = DEBUT[:6] + ("perdu4", "perdu6", "rebind4", "rebind6") + DEBUT[6:]


class Connexion:
    def __init__(self, v, numero):
        self.v = v
        self.numero = numero
        self.y = 0x47500000 + 100000 * (v + numero)
        self.x = None
        self.tours = 0
        self.fin = False

    def syn(self):
        return tcp(6, PORT, self.y, 0, 2)

    def charge(self):
        return bytes([self.tours + (0 if self.v == 4 else 96 + 32*self.numero)]) * 48

    def recevoir(self, f):
        v, port, seq, ack, flags, _, data = parse(f)
        verifier((v, port) == (self.v, PORT) and not self.fin, "tuple fermé ou étranger")
        if self.x is None:
            verifier(not data and (flags, ack) == ((2, 0) if v == 4 else (18, self.y+1)), "SYN")
            self.x = (seq+1) & MASQUE
            self.y += 1
            return tcp(v, PORT, self.y-1, self.x, 18) if v == 4 else tcp(
                v, PORT, self.y, self.x, 16, self.charge())
        verifier(seq == self.x, "séquence non contiguë")
        if flags == 17:
            verifier(not data and self.tours == 96 and ack == self.y+1, "FIN ou compte")
            self.fin = True
            return tcp(v, PORT, ack, seq+1, 16)
        verifier(flags in (16, 24), "drapeaux")
        if not data:
            avance = 1 if self.tours == 96 else 48 if v == 6 else 0
            verifier(ack in (self.y, self.y+avance), "ACK sans données")
            return None
        verifier(self.tours < 96 and data == self.charge() and
                 ack == self.y + (48 if v == 6 else 0), "contenu ou ACK du flux")
        self.x = (self.x + len(data)) & MASQUE
        self.tours += 1
        if v == 6:
            self.y += len(data)
        charge = data if v == 4 else (self.charge() if self.tours < 96 else b"")
        rep = tcp(v, PORT, self.y, self.x, 17 if self.tours == 96 else 16, charge)
        if v == 4:
            self.y += len(data)
        return rep


class CaptureLivraison:
    """Prise côté destinataire après le filtre de perte, avant le traitement."""
    def __init__(self, chemin):
        self.chemin=chemin
        with chemin.open("xb") as f:
            f.write(struct.pack("<IHHIIII",0xa1b2c3d4,2,4,0,0,65536,1))

    def __call__(self, trame):
        import time
        sec,us=divmod(time.time_ns()//1000,1000000)
        with self.chemin.open("ab") as f:
            f.write(struct.pack("<IIII",sec,us,len(trame),len(trame))+trame)


class Liaison:
    secours=False
    def __init__(self, capture=None):
        self.capture=capture
        self.file = deque()
        self.prochaine = 0
        self.syn_a = None
        self.sonde = None
        self.prefixe = []
        self.connexions = [Connexion(4, 0), Connexion(6, 0), Connexion(6, 1)]
        self.session = 0
        self.pertes = []
        self.perdu = None
        self.repris = False
        self.simultane = False
        self.final = False
        self.tx = 0
        self.livres = sha256()
        self.xid = {4: set(), 6: set()}

    def entree_bail(self, f, etape):
        v = int(etape[-1])
        a, b = addresses(v)
        src, dst, sp, dp, data = datagramme(f, v)
        rebind = etape.startswith("rebind")
        offre = etape.startswith("offre")
        initial = offre or etape.startswith("bail")
        attendu = (ip("fe80::5054:ff:fe12:3456"), ip("ff02::1:2"), 546, 547,
                    bytes.fromhex("333300010002"))
        if v == 4:
            diffusion = initial or rebind
            attendu = (bytes(4) if initial else a, bytes([255])*4 if diffusion else b,
                       68, 67, bytes([255])*6 if diffusion else PEER)
        verifier((src, dst, sp, dp, f[:6]) == attendu, "destination DHCP")
        xid = data[4:8] if v == 4 else data[1:4]
        if etape.startswith("bail"):
            verifier(self.xid[v] == {xid}, "attribution hors transaction")
        else:
            verifier(xid not in self.xid[v], "transaction DHCP réutilisée")
            self.xid[v].add(xid)
        if etape.startswith("perdu"):
            # Vérifier la trame sur le fil, sans appeler le serveur.
            if v == 4:
                from suite_ip import parse4
                o = parse4(data)
                verifier(data[12:16] == a and o[53] == b"\x03" and 54 not in o, "Renew4")
            else:
                from suite_ip import parse6
                verifier(data[0] == 5 and 2 in parse6(data[4:]), "Renew6")
            self.pertes.append(self.tx)
            return None
        self.livrer(f)
        return bail(v, data, offre, renouveler=not initial, rebind=rebind,
                    secours=self.secours and rebind,
                    durees=(195,210,220) if self.secours and rebind else BAUX[0 if initial else 2 if rebind else 1])

    def livrer(self, f):
        if self.capture:
            self.capture(f)
        self.livres.update(struct.pack("!I", len(f))+f)

    def entrer(self, f):
        verifier(f[6:12] == LOCAL, "MAC source")
        self.tx += 1
        i = len(self.prefixe)
        if i < len(PREFIXE):
            etape = PREFIXE[i]
            if i < 10:
                rep = self.entree_bail(f, etape)
            else:
                self.livrer(f)
                rep = repondre(f, self.prefixe[:6]+self.prefixe[10:])
            self.prefixe.append(f)
            if len(self.prefixe) == len(PREFIXE):
                self.syn_a = 0
        elif all(c.fin for c in self.connexions):
            verifier(not self.final, "trame après la dernière sonde")
            self.livrer(f)
            rep = repondre(f, [None]*DEBUT.index("dns4"))
            self.final = True
        else:
            v, port, _, _, _, _, data = parse(f)
            verifier(port == PORT, "port SDK")
            c = self.connexions[0 if v == 4 else 1+self.session]
            if v == 4 and data and self.perdu is None:
                self.perdu = parse(f)
                self.pertes.append(self.tx)
                return
            if v == 4 and data and not self.repris:
                verifier(parse(f) == self.perdu, "la retransmission diffère")
                self.repris = True
            if v == 6 and data and self.perdu and not self.repris:
                self.simultane = True
            self.livrer(f)
            rep = c.recevoir(f)
            if v == 6:
                self.syn_a = None
        if rep:
            self.file.append(rep)

    def sortir(self, t):
        if t < self.prochaine:
            return None
        self.prochaine = t + .035
        if self.file:
            f = self.file.popleft()
            if self.session == 0 and self.connexions[1].fin and not self.file:
                self.session = 1
                self.sonde = t+2
                self.syn_a = t+124
            return f
        if self.sonde is not None and t >= self.sonde:
            self.sonde = None
            return tcp(6, PORT, 0x11112222, 0, 2)
        if self.syn_a is not None and t >= self.syn_a:
            self.syn_a = t+1
            return self.connexions[1+self.session].syn()
        return None

    def bilan(self):
        verifier(self.simultane and self.repris and self.final and not self.file
                 and len(self.pertes) == 3 and all(c.fin for c in self.connexions), "liaison incomplète")
        return dict(pertes_tx_base_un=self.pertes, livres_sha256=self.livres.hexdigest(),
                    tx=self.tx, tours=[c.tours for c in self.connexions], pendant_perte=self.simultane)

def verifier_echange(frames, journal):
    # Deux observateurs. Les événements simultanés peuvent être entrelacés
    # différemment. Comparer chaque sens sans trier les octets ni les doublons.
    pair = [bytes.fromhex(h) for h in journal["pair"]]
    dates = journal["instants_ns"]
    verifier(len(frames) == len(pair) == len(dates) and dates == sorted(dates), "chronologie")
    for mac in (LOCAL, PEER):
        verifier([f for f in frames if f[6:12] == mac] ==
                 [f for f in pair if f[6:12] == mac], "désaccord PCAP par sens")
    verifier(all(f[6:12] in (LOCAL, PEER) for f in frames+pair), "source inconnue")
    if "graine" in journal["liaison"]:
        from liaison_longue import relire
        return relire(pair,dates,journal["liaison"])
    fil = Liaison()
    emissions = []
    fins = []
    reprises = []
    for f, ns in zip(pair, dates):
        if f[6:12] == LOCAL:
            emissions.append(ns)
            retransmis = fil.repris
            fil.entrer(f)
            if retransmis != fil.repris:
                delai = ns - emissions[fil.pertes[-1]-1]
        else:
            verifier(fil.sortir(ns/1e9) == f, "réponse ou minuterie du pair")
            if fil.session and f == fil.connexions[2].syn():
                # y évolue ensuite mais vaut encore l'ISN à l'émission.
                reprises.append(ns)
            if fil.session and not fins:
                fins.append(ns)
    verifier(fil.bilan() == journal["liaison"], "pertes ou empreinte des seules trames livrées")
    verifier(reprises and reprises[0]-fins[0] >= 120_000_000_000 and delai > 0, "silence TCP")
    return dict(duree_ms=(dates[-1]-dates[0])//1000000, retransmission_ms=delai//1000000,
                silence_ms=(reprises[0]-fins[0])//1000000, trames=len(frames), **fil.bilan())
