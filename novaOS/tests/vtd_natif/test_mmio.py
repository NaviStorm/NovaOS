"""Rejeu négatif de mesures conservées, hors machine virtuelle."""
import gzip
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from archives_mmio import verifier_netctl, verifier_registres, verifier_console

DOSSIER = Path(__file__).resolve().parents[2] / 'docs/validation/vtd-mmio-physique'


class PreuvesMMIO(unittest.TestCase):
    def setUp(self):
        self.z = ZipFile(DOSSIER / 'preuves.zip')
        self.addCleanup(self.z.close)

    def mesure(self, nom):
        return json.loads(self.z.read(nom))

    def test_mauvaise_provenance(self):
        r = self.mesure('candidat/quad/resultat.json')
        fenetre = self.mesure('flatview.json')['fenetre']
        with self.assertRaises(ValueError):
            verifier_registres(r, True, fenetre)
        with self.assertRaises(ValueError):
            verifier_registres(r, False, (fenetre[0] + 4096, fenetre[1]))

    def test_registre_contredit_ou_facultatif(self):
        for nom in ('CAP', 'IRTA'):
            with self.subTest(nom=nom):
                r = self.mesure('temoin/quad/resultat.json')
                r['confinement']['lectures_independantes'][nom] = 123
                with self.assertRaises(ValueError):
                    verifier_registres(r, True, self.mesure('flatview.json')['fenetre'])

    def test_premiere_observation_incomplete(self):
        r = self.mesure('temoin/quad/resultat.json')
        del r['confinement']['registres_qmp']['rtaddr']
        with self.assertRaises(ValueError):
            verifier_registres(r, True, self.mesure('flatview.json')['fenetre'])

    def test_compteur_ou_lien_incoherent(self):
        c = self.mesure('terminal/controle.json')
        observation = self.mesure('terminal/netctl.json')
        pcap = self.z.read('terminal/ethernet.pcap')
        for champ in ('rx', 'mac_status_qmp'):
            with self.subTest(champ=champ), self.assertRaises(ValueError):
                verifier_netctl(c, observation | {champ: 0}, pcap)

    def test_console_exige_deux_lectures_et_un_refus(self):
        sortie = gzip.decompress((DOSSIER / 'nsh-serie.log.gz').read_bytes())
        observe = self.mesure('terminal/controle.json')['ovmf']['nsh']['sortie']
        verifier_console(sortie, observe)
        for marque in (b'error: access denied (5)', b'net1 link at open', b'VTDM nsh Exit(0)'):
            with self.subTest(marque=marque), self.assertRaises(ValueError):
                verifier_console(sortie.replace(marque, b'?', 1), observe)


if __name__ == '__main__':
    unittest.main()
