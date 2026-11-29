# SPDX-License-Identifier: MIT
"""Negative controls for the archive and FLUSH observer, using synthetic records."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
from evidence import ROOT, write_zip
from verify import flights, verify


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=Path(os.environ.get("T4_ARCHIVE",ROOT/"novaFS/docs/transactions-natives/t4/evidence/qualification-t4.zip"))
        cls.archive=ZipFile(path)
        cls.addClassCleanup(cls.archive.close)

    def test_changed_or_missing_member(self):
        with tempfile.TemporaryDirectory() as scratch:
            for label, contents in (("changed",{"entry":b"changed"}),("missing",{})):
                path=Path(scratch)/(label+".zip")
                index={"base":"26414c40dcd3ed919e6f183dbe1d2228fc64f3fd","format":"novafs-t4-evidence-1",
                       "sha256":{"entry":"0"*64}}
                write_zip(path,dict(contents,**{"manifest.json":json.dumps(index).encode()}))
                with self.subTest(label=label),self.assertRaises(ValueError):
                    verify(path,None)

    def test_wrong_request_and_premature_reuse(self):
        for arch in ("aarch64","x86_64"):
            source=json.loads(self.archive.read(f"t4-flight-{arch}-512-f1-loss.json"))
            flights(source,1,"loss")
            for field in ("status","index","write","release","barrier"):
                row=copy.deepcopy(source)
                if field=="status":
                    row["ring"]["status"]=0
                elif field=="index":
                    row["ring"]["available"]+=1
                elif field=="write":
                    row["backend_at_wait"][1]+=1
                elif field=="release":
                    row["storage"]=8
                else:
                    row["barrier"]=2
                with self.subTest(arch=arch,field=field),self.assertRaises(ValueError):
                    flights(row,1,"loss")


if __name__=="__main__":
    unittest.main(verbosity=2)
