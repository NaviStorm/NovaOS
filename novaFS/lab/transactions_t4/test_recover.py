# SPDX-License-Identifier: MPL-2.0
"""Independent CLI checks over ordinary image copies produced by the Rust fault tests."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import recover

FS = "01"*16
LV = "02"*16


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.reader = Path(os.environ["T4_READER"])
        self.root = Path(os.environ["T4_EVIDENCE"])
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ["NOVAOS_TMPDIR"])
        self.addCleanup(self.tmp.cleanup)

    def examine(self, name, sector=512, fs=FS):
        return recover.examine(self.reader,self.root/name,sector,fs,LV)

    def test_all_oracles_agree_on_both_slots_and_geometries(self):
        for sector in (512,4096):
            for slot in (0,1):
                for result in ("old","new","RecoveryRequired"):
                    with self.subTest(sector=sector,slot=slot,result=result):
                        row=self.examine(f"crash-{sector}-{slot}-{result}.raw",sector)
                        self.assertEqual(row["volume"],"RecoveryRequired" if result=="RecoveryRequired" else "VerifiedPair")
                        self.assertEqual((row["transaction"],row["freshness"]),("Indeterminate","Unknown"))
                        if result!="RecoveryRequired":
                            self.assertEqual((row["space"]["reserves_transaction_blocs"],row["space"]["capacite_blocs"]),(0,384))

    def test_malformed_or_contradictory_reader_reply(self):
        for code, payload in ((0,b"[]"), (0,b'{"statut":"incoherent"}'), (0,b'{"statut":"coherent"}'),
                              (2,b'{"statut":"usage"}'), (1,b"truncated")):
            reply = recover.subprocess.CompletedProcess(["novafs"],code,payload,b"")
            with self.subTest(code=code,payload=payload), patch.object(recover.subprocess,"run",return_value=reply):
                with self.assertRaises(ValueError):
                    self.examine("crash-512-0-old.raw")

    def test_inconsistent_allocation_accounting(self):
        actual = recover.subprocess.run
        for key, value in (("alloues_blocs", 999), ("vivants_blocs", -1), ("disponibles_blocs", 0),
                           ("reserves_transaction_blocs", 1), ("unite_bloc_octets", 512)):
            def change_space(cmd, **kwargs):
                result = actual(cmd, **kwargs)
                if cmd[1] == "space":
                    report = json.loads(result.stdout)
                    report[key] = value
                    result.stdout = json.dumps(report).encode()
                return result
            with self.subTest(key=key), patch.object(recover.subprocess, "run", side_effect=change_space):
                with self.assertRaisesRegex(ValueError, "inconsistent accounting"):
                    self.examine("crash-512-0-old.raw")

    def test_historical_f2_does_not_authorize_damaged_volume(self):
        path=Path(self.tmp.name)/"damaged.raw"
        shutil.copyfile(self.root/"history-confirmed-512.raw",path)
        valid=recover.examine(self.reader,path,512,FS,LV)
        self.assertEqual(valid["volume"],"VerifiedPair")
        self.assertEqual((self.root/"history-confirmed-512.receipt").read_bytes()[24],7)
        with path.open("r+b") as f:
            f.seek(73)
            byte=f.read(1)
            f.seek(73)
            f.write(bytes([byte[0]^1]))
        result=recover.examine(self.reader,path,512,FS,LV)
        self.assertEqual(result["volume"],"RecoveryRequired")
        self.assertEqual(result["transaction"],"Indeterminate")

    def test_distinct_histories_and_external_lineage(self):
        for sector in (512,4096):
            pair=[self.examine(f"history-{action}-{sector}.raw",sector) for action in ("aborted","restored")]
            self.assertEqual(pair[0],pair[1])
            wrong=self.examine(f"history-restored-{sector}.raw",sector,fs="03"*16)
            self.assertEqual(wrong["volume"],"RecoveryRequired")

    def test_short_copy_link_invalid_identifiers_and_concurrent_change(self):
        tmp=Path(self.tmp.name)
        copy=tmp/"copy"
        copy.write_bytes(b"short")
        with self.assertRaises(ValueError):
            recover.examine(self.reader,copy,512,FS,LV)
        shutil.copyfile(self.root/"crash-512-0-old.raw",copy)
        (tmp/"link").symlink_to(copy)
        for path,sector,fs in ((tmp/"link",512,FS),(copy,512,"00"*16),(copy,7,FS)):
            with self.assertRaises(ValueError):
                recover.examine(self.reader,path,sector,fs,LV)
        actual=recover.subprocess.run
        def replace_after_read(*args,**kwargs):
            r=actual(*args,**kwargs)
            if args[0][1]=="space":
                new=tmp/"other"
                shutil.copyfile(copy,new)
                os.replace(new,copy)
            return r
        with patch.object(recover.subprocess,"run",side_effect=replace_after_read),self.assertRaises(ValueError):
            recover.examine(self.reader,copy,512,FS,LV)


if __name__=="__main__":
    unittest.main(verbosity=2)
