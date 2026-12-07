"""Bail du banc sur un fichier ordinaire neuf. Aucune ouverture de périphérique."""
from contextlib import ExitStack
from hashlib import sha256
import fcntl
import mmap
import os
from pathlib import Path
import secrets

from collecte import BOOT
from image import admettre
from image5o import etendues, lecteur
from support import LOG, S, require, volume
from verifier5n import fat_files, geometry
from journaux import history, pad, read_at, sums, sync


def empreinte_fixe(f, zones):
    """Inclut les deux GPT, toute l'ESP, les FAT et chaque octet hors réservations."""
    h = sha256()
    taille = os.fstat(f.fileno()).st_size
    with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as image, memoryview(image) as v:
        debut = 0
        for pos, n in sorted(p for slot in zones for p in slot):
            require(debut <= pos < pos + n <= taille and pos % S == n % S == 0, "Bornes")
            h.update(v[debut:pos])
            debut = pos + n
        h.update(v[debut:])
    return h.hexdigest()


def controle_fat(f, slots):
    with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as image:
        part = geometry(image)["NOVALOGS"]
        fichiers = fat_files(image, part, "NOVALOGS")
        require(len(fichiers) == 3 * len(slots), "Inventaire FAT")
        for i, slot in enumerate(slots, 1):
            for nom, (p, n) in zip(("rapport.json", "JOURNAL.TXT", "VALIDES.SHA"), slot):
                require(part[0] <= p < p+n <= sum(part) and
                        fichiers[f"BOOT{i:04d}/{nom}"] == image[p:p+n], "Association FAT/zone")


class Support:
    def __init__(self, dossier, source, sha_image):
        self.pile = ExitStack()
        self.slots = volume(LOG, "NOVALOGS")[1]
        dossier.mkdir(mode=0o700)
        self.path = dossier / "media.img"
        try:
            admettre(source, sha_image)
            with lecteur(source) as src:
                self.f = self.pile.enter_context(self.path.open("x+b", buffering=0))
                os.fchmod(self.f.fileno(), 0o600)
                fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                taille = os.fstat(src.fileno()).st_size
                self.f.truncate(taille)
                for a, z in etendues(src.fileno(), taille):
                    for p in range(a, z, 1 << 20):
                        data = os.pread(src.fileno(), min(z-p, 1 << 20), p)
                        require(len(data) == min(z-p, 1 << 20) and
                                os.pwrite(self.f.fileno(), data, p) == len(data), "Copie incomplète")
                sync(self.f)
                admettre(self.path, sha_image)
            self.fixe = empreinte_fixe(self.f, self.slots)
            self.ro = self.pile.enter_context(lecteur(self.path))
            self.identite()
            controle_fat(self.f, self.slots)
        except BaseException:
            self.pile.close()
            raise

    def identite(self):
        st = os.fstat(self.f.fileno())
        require(st.st_nlink == 1 and st.st_uid == os.getuid() and
                os.path.samestat(st, self.path.lstat()) and
                os.path.samestat(st, os.fstat(self.ro.fileno())), "Incarnation perdue")

    def controle(self):
        self.identite()
        require(empreinte_fixe(self.f, self.slots) == self.fixe, "Secteurs hors réservation modifiés")
        controle_fat(self.f, self.slots)
        return history(self.f, self.slots)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.pile.close()


def texte_secteur(rapport, i):
    """Deux points persistables indépendamment dans les deux secteurs texte historiques."""
    debut = i == 0
    etape = "avant ordonnanceur" if debut else ("arret" if rapport["complet"] else "derniere observation")
    etat = "incomplet" if debut else rapport["verdict"]
    lignes = [f"NovaOS journal/6c.1 {rapport['demarrage']} {i+1}/2", f"{etape} | {etat}",
              f"Image {rapport['image_sha256']}", f"Noyau {rapport['version_sources']} x86_64",
              f"Pages libres init {rapport['pages_libres']}"]
    if not debut:
        lignes += [f"CPU {rapport['cpu']} | masques {rapport['masques']}",
                   f"Etapes SMP {rapport['etapes_smp']}", f"APIC {rapport['horloge']['mode']} | {rapport['horloge']['source']}"]
    contenu = ("\n".join(lignes) + "\n").encode("ascii")
    return pad(contenu + b"sha256 " + sha256(contenu).hexdigest().encode(), S)


def secteur_valide(data):
    if len(data) != S:
        return False
    contenu, sep, checksum = data.rstrip(b" \n").rpartition(b"\nsha256 ")
    return bool(sep) and checksum == sha256(contenu+b"\n").hexdigest().encode()


def ecrire(f, zone, relatif, data):
    p, n = zone
    require(relatif >= 0 and relatif % S == 0 and len(data) > 0 and len(data) % S == 0 and
            relatif + len(data) <= n, "Écriture hors zone")
    require(os.pwrite(f.fileno(), data, p+relatif) == len(data), "Écriture courte")
    sync(f)
    require(os.pread(f.fileno(), len(data), p+relatif) == data, "Relecture après FLUSH")


def export_arrete(media, precedent, rapport, *, coupure=0):
    """Interne au banc. L'appelant a encore son fd et a attendu la fin de QEMU."""
    import json
    require(media.controle() == precedent, "Historique divergent")
    cible = next((i for i, r in enumerate(precedent) if r[0] == "libre"), None)
    require(cible is not None, "NOVALOGS saturée")
    data, texte, sceau = media.slots[cible]
    a = pad(json.dumps(rapport, ensure_ascii=True, separators=(",", ":")).encode(), data[1])
    t = [texte_secteur(rapport, i) for i in (0, 1)]
    b = b"".join(t)
    require(len(b) == texte[1], "Géométrie du journal texte")
    sc = pad(sums(a, b), sceau[1])
    for numero, (zone, off, payload) in enumerate(((texte, 0, t[0]), (texte, S, t[1]),
                                                 (data, 0, a), (sceau, 0, sc)), 1):
        media.identite()
        ecrire(media.f, zone, off, payload)
        if numero == coupure:
            raise InterruptedError("Coupure du processus exporteur après FLUSH")
    fin = media.controle()
    require(fin[cible][0] == "valide" and all(fin[i] == old for i, old in enumerate(precedent)
                                                if i != cible), "Journal antérieur modifié")
    return cible


def nouvel_id():
    return secrets.token_hex(16)
