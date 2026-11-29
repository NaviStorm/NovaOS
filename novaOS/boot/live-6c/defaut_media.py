"""Fixtures négatives sur le fichier privé neuf du banc, avant la création de QEMU."""
import hashlib
import mmap
import os
import struct
import zlib
from verifier5n import geometry

class Invalide:
    """Un média à géométrie refusée ne fournit aucune étendue au courtier."""
    def __init__(self, support, cas):
        self.f=support.f
        self.identite=support.identite
        self.slots=()
        fd=self.f.fileno()
        self.identite()
        if cas=="fat-corrompue":
            os.pwrite(fd,b"\0\0",support.part[0]+510)
        elif cas=="partition-absente":
            taille=os.fstat(fd).st_size
            for pos in (512,taille-512):
                hdr=bytearray(os.pread(fd,512,pos))
                off=struct.unpack_from("<Q",hdr,72)[0]*512
                tab=bytearray(os.pread(fd,128*128,off))
                tab[128:256]=bytes(128)
                struct.pack_into("<I",hdr,88,zlib.crc32(tab))
                struct.pack_into("<I",hdr,16,0)
                struct.pack_into("<I",hdr,16,zlib.crc32(hdr[:92]))
                if os.pwrite(fd,tab,off)!=len(tab) or os.pwrite(fd,hdr,pos)!=len(hdr):
                    raise OSError("Construction GPT incomplète")
        else:
            raise ValueError("Fixture inconnue")
        os.fsync(fd)
        with mmap.mmap(fd,0,access=mmap.ACCESS_READ) as data:
            try:
                geometry(data)
                support.lire_zones(data)
            except ValueError as erreur:
                self.motif=str(erreur)
            else:
                raise ValueError("Le lecteur a accepté la fixture invalide")
            self.empreinte=hashlib.sha256(data).digest()

    def controle(self):
        self.identite()
        with mmap.mmap(self.f.fileno(),0,access=mmap.ACCESS_READ) as data:
            if hashlib.sha256(data).digest()!=self.empreinte:
                raise ValueError("Média de refus modifié")
        return []
