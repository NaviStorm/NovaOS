"""Contre-exemples synthétiques : aucune fuite n'est effacée par la normalisation."""
import copy
import unittest
from ipc_memory import check_memory

def fixture(arch="aarch64", ram=4096):
    image, tables, video = (1186, 2063 if ram == 4096 else 204, 469) if arch == "aarch64" else (1446, 163, 0)
    initial = dict(image=image, tables=tables, extra_elf=0, video=469, ram_video=video)
    rest = dict(initial, tables=tables+6, kpile=32, heap=3, buddy=1, ipc=0, upile=0,
                utilisateur=0, processus=0, cache=0, dma=0, elf_preparation=0,
                elf_entetes=0, meta_actifs=0, chargeur=0, libres=123456)
    rest["resident"] = image + tables + 42
    rest["retenu"] = rest["resident"] + video
    return dict(init=initial, ipc_repos=rest, ipc_reprise=copy.deepcopy(rest),
                ipc_detruits=copy.deepcopy(rest), ipc_saturation=dict(ipc=125))

class Memory(unittest.TestCase):
    def test_profiles(self):
        for arch, ram in [("aarch64", 384), ("aarch64", 4096), ("x86_64", 384)]:
            with self.subTest(arch=arch, ram=ram): check_memory(fixture(arch, ram), ram)
    def test_after_return_leak(self):
        for key in fixture()["ipc_repos"]:
            p = fixture(); p["ipc_detruits"][key] += 1
            with self.subTest(counter=key), self.assertRaises(AssertionError): check_memory(p, 4096)
    def test_stable_resource_leak(self):
        for key in ["tables", "kpile", "heap", "buddy", "ipc", "upile", "utilisateur", "processus", "cache", "dma", "elf_preparation", "elf_entetes", "meta_actifs", "chargeur"]:
            p = fixture()
            for name in ["ipc_repos", "ipc_reprise", "ipc_detruits"]:
                p[name][key] += 1; p[name]["resident"] += 1; p[name]["retenu"] += 1
            with self.subTest(counter=key), self.assertRaises(AssertionError): check_memory(p, 4096)
    def test_accounting_not_discarded(self):
        for key in ["resident", "retenu", "image", "extra_elf", "ram_video", "video"]:
            p=fixture()
            for name in ["ipc_repos", "ipc_reprise", "ipc_detruits"]:p[name][key]+=1
            with self.subTest(counter=key), self.assertRaises(AssertionError):check_memory(p,4096)
    def test_saturation(self):
        p=fixture();p["ipc_saturation"]["ipc"]=126
        with self.assertRaises(AssertionError):check_memory(p,4096)
    def test_missing_counter(self):
        p=fixture();del p["init"]["tables"]
        with self.assertRaises(KeyError):check_memory(p,4096)
    def test_legacy_ceiling(self):
        p=fixture(ram=384)
        for name in ["init", "ipc_repos", "ipc_reprise", "ipc_detruits"]:
            p[name]["image"]+=200
            if name!="init":p[name]["resident"]+=200;p[name]["retenu"]+=200
        with self.assertRaises(AssertionError):check_memory(p,384)
    def test_large_ram_budget(self):
        p=fixture()
        for name in ["init", "ipc_repos", "ipc_reprise", "ipc_detruits"]:
            p[name]["image"]+=400
            if name!="init":p[name]["resident"]+=400;p[name]["retenu"]+=400
        with self.assertRaises(AssertionError):check_memory(p,4096)

if __name__ == "__main__": unittest.main()
