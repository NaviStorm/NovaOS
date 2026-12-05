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

    @unittest.skipUnless(os.environ.get("NOVA_ANNEXE"),"produit par qualifier-pci-gcd.sh")
    def test_producteur_noyau(self):
        raw=Path(os.environ["NOVA_ANNEXE"]).read_bytes()
        r=decoder(assembler(pages(raw)))
        self.assertEqual(r["sha256_efi"],hashlib.sha256(enveloppe(b"")).hexdigest())
        b,gpu,alx,absent,u=r["enregistrements"]
        self.assertEqual((b["retraits"],gpu["motif"],gpu["mots"][-1]["brut"]),(99,"VSEC","02410001"))
        self.assertEqual((alx["bdf"],absent["resultat"],u["refus"]),("0000:03:00.0","sans_observation","veto"))


if __name__=="__main__":
    unittest.main()
