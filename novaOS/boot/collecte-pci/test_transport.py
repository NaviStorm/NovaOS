# SPDX-License-Identifier: MIT
import hashlib
import unittest
from relire import assembler, V2, MAXIMUM


class Transport(unittest.TestCase):
    brut = bytes(range(256))*7
    z = bytes.fromhex("28b52ffd6090005d00002061626364010089ab8e08")

    @staticmethod
    def pages(b, z=None, **options):
        flux=b if z is None else z
        n=(len(flux)+799)//800
        def bloc(i):
            h=dict(magic=b"NVP2", codec=int(z is not None), flags=0, i=i, n=n, pas=800,
                   taille=len(flux), brut=len(b), sha=hashlib.sha256(b).digest())
            h.update(options)
            return "NVP2:"+(V2.pack(*h.values())+flux[800*i:800*i+800]).hex()
        return [bloc(i) for i in range(n)]

    def rejet(self, pages):
        with self.assertRaises(ValueError):
            assembler(pages)

    def test_octets_ordre_doublons_et_trous(self):
        a,b,c=self.pages(self.brut)
        self.assertEqual(assembler([c,b,b,a]),self.brut)
        for s in ([],[a,c],[a,b,c,a[:-2]+"00"],[a,b,c+"00"],[a[:-2],b,c],
                  [a,b,self.pages(self.brut[::-1])[2]],[a,b,c,"x"*4621]):
            self.rejet(s)

    def test_entete(self):
        for cle,v in (("magic",b"NVP3"),("codec",2),("flags",1),("i",4),("n",65535),("pas",0),
                      ("taille",0),("brut",MAXIMUM+1),("sha",bytes(32))):
            self.rejet(self.pages(self.brut,**{cle:v}))

    def test_zstd(self):
        b=b"abcd"*100
        self.assertEqual(assembler(self.pages(b,self.z)),b)
        for i in range(len(self.z)):
            self.rejet(self.pages(b,self.z[:i]))
        for z in (self.z+self.z,self.z+b"x",self.z[:4]+b"\\x00\\xff"+self.z[6:],self.z[:-1]+b"0"):
            self.rejet(self.pages(b,z))
        for n in (399,401,MAXIMUM+1):
            self.rejet(self.pages(b,self.z,brut=n))

    def test_ancien(self):
        b=self.brut[:480]
        ancien="NVP1:"+hashlib.sha256(b).hexdigest().upper()+":0:1:"+b.hex().upper()
        self.assertEqual(assembler([ancien,ancien]),b)
        self.rejet([ancien,*self.pages(b)])
        self.rejet([ancien.replace(":0:1:",":2184:2185:")])


if __name__=="__main__":
    unittest.main()
