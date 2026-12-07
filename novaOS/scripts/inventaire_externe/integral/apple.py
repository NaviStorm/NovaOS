"""Extract the public symbol graphs of every discoverable macOS framework on one target."""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from corpus import Module, file_hash, key, manifest


def version(obj):
    return ".".join(str(obj[p]) for p in ("major", "minor", "patch") if p in obj)


def record(module, s):
    precise = s["identifier"]["precise"]
    decl = "".join(x["spelling"] for x in s.get("declarationFragments", []))
    name = ".".join(s["pathComponents"])
    availability = [a for a in s.get("availability", []) if a.get("domain") in ("macOS", "*", None)]
    facts = {}
    for a in availability:
        for field in ("introduced", "deprecated", "obsoleted"):
            if field in a:
                facts[field] = version(a[field])
        if a.get("renamed"):
            facts["replacement"] = a["renamed"]
        for flag in ("isUnconditionallyUnavailable", "isUnconditionallyDeprecated"):
            if a.get(flag):
                facts[flag] = True
    # Apple can project one USR with different conditional declarations. Preserve each variant.
    ident=key("apple.usr",module.meta["module"],precise)
    kind=s["kind"]["identifier"]
    fn=s.get("functionSignature",{})
    if fn.get("parameters"):
        facts["parameters"]=["".join(x["spelling"] for x in p.get("declarationFragments",[])) for p in fn["parameters"]]
    if fn.get("returns"):
        facts["returns"]="".join(x["spelling"] for x in fn["returns"])
    common = dict(usr=precise,**facts)
    old=module.records.get(ident)
    if old:
        variant=[name,kind,decl,common]
        primary=old[1:4]+[{k:v for k,v in old[4].items() if k!="variants"}]
        if variant!=primary and variant not in old[4].get("variants",[]):
            old[4].setdefault("variants",[]).append(variant)
        module.repeated+=1
    else:
        module.add(ident,name,kind,decl,**common)


def run(arch, work, sdk_override=None, check_module=None):
    sdk = sdk_override or Path(subprocess.check_output(["xcrun","--sdk","macosx","--show-sdk-path"], text=True).strip())
    settings = sdk / "SDKSettings.json"
    edition = json.loads(settings.read_text())["Version"]
    root = sdk / "System/Library/Frameworks"
    frameworks = {p.stem: p for p in sorted(root.glob("*.framework"))}
    # Darwin is a public SDK module outside the frameworks directory.
    modules = sorted(set(frameworks) | {"Darwin"})
    if check_module:
        if check_module not in modules:
            raise ValueError("unknown module")
        modules=[check_module]
    failures, completed = {}, []
    work.mkdir(parents=True, exist_ok=True)
    for name in modules:
        if shutil.disk_usage(work).free < 31 * 1024**3:
            raise RuntimeError("disk reserve")
        if name.startswith("_"):
            failures[name]="underscored-overlay-public-contract-unconfirmed"
            continue
        fw = frameworks.get(name)
        phase = work / (name + ".result.json")
        if phase.exists():
            saved = json.loads(phase.read_text())
            if saved.get("target") != [edition,arch] or saved["settings"] != file_hash(settings):
                raise ValueError("stale checkpoint")
            if "result" in saved:
                completed.append(saved["result"])
            else:
                failures[name] = saved["failure"]
            continue
        saved = dict(target=[edition,arch],settings=file_hash(settings))
        with tempfile.TemporaryDirectory(dir=work) as out:
            cmd = ["xcrun","swift-symbolgraph-extract","-module-name",name,"-target",arch+"-apple-macosx"+edition,
                   "-sdk",str(sdk),"-output-dir",out,"-minimum-access-level","public","-skip-inherited-docs",
                   "-module-cache-path",str(work/"cache")]
            proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            if proc.returncode:
                cause = "module-unavailable" if b"load module" in proc.stderr or b"no such module" in proc.stderr else "extractor-error"
                failures[name] = saved["failure"] = cause
            else:
                fingerprint = fw/"Modules/module.modulemap" if fw else settings
                m = Module("Apple macOS",edition,name,arch,"https://developer.apple.com/documentation/"+name.lower(),
                           file_hash(fingerprint if fingerprint.is_file() else settings))
                total = 0
                skipped = Counter()
                for f in sorted(Path(out).glob("*.symbols.json")):
                    graph = json.loads(f.read_bytes())
                    for sym in sorted(graph["symbols"],key=lambda x:(x["identifier"]["precise"],json.dumps([x.get("pathComponents"),x.get("declarationFragments"),x.get("availability"),x.get("functionSignature")],sort_keys=True))):
                        total += 1
                        if sym.get("accessLevel") not in ("public","open"):
                            skipped["non-public"] += 1
                            continue
                        try:
                            record(m, sym)
                        except ValueError as exc:
                            if not str(exc).startswith("conflicting declarations "):
                                raise
                            skipped["divergent-projection"] += 1
                for row in m.records.values():
                    if "variants" in row[4]:
                        row[4]["variants"].sort(key=lambda v: json.dumps(v,sort_keys=True))
                saved["result"] = m.finish(total, skipped)
                completed.append(saved["result"])
        phase.write_text(json.dumps(saved))
        print(arch, name, saved.get("result",{}).get("unique",saved.get("failure")), flush=True)
    snapshot="apple-"+arch+("-"+edition if sdk_override else "")
    if check_module:
        from corpus import OUT
        expected=[r for r in json.loads((OUT/(snapshot+".json")).read_text())["modules"] if r["module"]==check_module]
        if not expected or expected!=completed:
            raise ValueError("independent extraction differs: "+check_module)
        print("Verified",check_module,completed[0]["sha256"])
        return
    manifest(snapshot, completed, edition=edition, discovered=modules, failures=failures,
             tool=subprocess.check_output(["xcrun","swift","--version"],text=True).splitlines()[0],
             sdk_settings_sha256=file_hash(settings), scope="public Swift projections; top-level SDK frameworks and Darwin")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arch",choices=["arm64","x86_64"])
    p.add_argument("work",type=Path)
    p.add_argument("--sdk",type=Path)
    p.add_argument("--check-module")
    args = p.parse_args()
    run(args.arch,args.work,args.sdk,args.check_module)
