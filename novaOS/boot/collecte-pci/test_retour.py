"""Tests indépendants du canal optique et des deux catégories physiques, sur octets synthétiques."""
import hashlib
import os
from pathlib import Path
import struct
import unittest
from relire import assembler, decoder, HEADER


def record(kind, cause, index, raw=b""):
    return HEADER.pack(kind,cause,index,len(raw),0)+raw


def enveloppe(payload):
    return b"NVPCID01"+struct.pack("<II",16+len(payload),0)+payload


def cas_initiaux():
    # MSI : une plage mémoire à bornes fixes a une longueur contradictoire.
    d=bytes([0x8a,43,0,0,12,0])+struct.pack("<5Q",32,0x80000000,0x80000fff,0,2048)
    end=b"\x79\x00"
    return enveloppe(record(11,5,1)+record(4,5,0,d)+record(5,8,0,end)+
                     record(11,8,0)+record(5,8,0,end))


def pages(raw):
    h=hashlib.sha256(raw).hexdigest().upper()
    chunks=[raw[i:i+480] for i in range(0,len(raw),480)]
    return [f"NVP1:{h}:{i}:{len(chunks)}:{c.hex().upper()}" for i,c in enumerate(chunks)]


class Retour(unittest.TestCase):
    def test_prefixe_sans_inventer_de_fin(self):
        from prefixes import analyser
        raw=enveloppe(record(11,8,0)*90)
        p=pages(raw)
        meta, prefixe, doc=analyser([p[2],p[0],p[0]])
        self.assertEqual(prefixe,raw[:480])
        self.assertFalse(meta["sha256_integral_verifie"])
        self.assertEqual(meta["pages_manquantes_base_1"],[2,4])
        self.assertEqual(len(doc["enregistrements"]),29)
        self.assertEqual(analyser(p[::-1])[1],raw)
        self.assertTrue(analyser(p)[0]["sha256_integral_verifie"])
        for bad in ([p[0],p[0][:-2]+"AA"],[p[1]],p[:-1]+[p[-1][:-2]], [p[0][:-2]]):
            with self.assertRaises(ValueError): analyser(bad)

    def test_bar64_et_pont(self):
        def reg(offset, v):
            return record(8, 0, offset, struct.pack("<I", v))
        brut=enveloppe(record(7,0,2,struct.pack("<4Q",1,2,3,4))+reg(12,1<<16)+
                       reg(16,0x4004)+reg(20,1)+reg(24,0x030302)+reg(32,0x82008100))
        f=decoder(brut)["topologie"][0]
        self.assertEqual(f["bdf"],"0001:02:03.4")
        self.assertEqual(len(f["barres_configuration"]),1)
        self.assertEqual(f["barres_configuration"][0]["base_pci"],0x100004000)
        self.assertEqual(f["pont"]["memoire"],0x82008100)
        self.assertIsNone(f["pont"]["prefetch_base_haute"])

    def test_octets_et_fin(self):
        raw=cas_initiaux()
        report=decoder(assembler(pages(raw)))
        self.assertEqual(bytes.fromhex(report["enregistrements"][1]["brut"])[0],0x8a)
        self.assertEqual(report["enregistrements"][1]["champs"]["longueur"],2048)

    def test_ordre_doublons_et_sha(self):
        raw=bytes(range(256))*4; p=pages(raw)
        self.assertEqual(assembler(p[::-1]+[p[0]]),raw)
        for faux in (p[:1], p+[p[0][:-2]+"AA"],[p[0][:-2]+"CD"]+p[1:],
                     p+pages(bytes(4)),["NVP1:"+"0"*64+":0:9999:FF"]):
            with self.assertRaises(ValueError): assembler(faux)

    def test_troncatures(self):
        raw=cas_initiaux()
        for fin in range(len(raw)):
            with self.assertRaises(ValueError): decoder(raw[:fin])
        with self.assertRaises(ValueError): decoder(enveloppe(HEADER.pack(4,0,0,0xffffffff,0)))
        self.assertTrue(decoder(b"NVPCID01"+struct.pack("<II",16,1))["budget_epuise"])


class Annexe(unittest.TestCase):
    def test_ordre_longueurs_et_veto(self):
        mot=struct.pack("<IIH",7,8,0)+struct.pack("<HI",0x100,9)
        f=record(13,0,0,mot)
        u=record(14,0,0,struct.pack("<IQQII",1,2,3,4,5))
        def bilan(v=b"",n=1,m=1):
            return record(12,0,1,struct.pack("<IIIHH",16,n,m,len(v),0)+v)
        brut=enveloppe(bilan()+f+u)
        r=decoder(assembler(pages(brut)))
        self.assertEqual(r["enregistrements"][-1]["lecture_passive"]["ECAP"],3)
        for t in (f,bilan()+u+f,bilan()+f,bilan(n=2)+f+f+u,bilan(b"veto")+f+u,
                  bilan()+record(13,0,0,mot[:-1])+u,bilan()+f+u+record(1,0,0),
                  bilan()+record(13,0,0,mot[:-6]+struct.pack("<HI",4096,1))+u):
            with self.assertRaises(ValueError): decoder(enveloppe(t))

    def test_remise_sans_grant(self):
        b=record(12,0,1,struct.pack("<IIIHH",16,1,0,0,0))
        f=record(13,0,0,struct.pack("<IIH",0x15fc8086,0x02000020,0))
        texte=b"MAC Tgp RID 00000000 | DMA IRQ refuses | PHY non remis"
        m=record(17,1,1,texte)
        r=decoder(assembler(pages(enveloppe(b+f+m))))
        self.assertFalse(r["enregistrements"][-1]["activation_autorisee"])
        for t in (m+m,record(17,0,1,texte),record(17,1,1,texte+b"\x00"),
                  record(17,1,1,texte.replace(b"Tgp",b"Alx")),
                  record(17,1,1,texte.replace(b"00000000",b"00000001"))):
            with self.assertRaises(ValueError): decoder(enveloppe(b+f+t))

    def test_cartes_sans_grant(self):
        def ligne(k,f,a=0,n=0,x=0,y=0):
            return struct.pack("<II4Q",k,f,a,n,x,y)
        # Photo IMG_5689 pour MCH et PI. Le reste est simulé.
        p=0xfedc0000
        q=0xfed91000
        b=record(12,0,2,struct.pack("<IIIHH",16,1,1,0,0))
        f=record(13,0,0,struct.pack("<IIH",1,0x0c033000,0))
        u=HEADER.pack(14,1,0,1,q)+b"x"
        m=ligne(1,1,p,131072)+ligne(4,259,p,131072,1,0xc300000000026001)
        d=ligne(2,1,q,4096)
        l=ligne(8,0)
        usb=record(16,0,1,struct.pack("<IQHBBBB",512,1000,256,0,1,0,1)+b"refus")
        def c(x):
            return record(15,0,1,x)
        v=decoder(enveloppe(b+f+u+c(m+d+l)+usb))
        self.assertEqual(v["schema"],"NovaOS/PCI/1+natif2")
        g=v["enregistrements"][-2]["groupes"]
        self.assertEqual(g[0]["plages"][0]["producteur"],"image_non_identifiee")
        self.assertEqual(v["enregistrements"][-1]["drhd_declaree"],f"{q:016x}")
        self.assertFalse(v["enregistrements"][-1]["ecriture_physique_autorisee"])
        for suffixe in (b"", c(m+d), c(m+d+l+l), c(m+d+l)[:-1], c(m+d+l+d),
                         c(l), c(m+d+l+ligne(7,1)), c(m+d+l)+usb+usb,
                         c(m+d+l)+record(16,0,1,b""), c(m+d+l+ligne(4,3,p,4096))):
            with self.assertRaises(ValueError):
                decoder(enveloppe(b+f+u+suffixe))

    @unittest.skipUnless(os.environ.get("NOVA_ANNEXE"),"produit par qualifier-pci-gcd.sh")
    def test_producteur_noyau(self):
        raw=Path(os.environ["NOVA_ANNEXE"]).read_bytes()
        r=decoder(assembler(pages(raw)))
        self.assertEqual(r["sha256_efi"],hashlib.sha256(enveloppe(b"")).hexdigest())
        b,gpu,alx,absent,u,c,usb=r["enregistrements"]
        self.assertEqual(c["groupes"][0]["plages"][0]["attributs"],"0000000000000001")
        self.assertEqual(alx["drhd_declaree"],"00000000fed91000")
        self.assertEqual(usb["obstacle"],"chemin non prouve")
        self.assertEqual((b["retraits"],gpu["motif"],gpu["mots"][-1]["brut"]),(99,"VSEC","02410001"))
        self.assertEqual((alx["bdf"],absent["resultat"],u["refus"]),("0000:03:00.0","sans_observation","veto"))


if __name__=="__main__":
    unittest.main()
