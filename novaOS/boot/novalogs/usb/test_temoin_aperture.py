# SPDX-License-Identifier: MIT
"""Contre-exemples pour le parcours de CR3 et la lecture VT-d de laboratoire."""
import base64
import copy
import json
from pathlib import Path
import struct
import unittest
import zipfile
import zlib

from temoin_aperture import verifier, ouvrir_table


class Temoin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preuve = Path(__file__).resolve().parents[3]/'docs/validation/vtd-decodeurs-natifs/q35.zip'
        with zipfile.ZipFile(preuve) as z:
            cls.obs = json.loads(z.read('releve.json'))['temoin_mappings']
            cls.trace = z.read('traces/'+cls.obs['trace_sha256']+'.log')
            cls.serie = z.read('temoin/serie.log').decode()

    def test_tous_les_registres_et_retrait(self):
        verifier(self.obs,self.trace,self.serie)

    def test_capacite_ou_etat_inventes(self):
        for avant,apres in [('MGAW 48','MGAW 39'),('QI 1/0','QI 1/1'),('FlatView Q35 labo','DMAR')]:
            with self.subTest(avant=avant), self.assertRaises(ValueError):
                verifier(self.obs,self.trace,self.serie.replace(avant,apres))

    def test_alias_dans_un_autre_pte(self):
        obs = copy.deepcopy(self.obs)
        pa, mot = obs['lecture']['page']['mots'][-1]
        tables = obs['lecture']['tables']
        cle = hex(pa & ~4095)
        brut = bytearray(ouvrir_table(tables[cle]))
        libre, *_ = [i*8 for i,(v,) in enumerate(struct.iter_unpack('<Q',brut)) if not v]
        struct.pack_into('<Q',brut,libre,mot)
        tables[cle] = base64.b64encode(zlib.compress(brut)).decode()
        with self.assertRaisesRegex(ValueError,'Alias CPU'):
            verifier(obs,self.trace,self.serie)

    def test_pte_declares_contredisent_les_pages_brutes(self):
        obs = copy.deepcopy(self.obs)
        obs['lecture']['page']['mots'][-1][1] ^= 1<<5
        with self.assertRaisesRegex(ValueError,'Divergence'):
            verifier(obs,self.trace,self.serie)

    def test_table_hors_ram_ou_cyclique(self):
        for cible in ['mmio','cycle']:
            obs = copy.deepcopy(self.obs)
            s = obs['lecture']
            cr3 = s['page']['cr3'] & ~4095
            cle=hex(cr3)
            brut=bytearray(ouvrir_table(s['tables'][cle]))
            pa = cr3 if cible=='cycle' else obs['observation']['aperture'][0]
            struct.pack_into('<Q',brut,0,pa|3)
            s['tables'][cle]=base64.b64encode(zlib.compress(brut)).decode()
            with self.subTest(cible=cible), self.assertRaisesRegex(ValueError,'Cycle ou table'):
                verifier(obs,self.trace,self.serie)


if __name__ == '__main__':
    unittest.main()
