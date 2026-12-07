"""Backend NBD local du seul média synthétique du banc. Aucun périphérique hôte."""
import errno
import os
import socket
import struct
import threading
import time

import fcntl
import hashlib
import mmap
from support import S, require
from verifier5n import geometry, fat_extents
from journaux import history


class Fichier:
    """Le banc crée lui-même un fichier neuf et garde son descripteur jusqu'à la fin de QEMU."""
    def __init__(self, path, data, stack):
        self.path=path
        self.f=stack.enter_context(path.open("x+b",buffering=0))
        os.fchmod(self.f.fileno(),0o600)
        fcntl.flock(self.f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        fd=self.f.fileno()
        os.ftruncate(fd,len(data))
        pas=1<<20
        zeros=bytes(pas)
        for pos in range(0,len(data),pas):
            bloc=data[pos:pos+pas]
            if bloc!=zeros[:len(bloc)]:
                require(os.pwrite(fd,bloc,pos)==len(bloc),"Copie USB courte")
        os.fsync(fd)
        with mmap.mmap(fd,0,access=mmap.ACCESS_READ) as copie:
            require(hashlib.sha256(copie).digest()==hashlib.sha256(data).digest(),"Copie USB divergente")
        self.part=geometry(data)["NOVALOGS"]
        self.slots=self.lire_zones(data)
        self.fixe=self.hors_zones(data)
        self.identite()

    def lire_zones(self, data):
        ext=fat_extents(data,self.part,"NOVALOGS")
        dossiers=sorted({p.split("/")[0] for p in ext})
        noms=("rapport.json","JOURNAL.TXT","VALIDES.SHA")
        require(set(ext)=={d+"/"+n for d in dossiers for n in noms},"Inventaire NOVALOGS")
        return [[ext[d+"/"+n] for n in noms] for d in dossiers]

    def hors_zones(self, data):
        h=hashlib.sha256()
        p=0
        for a,n in sorted(z for slot in self.slots for z in slot):
            require(p<=a<a+n<=len(data),"Étendues NOVALOGS en conflit")
            h.update(memoryview(data)[p:a]); p=a+n
        h.update(memoryview(data)[p:])
        return h.digest()

    def identite(self):
        s=os.fstat(self.f.fileno())
        require(s.st_nlink==1 and s.st_uid==os.getuid() and os.path.samestat(s,self.path.lstat()),"Fichier retiré ou substitué")

    def controle(self):
        self.identite()
        with mmap.mmap(self.f.fileno(),0,access=mmap.ACCESS_READ) as data:
            require(geometry(data)["NOVALOGS"]==self.part and self.lire_zones(data)==self.slots and self.hors_zones(data)==self.fixe,
                    "GPT, NOVAOS ou métadonnées FAT modifiées")
        return history(self.f,self.slots)

MAGIC = 0x49484156454F5054
REP = 0x3E889045565A9
MAXIMUM = 4 << 20


class MediaBorne:
    def __init__(self, support, dossier, coupure=False):
        self.media = support
        self.coupure = coupure
        self.en_vol = threading.Event()
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.bind(str(dossier / "novalogs.sock"))
        self.socket.listen(1)
        self.socket.settimeout(1)
        self.verrou = threading.Lock()
        self.stop = threading.Event()
        self.connection = None
        self.etat = "ferme"
        self.ecritures = []
        self.refus = []
        self.erreur = None
        self.index = 0
        self.zones = []
        self.dirty = False
        self.fsync = 0
        self.deadline = 0
        self.thread = threading.Thread(target=self.servir, name="NOVALOGS", daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        if self.connection is not None:
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        self.socket.close()
        self.thread.join(timeout=3)
        require(not self.thread.is_alive(), "Serveur de média encore actif")
        if self.erreur and not exc[0]:
            raise RuntimeError(self.erreur)

    def reserver(self):
        with self.verrou:
            require(self.etat == "ferme", "Réservation déjà consommée")
            etats = self.media.controle()
            index = next((i for i,s in enumerate(etats) if s[0]=="libre"),None)
            require(index is not None,"NOVALOGS saturée")
            rapport, texte, sceau = self.media.slots[index]
            require((rapport[1],texte[1],sceau[1])==(4*S,2*S,S),"Géométrie inconnue")
            self.zones=[(texte[0],S),(texte[0]+S,S),rapport,sceau]
            self.etat="reserve"
            self.avant=etats
            self.slot=index
            return index, (rapport,texte,sceau)

    def admettre(self, epoch, deadline):
        with self.verrou:
            require(self.etat=="reserve" and time.monotonic()<deadline and len(epoch)==16 and
                    self.media.controle()==self.avant,"Bail incomplet")
            self.etat="actif"
            self.epoque=bytes(epoch)
            self.deadline=deadline

    def revoquer(self):
        with self.verrou:
            self.etat="quarantaine"

    def traiter(self, op, pos, n, data):
        if self.coupure and op == 1 and self.index == 1 and self.zones[1] == (pos,n):
            # Garder la deuxième commande pendante jusqu'à la destruction de la VM.
            self.en_vol.set()
            if not self.stop.wait(60):
                raise TimeoutError("La VM ne s'est pas arrêtée pendant l'E/S")
            return errno.EIO,b""
        # Ce verrou couvre l'identité du fichier, la décision, l'E/S et le retrait.
        with self.verrou:
            self.media.identite()
            fd=self.media.f.fileno()
            if op==3:  # FLUSH, y compris la fermeture d'un client en lecture seule.
                if pos or n: return errno.EINVAL,b""
                if self.dirty:
                    os.fsync(fd)
                    self.dirty=False
                    self.fsync+=1
                return 0,b""
            if not n or n>MAXIMUM or pos%S or n%S or pos+n>os.fstat(fd).st_size:
                return errno.EINVAL,b""
            if op==0:
                bloc=os.pread(fd,n,pos)
                return (0,bloc) if len(bloc)==n else (errno.EIO,b"")
            if op!=1:
                return errno.ENOTSUP,b""
            if self.etat!="actif" or time.monotonic()>=self.deadline or self.dirty or self.index>=len(self.zones) or self.zones[self.index]!=(pos,n) or len(data)!=n:
                self.refus.append((pos,n))
                self.etat="quarantaine"
                return errno.EROFS,b""
            # Consommer avant pwrite. Une erreur ou une écriture courte condamne la zone.
            self.index+=1
            self.etat="incertain"
            if os.pwrite(fd,data,pos)!=n:
                return errno.EIO,b""
            self.dirty=True
            self.ecritures.append((pos//S,n//S))
            self.etat="actif"
            return 0,b""

    def servir(self):
        try:
            while not self.stop.is_set():
                try:
                    c,_=self.socket.accept()
                    break
                except TimeoutError:
                    continue
            else:
                return
            with c, c.makefile("rb",buffering=0) as stream:
                self.connection=c
                def lire(n):
                    buf=bytearray()
                    while len(buf)<n:
                        part=stream.read(n-len(buf))
                        if not part: raise EOFError
                        buf.extend(part)
                    return bytes(buf)
                def reply(opt,typ,body=b""):
                    c.sendall(struct.pack(">QIII",REP,opt,typ,len(body))+body)
                taille=os.fstat(self.media.f.fileno()).st_size
                flags=1|4  # HAS_FLAGS, SEND_FLUSH.
                c.sendall(b"NBDMAGIC"+struct.pack(">QH",MAGIC,3))
                client,=struct.unpack(">I",lire(4))
                require(client & 1 and not client & ~3,"Négociation NBD")
                while True:
                    magic,opt,n=struct.unpack(">QII",lire(16))
                    require(magic==MAGIC and n<=4096,"Option NBD hors bornes")
                    body=lire(n)
                    if opt==1 and not body:
                        c.sendall(struct.pack(">QH",taille,flags)+(b"" if client&2 else bytes(124)))
                        break
                    if opt in (6,7):
                        require(len(body)>=6 and body[:4]==bytes(4),"Nom d'export inconnu")
                        reply(opt,3,struct.pack(">HQH",0,taille,flags))
                        reply(opt,3,struct.pack(">HIII",3,S,4096,MAXIMUM))
                        reply(opt,1)
                        if opt==7:break
                    elif opt==2:
                        reply(opt,1)
                        return
                    else:
                        reply(opt,0x80000001)
                while not self.stop.is_set():
                    magic,options,op,handle,pos,n=struct.unpack(">IHHQQI",lire(28))
                    require(magic==0x25609513 and n<=MAXIMUM,"Requête NBD invalide")
                    if op==2:return
                    data=lire(n) if op==1 else b""
                    code,out=(errno.ENOTSUP,b"") if options else self.traiter(op,pos,n,data)
                    c.sendall(struct.pack(">IIQ",0x67446698,code,handle)+out)
        except (EOFError, OSError) as ex:
            if not self.stop.is_set() and not isinstance(ex,EOFError):
                self.erreur=type(ex).__name__
        except Exception as ex:
            self.erreur=str(ex)
        finally:
            self.revoquer()
