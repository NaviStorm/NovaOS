"""Reconcile Qt MOC metadata with the public headers declared by each framework."""
import argparse
from collections import Counter
import json
from pathlib import Path
from corpus import OUT, Module, file_hash, key, manifest


def run(folder):
    qt=json.loads((OUT/"qt.json").read_bytes())
    mod_by_name={m["module"].lower():m for m in qt["modules"]}
    modules=[]
    status={}
    for path in sorted(folder.glob("*_metatypes.json")):
        prefix=path.name.split("_metatypes")[0]
        name="qt"+prefix.removeprefix("qt6")
        orig=mod_by_name.get(name)
        if not orig:
            status[path.name]="no-matching-public-framework"
            continue
        name=orig["module"]
        allowed=set(qt["header_coverage"][name]["accepted"])
        m=Module("Qt meta-object",orig["edition"],name,orig["architecture"],orig["reference"],file_hash(path))
        omitted=Counter()
        expected=0
        for unit in json.loads(path.read_bytes()):
            header=unit.get("inputFile","")
            for cls in unit.get("classes",[]):
                owner=cls["qualifiedClassName"]
                for group in ("properties","signals","methods","slots","constructors","enums"):
                    for item in cls.get(group,[]):
                        expected+=1
                        if header not in allowed or "QtPrivate" in owner.split("::") or item.get("access")=="private":
                            omitted["public-header-or-access-unconfirmed"]+=1
                            continue
                        label=item["name"]
                        args=item.get("arguments",[])
                        kind={"properties":"property","signals":"signal","methods":"method","slots":"slot","constructors":"constructor","enums":"enum"}[group]
                        facts={k:v for k,v in item.items() if k in ("type","read","write","notify","revision","returnType","required","constant","values","access","isFlag","isClass","reset","bindable")}
                        facts["header"]=header
                        if args:
                            facts["parameters"]=[{k:v for k,v in a.items() if k in ("type","name")} for a in args]
                        ident=key("qt.moc",name,owner,kind,label,[a.get("type") for a in args],item.get("isConst",False))
                        try:
                            m.add(ident,owner+"::"+label,kind,**facts)
                        except ValueError as exc:
                            if not str(exc).startswith("conflicting declarations"):
                                raise
                            omitted["different-redeclaration"]+=1
        modules.append(m.finish(expected,omitted))
        status[path.name]="examined"
    failures={name:result for name,result in status.items() if result!="examined"}
    manifest("qt-meta",modules,inputs=status,failures=failures,scope="exported MOC metadata reconciled against public framework headers; signals, slots and properties")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder",type=Path)
    run(p.parse_args().folder)
