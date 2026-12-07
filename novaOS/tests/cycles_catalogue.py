"""Cas de refus et de disponibilité. Dossiers et traces de livraison fictifs."""
import copy
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

LIB=Path(__file__).resolve().parents[1]/"scripts/inventaire_externe"
sys.path.insert(0,str(LIB))
from archivage import by_key,retain
from collecte import BASE, Inventory, digest, obtain, read_csv, summarize
from formats import docc, registry, win32
from historique import at_platform, changes, edition_rows, records, timeline_events, version
from politique import ARCHES, check_dates, check_ledger, inspect_release, proof, retirement_floor, verify_replays
from sdk_apple import availability
from versions import linux_history, published_abi
from winmd import packed, streams


class Catalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=list(records())

    def test_absence_et_retrait(self):
        deleted=next(r for r in self.rows if r["id"]=="linux.create_module" and r["removed"])
        self.assertEqual(at_platform(deleted,"2.6"),"removed")
        self.assertEqual(at_platform(deleted,"2.4"),"unknown")
        a=dict(deleted,id="example.a",removed="",status="documented")
        b=dict(a,id="example.b")
        self.assertEqual([r["change"] for r in changes([a],[b])],["absent-pending-review","new-observation"])
        self.assertEqual(changes([a],[dict(a,module="other")])[0]["change"],"scope-not-recollected")
        self.assertRaises(ValueError,changes,[a,a],[a])

    def test_historiques_et_version(self):
        self.assertEqual(version("10.10"),(10,10))
        self.assertRaises(ValueError,version,"future")
        self.assertRaises(ValueError,edition_rows,self.rows,"apple-sdk","inconnue")
        rows=edition_rows(self.rows,"apple-sdk","27.2")
        clock=next(r for r in rows if r["id"]=="mac.clock_gettime")
        self.assertEqual(clock["introduced"],"10.12")
        self.assertEqual(at_platform(clock,"10.9"),"before-availability")
        self.assertEqual(at_platform(clock,"10.12"),"minimum-satisfied-unverified")
        self.assertFalse(clock["first_available"])
        windows=next(r for r in self.rows if r["id"]=="win.ReadFile" and r["provider"]=="windows")
        self.assertEqual(at_platform(windows,"Windows XP"),"documented-minimum")
        native=edition_rows(self.rows,"novaos","audit-cc4f800")
        keygen=next(r for r in native if r["id"]=="nova.keystore.generate")
        self.assertEqual(keygen["status"],"planned")
        self.assertFalse(keygen["first_available"])
        self.assertTrue(any(r["event"]=="behavior" for r in timeline_events()))
        self.assertTrue(any(r["change"]=="limits" and r["id"]=="nova.sys.SPAWN" for r in changes(
            edition_rows(self.rows,"novaos","0.24.0-tickets"),edition_rows(self.rows,"novaos","abi-v1-erratum"))))

    def test_stabilisation_et_avis_date(self):
        group=next(r for r in self.rows if r["id"]=="node.fs.fsPromises")
        self.assertEqual(set(group["stabilized"].split(" | ")),{"v10.17.0","v11.14.0"})
        option=next(r for r in self.rows if r["id"]=="node.fs.rmdir.option.recursive" and r["removed"])
        self.assertEqual((option["deprecated"],option["deprecated_date"],option["removed"],option["replacement"]),
                         ("14.14.0","2020-10-15","25.0.0","node.fs.rm"))
        self.assertTrue(all(not r["removed"] for r in self.rows if r["id"]=="node.fs.rmdir"))
        old=next(r for r in self.rows if r["provider"]=="onnx-opset" and r["edition"]=="1" and r["id"]=="onnx.Upsample")
        self.assertFalse(old["introduced"])

    def test_denominator(self):
        stats,gaps=summarize(dict(provider="test",edition="1",module="m",format="x"),
                             Inventory({"a","b"},{"b":{},"c":{}}),"independent")
        self.assertEqual((stats["matched"],stats["percent"],len(gaps)),(1,"50.00",2))
        stats,_=summarize(dict(provider="apple",edition="1",module="doc",format="apple"),Inventory(),"sample")
        self.assertEqual(stats["percent"],"")
        ids={r["id"] for r in self.rows if (r["provider"],r["edition"])==("posix","2024")}
        self.assertEqual(len(ids),1227)
        self.assertTrue(any(r["kind"]=="index-entry" and not r["declaration"] for r in self.rows))

    def test_bad_source(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("NOVAOS_TMPDIR")) as tmp:
            root=Path(tmp)
            spec={"a":{"url":"https://example.invalid/a","sha256":digest(b"abc"),"bytes":3}}
            (root/"a").write_bytes(b"bad")
            self.assertRaisesRegex(ValueError,"digest",obtain,root,spec,False)
            self.assertRaises(ValueError,obtain,root,{"../a":spec["a"]},False)

    def test_registry_constantes(self):
        xml='<registry><feature name="V"><require><enum name="NEG" offset="3" extnumber="2" dir="-"/><enum name="FLAG" bitpos="6"/></require></feature></registry>'
        result=registry(xml,"V","vulkan")
        self.assertEqual(result.facts["NEG"]["declaration"],"-1000001003")
        self.assertEqual(result.facts["FLAG"]["declaration"],"1 << 6")
        self.assertEqual(set(result.facts),result.expected)

    def test_integrites_des_extracteurs(self):
        i=Inventory()
        i.add("x","int x(void)")
        self.assertRaises(ValueError,i.add,"x","unsigned x(void)")
        self.assertRaisesRegex(ValueError,"truncated",win32,"",{"truncated":True},"a")
        self.assertFalse(docc({"metadata":{"platforms":[{"name":"iOS"}]}},"f").facts)
        self.assertEqual(linux_history(".SH HISTORY\nLinux 3.17,\nglibc 2.25.","f",{"f"}),"3.17")
        self.assertEqual(linux_history(".SH HISTORY\nLinux 3.17.","f",{"f","g"}),"")
        self.assertEqual(published_abi("GLIBC_2.2.5 f F\nGLIBC_PRIVATE hidden F\n",{"f","hidden"}),
                         {"f":[("GLIBC_2.2.5","F","")]})
        ast="|-FunctionDecl abc f 'int ()'\n| |-AvailabilityAttr 0 <x> macos 10.1 11.0 0 \"\" \"\" 0"
        self.assertEqual(availability(ast,{"f"})["f"]["deprecated"],"11.0")
        self.assertRaises(ValueError,packed,b"\xe0",0)
        self.assertRaises(ValueError,packed,b"\x80",0)
        self.assertRaises(ValueError,streams,b"not a PE")

    def test_archive(self):
        self.assertRaises(ValueError,retain,{"x":{"removed":"1"}},{}, "history")
        self.assertRaises(ValueError,by_key,[{"id":"x"},{"id":"x"}],("id",))
        retain({"x":1},{"x":1,"y":2},"history")

    def test_24_mois(self):
        self.assertEqual(retirement_floor(date(2024,2,29)),date(2026,2,28))
        check_dates("2024-02-29","2026-02-28")
        for fmt in ("actual","planned"):
            with self.subTest(fmt=fmt):
                self.assertRaisesRegex(ValueError,"24 mois",check_dates,"2024-02-29",**{fmt:"2026-02-27"})
        self.assertRaises(ValueError,check_dates,"2024-01-01","2023-12-31",exception=True)

    def test_dossier_requis(self):
        base={"schema":1,"notices":[],"releases":[]}
        registry=read_csv(BASE.parent/"registre.csv")
        self.assertEqual(check_ledger(base,BASE,registry,"0.29.9"),(0,0))
        self.assertRaisesRegex(ValueError,"qualification",check_ledger,base,BASE,registry,"0.30.0")
        self.assertRaisesRegex(ValueError,"retrait",check_ledger,base,BASE,[],None)


class Releases(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=os.environ.get("NOVAOS_TMPDIR"))
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def artifact(self,data):
        raw=data if isinstance(data,bytes) else json.dumps(data,sort_keys=True).encode()
        sha=hashlib.sha256(raw).hexdigest()
        (self.root/sha).write_bytes(raw)
        return {"path":sha,"sha256":sha}

    def dossier(self,current,older=()):
        scope=[dict(component="sdk",arch=arch,contract="v1.f") for arch in ARCHES]
        facts=dict(encoding="little",layout="u64",calling="v1",behavior="return caller",authority="self")
        entry=dict(version=current,date="2027-03-01",images={},replays=[])
        programs=[]
        for row in scope:
            arch=row["arch"]
            header=bytearray(64)
            header[:7]=b"\x7fELF\x02\x01\x01"
            struct.pack_into("<HH",header,16,2,ARCHES[arch])
            # Synthetic envelopes, never executed or claimed as real qualified binaries.
            client=self.artifact(bytes(header)+current.encode())
            programs.append(dict(arch=arch,elf=client,surfaces=[dict(component="sdk",contract="v1.f")],
                                 expected={"self":17,"forbidden":"DENIED"}))
            entry["images"][arch]=self.artifact((current+arch).encode())
        entry["inventory"]=self.artifact(dict(version=current,surfaces=scope))
        entry["contracts"]=self.artifact(dict(version=current,surfaces=[dict(r,facets=facts) for r in scope]))
        entry["clients"]=self.artifact(dict(version=current,programs=programs))
        for base,progs in [*older,(current,programs)]:
            for p in progs:
                report=dict(baseline=base,candidate=current,arch=p["arch"],client_sha256=p["elf"]["sha256"],
                            image_sha256=entry["images"][p["arch"]]["sha256"],observed=p["expected"],exit=0)
                entry["replays"].append(self.artifact(dict(report,transcript=self.artifact(report))))
        return entry,programs

    def test_rejeux_obligatoires_et_verifies(self):
        first,progs=self.dossier("0.30.0")
        baseline=verify_replays(self.root,first,[])
        second,_=self.dossier("0.30.1",[("0.30.0",progs)])
        verify_replays(self.root,second,[baseline])
        self.assertRaisesRegex(ValueError,"inventaire incomplet",verify_replays,self.root,second,[baseline],{("aarch64","storage.sync-io")})
        missing=copy.deepcopy(second)
        missing["replays"].pop(0)
        self.assertRaisesRegex(ValueError,"manquants",verify_replays,self.root,missing,[baseline])
        self.assertRaisesRegex(ValueError,"dupliqué",verify_replays,self.root,dict(second,replays=second["replays"]*2),[baseline])
        altered=proof(self.root,second["contracts"])
        altered["surfaces"][0]["facets"]["calling"]="v2"
        self.assertRaisesRegex(ValueError,"rupture",verify_replays,self.root,
                               dict(second,contracts=self.artifact(altered)),[baseline])

    def test_admission_livraison_complete(self):
        active=read_csv(BASE.parent/"registre.csv")
        entry,_=self.dossier("0.30.0")
        interfaces=[dict(id=r["id"],architectures=r["isa"].split("+")) for r in active if r["implementation"]=="delivered"]
        entry["register"]=self.artifact(dict(version="0.30.0",interfaces=interfaces))
        inventory=proof(self.root,entry["inventory"])
        for surface in inventory["surfaces"]:
            surface["covers"]=[r["id"] for r in interfaces if surface["arch"] in r["architectures"]]
        entry["inventory"]=self.artifact(inventory)
        ledger=dict(schema=1,notices=[],releases=[entry])
        self.assertEqual(check_ledger(ledger,self.root,active,"0.30.0"),(0,1))
        entry["register"]=self.artifact(dict(version="0.30.0",interfaces=interfaces[:-1]))
        self.assertRaisesRegex(ValueError,"registre archivé",check_ledger,ledger,self.root,active,"0.30.0")

    def test_retrait_source_apres_preavis_avec_ancien_binaire(self):
        first,clients=self.dossier("0.30.0")
        second,_=self.dossier("0.31.0",[("0.30.0",clients)])
        second["date"]="2029-03-01"
        for entry,ids in [(first,["source.old","source.next"]),(second,["source.next"])]:
            interfaces=[dict(id=ident,architectures=list(ARCHES)) for ident in ids]
            entry["register"]=self.artifact(dict(version=entry["version"],interfaces=interfaces))
            inventory=proof(self.root,entry["inventory"])
            for surface in inventory["surfaces"]:
                surface["covers"]=ids
            entry["inventory"]=self.artifact(inventory)
        catalogue=self.root/"public/catalogue"
        catalogue.mkdir(parents=True)
        for file in ("historique-natif.csv","sdk-nova.csv"):
            (catalogue/file).write_text("id,kind,implementation\n")
        notice=catalogue.parent/"avis.toml"
        notice.write_text('id="source.old"\nversion="0.30.0"\nannounced="2027-03-01"\n'
                          'earliest_retirement="2029-03-01"\nreplacement="source.next"\n'
                          'migration_fr="README.md"\nmigration_en="README.md"\nnotice="README.md"\ndecision="README.md"\n')
        ledger=dict(schema=1,releases=[first,second],notices=[])
        with patch("politique.BASE",catalogue):
            self.assertRaisesRegex(ValueError,"retrait source",check_ledger,ledger,self.root,[],"0.31.0")
            event=dict(id="source.old",notice="avis.toml",notice_sha256=hashlib.sha256(notice.read_bytes()).hexdigest(),removed="0.31.0",removed_date="2029-03-01")
            ledger["notices"]=[event]
            self.assertEqual(check_ledger(ledger,self.root,[],"0.31.0"),(1,2))
            second["date"]=event["removed_date"]="2029-02-28"
            self.assertRaisesRegex(ValueError,"24 mois",check_ledger,ledger,self.root,[],"0.31.0")

    def test_refus_trace_image_et_empreinte(self):
        entry,_=self.dossier("0.30.0")
        desc=entry["replays"][0]
        report=proof(self.root,desc)
        for k,val in (("image_sha256","0"*64),("exit",1),("observed",{}),("transcript",self.artifact({}))):
            broken=dict(entry,replays=[self.artifact(dict(report,**{k:val})),*entry["replays"][1:]])
            with self.subTest(field=k),self.assertRaises((ValueError,KeyError)):
                verify_replays(self.root,broken,[])
        (self.root/entry["images"]["aarch64"]["path"]).write_bytes(b"alteration")
        self.assertRaisesRegex(ValueError,"empreinte",inspect_release,self.root,entry)

    def test_refus_couverture_et_isa(self):
        entry,_=self.dossier("0.30.0")
        clients=proof(self.root,entry["clients"])
        clients["programs"].pop()
        self.assertRaisesRegex(ValueError,"contrats sans",inspect_release,self.root,dict(entry,clients=self.artifact(clients)))
        clients["programs"][0]["arch"]="x86_64"
        self.assertRaisesRegex(ValueError,"ISA",inspect_release,self.root,dict(entry,clients=self.artifact(clients)))


if __name__=="__main__":
    unittest.main()
