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
                facts[{"obsoleted":"removed"}.get(field,field)] = version(a[field])
        if a.get("renamed"):
            facts["replacement"] = a["renamed"]
        for flag in ("isUnconditionallyUnavailable", "isUnconditionallyDeprecated"):
            if a.get(flag):
                facts[flag] = True
    # Apple can project one USR with different conditional declarations. Preserve each variant.
    module.add(key("apple.usr", module.meta["module"], precise), name, s["kind"]["identifier"], decl,
               usr=precise, **facts)


def run(arch, work):
    sdk = Path(subprocess.check_output(["xcrun","--sdk","macosx","--show-sdk-path"], text=True).strip())
    settings = sdk / "SDKSettings.json"
    edition = json.loads(settings.read_text())["Version"]
    root = sdk / "System/Library/Frameworks"
    frameworks = {p.stem: p for p in sorted(root.glob("*.framework"))}
    # Darwin is a public SDK module outside the frameworks directory.
    modules = sorted(set(frameworks) | {"Darwin"})
    failures, completed = {}, []
    work.mkdir(parents=True, exist_ok=True)
    for name in modules:
        if shutil.disk_usage(work).free < 31 * 1024**3:
            raise RuntimeError("disk reserve")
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
                    for sym in graph["symbols"]:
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
                saved["result"] = m.finish(total, skipped)
                completed.append(saved["result"])
        phase.write_text(json.dumps(saved))
        print(arch, name, saved.get("result",{}).get("unique",saved.get("failure")), flush=True)
    manifest("apple-"+arch, completed, edition=edition, discovered=modules, failures=failures,
             tool=subprocess.check_output(["xcrun","swift","--version"],text=True).splitlines()[0],
             sdk_settings_sha256=file_hash(settings), scope="public Swift projections; top-level SDK frameworks and Darwin")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arch",choices=["arm64","x86_64"])
    p.add_argument("work",type=Path)
    args = p.parse_args()
    run(args.arch,args.work)
