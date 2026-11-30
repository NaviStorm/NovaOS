"""Join documented callable headings with Node.js's published API JSON."""
import json
import re
from formats import Inventory
from versions import fingerprint


def name_of(title):
    m=re.fullmatch(r"\x60((?:new )?[\w.$]+)\(.*\)(?:\.\w+)?\x60",title)
    return m[1] if m else None


def versions(value):
    return [value] if isinstance(value,str) else (value or [])


def walk(node):
    if isinstance(node,list):
        for item in node:
            yield from walk(item)
    elif isinstance(node,dict):
        yield node
        for key in ("modules","classes","methods","classMethods","properties","miscs","ctors","events"):
            yield from walk(node.get(key,[]))


def extract(markdown,metadata,module):
    expected=set()
    for heading in re.findall(r"(?m)^#{2,6} (.+)$",markdown):
        name=name_of(heading)
        if name:
            expected.add(name)
    variants={}
    result=Inventory(expected=expected)
    for item in walk(metadata):
        title=item.get("textRaw","")
        name=name_of(title)
        if not name or name not in expected:
            continue
        meta=item.get("meta",{})
        sigs=[]
        for signature in item.get("signatures",[]):
            params=[(p.get("name"),p.get("type")) for p in signature.get("params",[])]
            sigs.append({"params":params,"return":signature.get("return",{}).get("type")})
        variants.setdefault(name,[]).append((title.strip(chr(96)),sigs,meta,fingerprint(item.get("desc",""))))
    for name,items in sorted(variants.items()):
        signature=json.dumps([{"form":title,"types":sig} for title,sig,_,_ in items],ensure_ascii=False,separators=(",",":"))
        # Multiple versions can describe independent release lines. Keep them explicit.
        introduced={v for _,_,meta,_ in items for v in versions(meta.get("added"))}
        deprecated={v for _,_,meta,_ in items for v in versions(meta.get("deprecated"))}
        history=[(change.get("version"),change.get("pr-url"),fingerprint(change.get("description","")))
                 for _,_,meta,_ in items for change in meta.get("changes",[])]
        result.add(name,signature,"method",introduced=" | ".join(sorted(introduced)),
                   deprecated=" | ".join(sorted(deprecated)),lifecycle="deprecated" if deprecated else "",
                   limits=json.dumps(history,separators=(",",":")),availability="node:"+module,
                   behavior_digest=fingerprint(" ".join(x[3] for x in items if x[3])))
    if module=="fs":
        info=next(x for x in walk(metadata) if x.get("name")=="promises_api")
        fact=info["meta"]
        stable=next(c for c in fact["changes"] if c.get("description")=="This API is no longer experimental.")
        result.expected.add("fsPromises")
        result.add("fsPromises","node:fs Promise API","module",introduced=" | ".join(versions(fact["added"])),
                   stabilized=" | ".join(versions(stable["version"])),limits=stable["pr-url"])
    return result
