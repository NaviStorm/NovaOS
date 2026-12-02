"""Support ordinaire jetable du superviseur Q35. Aucun accès bloc générique côté producteur."""
from hashlib import sha256
import errno
import mmap
import os
from pathlib import Path
import sys
import time

from implantation import verifier
from lecture import CAPACITES, moderne, exiger
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "live-6c"))
from media_borne import Fichier, MediaBorne


class Media(Fichier):
    def lire_zones(self, data):
        return verifier(data)

    def controle(self):
        self.identite()
        with mmap.mmap(self.f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            exiger(self.lire_zones(data) == self.slots and self.hors_zones(data) == self.fixe,
                   "NOVAOS, GPT, FAT ou espace hors BOOT modifié")
            resultat = []
            sessions = set()
            for i, zones in enumerate(self.slots, 1):
                blocs = {n: data[p:p+t] for n, (p,t) in zip(CAPACITES, zones)}
                if any(blocs["SHA256SUMS"]):
                    doc, _ = moderne(f"BOOT{i:04d}", blocs)
                    exiger(doc["session"] not in sessions, "Session déjà présente sur le support")
                    sessions.add(doc["session"])
                    etat = "valide"
                else:
                    etat = "interrompu" if any(any(b) for b in blocs.values()) else "libre"
                h = sha256()
                for b in blocs.values():
                    h.update(b)
                resultat.append((etat, h.hexdigest()))
            self.sessions = sessions
            return resultat


class Serveur(MediaBorne):
    """Chaque WRITE doit être suivi d'un FLUSH et d'un READ exact avant le WRITE suivant."""
    def __init__(self, media, dossier):
        super().__init__(media, dossier)
        self.attente = None

    def synchroniser(self, fd):
        os.fsync(fd)

    def reserver(self):
        with self.verrou:
            exiger(self.etat == "ferme", "Bail déjà utilisé")
            self.avant = self.media.controle()
            self.slot = next((i for i,(etat,_) in enumerate(self.avant) if etat == "libre"), None)
            exiger(self.slot is not None, "NOVALOGS pleine")
            self.zones = self.media.slots[self.slot]
            self.etat = "reserve"
            self.role = -1
            self.suivant = None
            self.attente = None
            self.relues = []
            return self.slot, self.zones

    def admettre(self, epoch, deadline):
        with self.verrou:
            exiger(self.etat == "reserve" and len(epoch) == 16 and any(epoch)
                   and time.monotonic() < deadline and self.media.controle() == self.avant
                   and epoch.hex() not in self.media.sessions, "Bail absent, périmé ou déjà utilisé")
            self.epoque = bytes(epoch)
            self.deadline = deadline
            self.etat = "actif"

    def traiter(self, op, pos, n, data):
        with self.verrou:
            try:
                self.media.identite()
            except (OSError, ValueError):
                return self.refuser(pos, n)
            fd = self.media.f.fileno()
            taille = os.fstat(fd).st_size
            if op not in (0, 1, 3):
                return errno.ENOTSUP, b""
            if op == 3:
                if n or pos:
                    return errno.EINVAL, b""
                if self.dirty:
                    if self.etat != "actif" or time.monotonic() >= self.deadline:
                        return self.refuser(pos,n)
                    self.etat = "incertain"
                    try:
                        self.synchroniser(fd)
                    except OSError:
                        return self.refuser(pos, n)
                    self.fsync += 1
                    self.dirty = False
                    self.etat = "actif"
                return 0, b""
            if not (0 < n <= 4<<20 and pos % 512 == n % 512 == 0 and 0 <= pos <= taille-n):
                return self.refuser(pos,n)
            if op == 0:
                # Avant la remise le firmware charge l'ESP. Après réservation,
                # le seul READ permis est la relecture exacte du WRITE synchronisé.
                firmware = self.etat == "ferme"
                if not firmware and not (self.etat == "actif" and not self.dirty
                        and time.monotonic() < self.deadline and self.attente
                        and self.attente[:2] == (pos, n)):
                    return self.refuser(pos, n)
                try:
                    bloc = os.pread(fd, n, pos)
                except OSError:
                    return self.refuser(pos, n)
                if len(bloc) != n:
                    return self.refuser(pos, n)
                if not firmware:
                    if sha256(bloc).digest() != self.attente[2]:
                        return self.refuser(pos, n)
                    self.relues.append((pos // 512, n // 512))
                    self.attente = None
                return 0, bloc
            if (self.etat != "actif" or time.monotonic() >= self.deadline or
                    self.attente is not None or self.dirty or n > 2048 or len(data) != n):
                return self.refuser(pos,n)
            role = next((i for i,(p,t) in enumerate(self.zones) if p <= pos <= p+t-n), None)
            if role is None:
                return self.refuser(pos,n)
            nouvelle = role == self.role + 1 and pos == self.zones[role][0]
            suite = role == self.role and pos == self.suivant
            if not (nouvelle or suite) or (role >= 3 and n != self.zones[role][1]):
                return self.refuser(pos,n)
            if role == 4:
                blocs = {nom: os.pread(fd,t,p) for nom,(p,t) in zip(CAPACITES,self.zones)}
                blocs["SHA256SUMS"] = data
                try:
                    doc,_ = moderne(f"BOOT{self.slot+1:04d}",blocs)
                    exiger(doc.get("session") == self.epoque.hex(), "Autre démarrage")
                except (ValueError, KeyError, RecursionError):
                    return self.refuser(pos,n)
            self.etat = "incertain"
            if os.pwrite(fd,data,pos) != n:
                return errno.EIO, b""
            self.role = role
            self.suivant = pos+n
            self.attente = (pos,n,sha256(data).digest())
            self.ecritures.append((pos//512,n//512))
            self.dirty = True
            self.etat = "actif"
            return 0, b""

    def refuser(self, pos, n):
        self.refus.append((pos,n))
        self.etat = "quarantaine"
        return errno.EROFS, b""
