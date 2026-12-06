# SPDX-License-Identifier: MIT
import hashlib
import io
import struct
import unittest
from premier_echange import verifier, corroborer
from copy import deepcopy


class Capture(unittest.TestCase):
    def test_compteurs_et_retrait(self):
        defi = bytes(range(16))
        cap = dict(tx="a"*64, rx="b"*64)
        a = dict(bail=1,tx=37,rx=51,pertes=0,erreurs=0)
        z = dict(a,tx=38,rx=52)
        station = dict(**cap,avant=a,apres=z,ferme=z.copy())
        pair = dict(station,tx=cap["rx"],rx=cap["tx"])
        bon = dict(version=1,defi=defi.hex(),station=station,pair=pair)
        self.assertTrue(corroborer(cap,defi,bon)["compteurs_corrobores"])
        for cote in ("station","pair"):
            for etape,k,v in (("avant","tx",2**64-1),("avant","rx",True),
                              ("apres","bail",2),("apres","tx",39),("ferme","rx",53),
                              ("ferme","erreurs",1),("apres","pertes",1)):
                mauvais=deepcopy(bon)
                mauvais[cote][etape][k]=v
                self.assertRaises(ValueError,corroborer,cap,defi,mauvais)
        self.assertRaises(ValueError,corroborer,cap,defi,dict(bon,pair=station))
        self.assertRaises(ValueError,corroborer,cap,bytes(16),bon)

    def test_aller_retour_et_refus(self):
        a, b, nonce = bytes.fromhex("020000000001"), bytes.fromhex("020000000002"), bytes(range(16))
        h = hashlib.sha256
        def paquet(dest, src, sens):
            data = dest + src + bytes.fromhex("88b54e563235") + nonce + bytes([sens])
            return data + h(data).digest()[:25]
        tx, rx = paquet(b,a,1), paquet(a,b,2)
        for ordre in "<>":
            entete = struct.pack(ordre+"IHHIIII",0xa1b2c3d4,2,4,0,0,65535,1)
            def bloc(t, x):
                return struct.pack(ordre+"IIII",t,0,60,60)+x
            x,y = bloc(1,tx),bloc(2,rx)
            def tester(data, defi=nonce, recu=h(rx).hexdigest()):
                return verifier(io.BytesIO(entete+data),a,b,defi,h(tx).hexdigest(),recu)
            self.assertEqual(tester(x+y)["octets_par_sens"],60)
            for faux in (x, y+x, x+x, x+y+x, x+y[:-1], x+bloc(0,rx),
                         x+bloc(2,rx[:-1]+bytes([rx[-1]^1]))):
                self.assertRaises(ValueError,tester,faux)
            self.assertRaises(ValueError,tester,x+y,bytes(reversed(nonce)))
            self.assertRaises(ValueError,tester,x+y,nonce,h(tx).hexdigest())


if __name__ == "__main__":
    unittest.main()
