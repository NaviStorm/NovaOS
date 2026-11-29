"""Refus du backend de laboratoire et du reçu en utilisant uniquement des données publiques."""
from contextlib import ExitStack
import errno
import os
from pathlib import Path
import tempfile
import time
import unittest
import zipfile

from contrelecture_6c import BOOT, PUBLIC, signe
from recu import Session, decoder
from media_borne import Fichier, MediaBorne


class Limites(unittest.TestCase):
    archive=BOOT.parents[0]/"docs/validation/live-noyau-6c/qualification-native.zip"

    def test_contextes_signes(self):
        with zipfile.ZipFile(self.archive) as z, tempfile.TemporaryDirectory() as d:
            class Publique:
                def verify(self,sig,body):
                    if not signe(body+sig,PUBLIC,Path(d)):
                        raise ValueError("Signature incorrecte")
            pk=Publique()
            blob=z.read("cpu-1/recu6c.bin")
            faits,droits=decoder(blob,pk)
            def session():
                return Session(faits["vm"],faits["boot"],faits["media"],faits["defi"],10,delivre=True)
            tick=droits["defi_tsc"]
            for champ in ("vm","boot","media","defi"):
                with self.subTest(champ=champ):
                    s=session()
                    setattr(s,champ,bytes(32))
                    with self.assertRaises(ValueError): s.prendre(blob,pk,faits,droits,tick,1)
            for champ in ("lun","rid","port","generation","gpa_tx","log_lba","sceau"):
                with self.subTest(droit=champ):
                    with self.assertRaises(ValueError):
                        session().prendre(blob,pk,faits,droits|{champ:droits[champ]+1},tick,1)
            for t,maintenant in ((tick-1,1),(droits["expiration_tsc"],1),(tick,10)):
                with self.assertRaises(ValueError): session().prendre(blob,pk,faits,droits,t,maintenant)
            for data in (z.read("cpu-1/contrat.bin"), blob[:-1],bytes(len(blob)),blob[:-1]+bytes([blob[-1]^1])):
                with self.assertRaises(ValueError): decoder(data,pk)
            s=session()
            s.retrait()
            with self.assertRaises(ValueError): s.prendre(blob,pk,faits,droits,tick,1)

    def test_serveur_borne(self):
        # Le client de test ne reçoit jamais d'adresse de média physique.
        with ExitStack() as stack:
            d=Path(stack.enter_context(tempfile.TemporaryDirectory()))
            f=stack.enter_context((d/"media").open("x+b",buffering=0))
            f.truncate(8192)
            support=object.__new__(Fichier)
            support.f=f
            support.path=d/"media"
            b=MediaBorne(support,d)
            stack.callback(b.socket.close)
            b.zones=[(4096,512),(4608,512)]
            for pos,n in ((0,512),(512,512),(4096,1024),(4097,512),(8192,512),(4096,511)):
                with self.subTest(pos=pos,n=n):
                    b.etat="actif"
                    b.deadline=time.monotonic()+60
                    self.assertNotEqual(b.traiter(1,pos,n,b"X"*n)[0],0)
                    self.assertFalse(b.ecritures)
            self.assertEqual(os.pread(f.fileno(),8192,0),bytes(8192))
            for etat in ("ferme","reserve","incertain","quarantaine"):
                b.etat=etat
                self.assertEqual(b.traiter(1,4096,512,bytes(512))[0],errno.EROFS)
            b.etat="actif"
            b.deadline=time.monotonic()-1
            self.assertEqual(b.traiter(1,4096,512,bytes(512))[0],errno.EROFS)
            b.etat="actif"
            b.deadline=time.monotonic()+60
            self.assertEqual(b.traiter(1,4096,512,b"X"*512)[0],0)
            self.assertEqual(b.traiter(1,4608,512,b"Y"*512)[0],errno.EROFS)
            self.assertEqual(b.traiter(3,0,0,b"")[0],0)
            self.assertEqual(b.traiter(1,4096,512,b"X"*512)[0],errno.EROFS)
            self.assertEqual(os.pread(f.fileno(),8192,0),bytes(4096)+b"X"*512+bytes(3584))


if __name__=="__main__":
    unittest.main()
